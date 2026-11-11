import hashlib
import json
import os
from pathlib import Path

import pytest

from api import main


def _count_file_reads(monkeypatch, target):
    original_open = Path.open
    reads = []

    def counted_open(path, mode="r", *args, **kwargs):
        if path == target and "r" in mode:
            reads.append(mode)
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", counted_open)
    return reads


def _read_artifact(path, kind):
    if kind == "json":
        return main._read_json_path(path)
    return main._file_sha256(path)


def _expected_artifact(content, kind):
    if kind == "json":
        return json.loads(content)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@pytest.mark.parametrize("kind", ["json", "sha256"])
def test_unchanged_artifact_is_physically_read_once(tmp_path, monkeypatch, kind):
    path = tmp_path / "summary.json"
    content = '{"score": 0.1}'
    path.write_text(content, encoding="utf-8")
    reads = _count_file_reads(monkeypatch, path)

    with main._evaluation_artifact_read_scope():
        for _ in range(3):
            assert _read_artifact(path, kind) == _expected_artifact(content, kind)

    assert len(reads) == 1


def test_json_and_hash_each_read_once_within_request_scope(tmp_path, monkeypatch):
    path = tmp_path / "summary.json"
    content = '{"score": 0.1}'
    path.write_text(content, encoding="utf-8")
    reads = _count_file_reads(monkeypatch, path)

    with main._evaluation_artifact_read_scope():
        assert main._read_json_path(path) == {"score": 0.1}
        assert main._file_sha256(path) == _expected_artifact(content, "sha256")
        assert main._read_json_path(path) == {"score": 0.1}
        assert main._file_sha256(path) == _expected_artifact(content, "sha256")
    assert len(reads) == 2


def test_unchanged_hash_is_computed_once_across_request_scopes(tmp_path, monkeypatch):
    path = tmp_path / "qrels.json"
    content = b'{"judgments": {"C1": 1}}'
    path.write_bytes(content)
    original_sha256 = main.hashlib.sha256
    expected = original_sha256(content).hexdigest()
    hash_calls = []
    reads = _count_file_reads(monkeypatch, path)

    def counted_sha256(*args, **kwargs):
        hash_calls.append(True)
        return original_sha256(*args, **kwargs)

    monkeypatch.setattr(main.hashlib, "sha256", counted_sha256)

    for _ in range(3):
        with main._evaluation_artifact_read_scope():
            assert main._file_sha256(path) == expected

    assert len(reads) == 1
    assert len(hash_calls) == 1


@pytest.mark.parametrize("kind", ["json", "sha256"])
def test_same_size_overwrite_with_restored_mtime_refreshes_scores(tmp_path, kind):
    path = tmp_path / "summary.json"
    before = '{"score": 0.1}'
    after = '{"score": 0.9}'
    path.write_text(before, encoding="utf-8")
    initial_stat = path.stat()
    with main._evaluation_artifact_read_scope():
        assert _read_artifact(path, kind) == _expected_artifact(before, kind)

        path.write_text(after, encoding="utf-8")
        os.utime(path, ns=(initial_stat.st_atime_ns, initial_stat.st_mtime_ns))

        assert path.stat().st_size == initial_stat.st_size
        assert path.stat().st_mtime_ns == initial_stat.st_mtime_ns
        assert _read_artifact(path, kind) == _expected_artifact(after, kind)


@pytest.mark.parametrize("kind", ["json", "sha256"])
def test_atomic_replacement_with_same_size_and_mtime_refreshes_scores(tmp_path, kind):
    path = tmp_path / "summary.json"
    before = '{"score": 0.1}'
    after = '{"score": 0.9}'
    path.write_text(before, encoding="utf-8")
    initial_stat = path.stat()
    with main._evaluation_artifact_read_scope():
        assert _read_artifact(path, kind) == _expected_artifact(before, kind)

        replacement = tmp_path / "replacement.json"
        replacement.write_text(after, encoding="utf-8")
        os.utime(replacement, ns=(initial_stat.st_atime_ns, initial_stat.st_mtime_ns))
        replacement.replace(path)

        assert path.stat().st_size == initial_stat.st_size
        assert path.stat().st_mtime_ns == initial_stat.st_mtime_ns
        assert path.stat().st_ino != initial_stat.st_ino
        assert _read_artifact(path, kind) == _expected_artifact(after, kind)


@pytest.mark.parametrize("kind", ["json", "sha256"])
def test_deleted_and_recreated_artifact_does_not_return_cached_scores(tmp_path, kind):
    path = tmp_path / "summary.json"
    before = '{"score": 0.1}'
    after = '{"score": 0.9}'
    path.write_text(before, encoding="utf-8")
    with main._evaluation_artifact_read_scope():
        assert _read_artifact(path, kind) == _expected_artifact(before, kind)

        path.unlink()
        assert _read_artifact(path, kind) == ({} if kind == "json" else None)

        path.write_text(after, encoding="utf-8")
        assert _read_artifact(path, kind) == _expected_artifact(after, kind)


def test_failed_json_parse_does_not_preserve_previous_scores(tmp_path):
    path = tmp_path / "summary.json"
    path.write_text('{"score":1}', encoding="utf-8")
    with main._evaluation_artifact_read_scope():
        assert main._read_json_path(path) == {"score": 1}

        path.write_text('{"score":x}', encoding="utf-8")
        assert main._read_json_path(path) == {}

        path.write_text('{"score":2}', encoding="utf-8")
        assert main._read_json_path(path) == {"score": 2}


@pytest.mark.parametrize("kind", ["json", "sha256"])
def test_replacement_during_physical_read_rejects_raced_scores(tmp_path, monkeypatch, kind):
    path = tmp_path / "summary.json"
    before = '{"score": 0.1}'
    after = '{"score": 0.9}'
    path.write_text(before, encoding="utf-8")
    replacement = tmp_path / "replacement.json"
    replacement.write_text(after, encoding="utf-8")
    original_open = Path.open
    replacement_pending = True

    class ReplacedDuringRead:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            self.stream.__enter__()
            return self

        def __exit__(self, *args):
            return self.stream.__exit__(*args)

        def fileno(self):
            return self.stream.fileno()

        def read(self, *args):
            nonlocal replacement_pending
            content = self.stream.read(*args)
            if replacement_pending:
                replacement_pending = False
                replacement.replace(path)
            return content

    def replacing_open(candidate, mode="r", *args, **kwargs):
        stream = original_open(candidate, mode, *args, **kwargs)
        if candidate == path and "r" in mode:
            return ReplacedDuringRead(stream)
        return stream

    monkeypatch.setattr(Path, "open", replacing_open)
    with main._evaluation_artifact_read_scope():
        assert _read_artifact(path, kind) == ({} if kind == "json" else None)
        assert _read_artifact(path, kind) == _expected_artifact(after, kind)


@pytest.mark.parametrize("kind", ["json", "sha256"])
def test_failed_file_read_is_retried_without_requiring_file_change(tmp_path, monkeypatch, kind):
    path = tmp_path / "summary.json"
    content = '{"score": 0.1}'
    path.write_text(content, encoding="utf-8")
    original_open = Path.open

    def failed_open(candidate, *args, **kwargs):
        if candidate == path:
            raise PermissionError("temporary artifact read failure")
        return original_open(candidate, *args, **kwargs)

    with main._evaluation_artifact_read_scope():
        with monkeypatch.context() as failed_reads:
            failed_reads.setattr(Path, "open", failed_open)
            assert _read_artifact(path, kind) == ({} if kind == "json" else None)

        assert _read_artifact(path, kind) == _expected_artifact(content, kind)


def test_separate_request_scopes_do_not_share_mutable_case_scores(tmp_path, monkeypatch):
    path = tmp_path / "cases.json"
    path.write_text('{"cases": [{"score": 0.1}]}', encoding="utf-8")
    reads = _count_file_reads(monkeypatch, path)

    with main._evaluation_artifact_read_scope():
        first = main._read_json_path(path)
        first["cases"][0]["score"] = 0.9

    with main._evaluation_artifact_read_scope():
        second = main._read_json_path(path)
        assert second == {"cases": [{"score": 0.1}]}

    assert first is not second
    assert len(reads) == 2


def test_json_reads_outside_request_scope_preserve_uncached_behavior(tmp_path, monkeypatch):
    path = tmp_path / "summary.json"
    content = '{"score": 0.1}'
    path.write_text(content, encoding="utf-8")
    reads = _count_file_reads(monkeypatch, path)

    assert main._read_json_path(path) == {"score": 0.1}
    assert main._read_json_path(path) == {"score": 0.1}
    assert len(reads) == 2
