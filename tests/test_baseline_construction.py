#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Both evaluation entry points must be able to construct every baseline.

`eval/run_benchmark.py` shipped with two imports that resolve to nothing in this
repository:

    from unified_baselines import BASELINE_REGISTRY   # module does not exist
    'module': 'retrieval_engine'                      # module does not exist

So all four baselines — bm25_only, naive_rag, hyde, basic — raised
ModuleNotFoundError the moment anything asked for them, meaning that code path
had never been executed. The file is not dead: tests import its EvaluationRunner,
and `scripts/summarize_adversarial_stress_test.py` and
`scripts/build_chapter4_evidence.py` hash it as the evaluation code behind
reported figures. A provenance record pointing at a module that cannot build its
baselines is worse than no record.

These tests construct each baseline through both runners. They need the vector
index and the BM25 corpus on disk but never call an LLM, so they are safe in the
default suite.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

BASELINE_STRATEGIES = ("bm25_only", "naive_rag", "hyde", "basic")

# Loading the index and tokenising 896 documents is slow, so both runners are
# built once for the whole class rather than per test.
_INDEX_REQUIRED = ROOT / "data/vector_db_lancedb/metadata.json"


@unittest.skipUnless(_INDEX_REQUIRED.exists(), "vector index not present")
class TestBaselinesConstructInBothRunners(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from eval.evaluate_h2l_proper import EvaluationRunner as ProperRunner
        from eval.run_benchmark import EvaluationRunner as BenchmarkRunner

        cls.proper = ProperRunner()
        cls.benchmark = BenchmarkRunner()

    def test_run_benchmark_constructs_every_baseline(self):
        failures = {}
        for strategy in BASELINE_STRATEGIES:
            try:
                self.benchmark._get_retriever(strategy)
            except Exception as exc:  # noqa: BLE001 - reporting all failures at once
                failures[strategy] = f"{type(exc).__name__}: {exc}"
        self.assertEqual(
            failures,
            {},
            "eval/run_benchmark.py cannot construct these baselines: " f"{failures}",
        )

    def test_proper_evaluator_constructs_every_baseline(self):
        failures = {}
        for strategy in BASELINE_STRATEGIES:
            try:
                self.proper._get_retriever(strategy)
            except Exception as exc:  # noqa: BLE001
                failures[strategy] = f"{type(exc).__name__}: {exc}"
        self.assertEqual(failures, {}, f"evaluate_h2l_proper.py cannot construct: {failures}")

    def test_both_runners_pick_the_same_class_per_baseline(self):
        """A provenance hash is only meaningful if the two agree on what ran."""
        mismatches = {}
        for strategy in BASELINE_STRATEGIES:
            proper_cls = type(self.proper._get_retriever(strategy)).__name__
            benchmark_cls = type(self.benchmark._get_retriever(strategy)).__name__
            if proper_cls != benchmark_cls:
                mismatches[strategy] = (proper_cls, benchmark_cls)
        self.assertEqual(
            mismatches,
            {},
            f"the two runners build different classes for: {mismatches}",
        )


class TestNoReferencesToNonexistentModules(unittest.TestCase):
    """Catch the class of defect statically, without loading the index.

    Only *primary* references count. `api/main.py` and `orchestrator.py` name
    these modules inside `except ImportError:` fallbacks whose primary import
    (`eval.baselines`, `h2l.retriever`) resolves correctly — that is a
    deliberate compatibility shim for older checkouts, not a broken path. What
    broke `run_benchmark.py` was naming a phantom module as the only import.
    """

    PHANTOM_MODULES = ("unified_baselines", "retrieval_engine")

    def _production_sources(self):
        """Source files of this checkout only.

        `.claude/` is skipped because it holds git worktrees of other branches;
        scanning them would make this test's result depend on which branches are
        checked out locally rather than on the commit under test.
        """
        for path in ROOT.rglob("*.py"):
            text = str(path)
            if (
                ".venv" in text
                or "node_modules" in text
                or "/tests/" in text
                or "/.claude/" in text
            ):
                continue
            yield path

    def test_phantom_modules_do_not_exist(self):
        """Guard the premise: if someone adds these modules, relax this test."""
        for module in self.PHANTOM_MODULES:
            self.assertFalse(
                list(ROOT.rglob(f"{module}.py")),
                f"{module}.py now exists; the import guard below is obsolete",
            )

    def _unguarded_phantom_imports(self, tree, source_name):
        """Phantom imports that are not inside an ImportError fallback."""
        import ast

        # Every import statement that sits inside an `except ImportError` handler.
        guarded = set()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Try):
                continue
            for handler in node.handlers:
                names = []
                if isinstance(handler.type, ast.Name):
                    names = [handler.type.id]
                elif isinstance(handler.type, ast.Tuple):
                    names = [e.id for e in handler.type.elts if isinstance(e, ast.Name)]
                if "ImportError" not in names and "ModuleNotFoundError" not in names:
                    continue
                for inner in ast.walk(handler):
                    if isinstance(inner, (ast.Import, ast.ImportFrom)):
                        guarded.add(id(inner))

        offenders = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
            elif isinstance(node, ast.Import):
                module = node.names[0].name if node.names else ""
            else:
                continue
            if module.split(".")[0] not in self.PHANTOM_MODULES:
                continue
            if id(node) in guarded:
                continue  # a documented fallback with a working primary
            offenders.append(f"{source_name}:{node.lineno}: imports {module}")
        return offenders

    def test_no_source_imports_a_phantom_module_as_its_primary(self):
        import ast

        offenders = []
        for path in self._production_sources():
            try:
                tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                continue
            offenders.extend(
                self._unguarded_phantom_imports(tree, str(path.relative_to(ROOT)))
            )
        self.assertEqual(
            offenders,
            [],
            "these imports name a module that does not exist and have no fallback, "
            f"so the code path cannot run: {offenders}",
        )

    def test_no_strategy_config_names_a_phantom_module(self):
        """`'module': 'retrieval_engine'` fed importlib and always raised."""
        offenders = []
        for path in self._production_sources():
            for line_number, line in enumerate(
                path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1
            ):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                for module in self.PHANTOM_MODULES:
                    if f"'module': '{module}'" in stripped or f'"module": "{module}"' in stripped:
                        offenders.append(
                            f"{path.relative_to(ROOT)}:{line_number}: {stripped}"
                        )
        self.assertEqual(
            offenders,
            [],
            f"a strategy config points importlib at a missing module: {offenders}",
        )

    def test_fallback_shims_still_have_a_working_primary(self):
        """A fallback is only acceptable while the primary import resolves."""
        import importlib

        for module in ("eval.baselines", "h2l.retriever"):
            importlib.import_module(module)


if __name__ == "__main__":
    unittest.main()
