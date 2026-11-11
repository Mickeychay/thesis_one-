# Evaluation artifact cache regression tests

Added `tests/test_evaluation_artifact_cache.py` only. No API edits.

Agreed contract with provenance_data:

- `_evaluation_artifact_read_scope()` keeps parsed JSON request-local.
- `_read_json_path` reads an unchanged file physically once per scope.
- `_file_sha256` uses a bounded global hash cache with a stat-version key.
- JSON and SHA have separate I/O caches: one JSON read plus one hash read.
- Every access detects changed version (device/inode/size/mtime_ns/ctime_ns).
- Independent scopes do not share mutable parsed scores; JSON outside a scope remains uncached.

Seventeen cases cover repeated-read/hash counts, same-size overwrites with restored mtime, atomic replacement with restored mtime, deletion/recreation, invalid-JSON recovery, transient read-error recovery without file modification, separate-scope mutation isolation, and deterministic atomic replacement during a physical read. They use `Path.open`/`hashlib.sha256` counters, not wall-clock limits.

Initial red run: `python -m pytest tests/test_evaluation_artifact_cache.py -q` produced 13 failed and 1 passed because the agreed scope contextmanager was not implemented yet.

Final verification after API implementation: `python -m pytest tests/test_evaluation_artifact_cache.py -q` — 17 passed in 1.08s. No API edits by cache_tests.
