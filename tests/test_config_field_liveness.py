#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every H2LConfigV3 field is either read by the code or labelled as inert.

A tunable that nothing reads is a reproducibility trap: an ablation or
sensitivity sweep over it produces a row of zeros that reads as "this component
does not matter" when the truth is "this switch does nothing". The project has
already been bitten twice — `L1_WEIGHT_BETA` (RQ1 ran the same pipeline twice)
and `MARGIN_M` (swept without embeddings, so the branch never executed).

This test does not forbid inert fields; removing them would break external
callers that construct a config. It requires that an inert field say so in its
declaration comment, so nobody sweeps it by accident.

It also pins the two correctness fixes in this area:
  * adaptive-α centring derives from the configured γ/δ instead of their defaults
  * IDF_CORPUS_SIZE is documented as a fixed estimate, not "updated at runtime"
"""

import dataclasses
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from h2l.core import (  # noqa: E402
    DEFAULT_CONFIG_V3,
    H2LConfigV3,
    TYPICAL_CONFIDENCE,
    TYPICAL_PROBLEM_COUNT,
    calculate_adaptive_alpha,
    calculate_idf_weight,
)

CORE_PATH = ROOT / "h2l/core.py"
CORE_SOURCE = CORE_PATH.read_text(encoding="utf-8")

# Fields known to be inert. Each must carry a comment saying so; the test checks
# both directions, so a field that becomes live must be removed from this set.
KNOWN_INERT = {
    "EPSILON": "DECLARED BUT UNUSED",
    "PROBLEM_RELEVANCE_WEIGHT": "DECLARED BUT UNUSED",
    "L1_WEIGHT_BETA": "DOCUMENTED BUT UNIMPLEMENTED",
}


def _production_sources():
    """Every .py file outside tests and vendored trees.

    `.claude/` is excluded because it holds git worktrees of other branches
    (`git worktree list` confirms them). Scanning those makes the result depend on
    whichever branches happen to be checked out locally, so the same commit would
    pass on one machine and fail on another.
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


def _read_sites(field: str) -> dict:
    """Count attribute reads of `field`, excluding its own declaration line.

    Counts `config.F`, `self.F`, `cfg.F` and `getattr(x, "F")` — the config is
    read both from outside (`config.F`) and from its own methods (`self.F`), so
    matching only the former is what made an earlier audit of mine call the
    ADAPTIVE_WINDOW_* family dead when it is not.
    """
    pattern = re.compile(rf"(?:\.{field}\b)|(?:getattr\([^,]+,\s*['\"]{field}['\"])")
    declaration = re.compile(rf"\s*{field}\s*:")
    sites = {}
    for path in _production_sources():
        count = 0
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if declaration.match(line):
                continue
            if pattern.search(line):
                count += 1
        if count:
            sites[str(path.relative_to(ROOT))] = count
    return sites


class TestConfigFieldsAreLiveOrLabelled(unittest.TestCase):
    def setUp(self):
        self.fields = [f.name for f in dataclasses.fields(H2LConfigV3)]

    def test_every_inert_field_is_labelled_in_its_declaration(self):
        for field, label in KNOWN_INERT.items():
            self.assertIn(field, self.fields, f"{field} no longer exists")
            match = re.search(rf"^\s*{field}\s*:.*$", CORE_SOURCE, re.MULTILINE)
            self.assertIsNotNone(match, f"{field} declaration not found")
            self.assertIn(
                label,
                match.group(0),
                f"{field} is inert but its declaration does not say so",
            )

    def test_no_unlabelled_field_is_dead(self):
        dead = [
            field
            for field in self.fields
            if field not in KNOWN_INERT and not _read_sites(field)
        ]
        self.assertEqual(
            dead,
            [],
            "these config fields are never read and are not labelled inert; "
            f"either wire them up or document them: {dead}",
        )

    def test_labelled_fields_really_are_inert(self):
        """If a field becomes live, drop it from KNOWN_INERT rather than lying."""
        for field in KNOWN_INERT:
            sites = _read_sites(field)
            # eval/ablation_study.py mentions L1_WEIGHT_BETA only in a warning
            # docstring, which is a mention rather than a read.
            self.assertEqual(
                {k: v for k, v in sites.items() if not k.startswith("eval/")},
                {},
                f"{field} is now read at {sites}; remove it from KNOWN_INERT",
            )


class TestAdaptiveAlphaCentringUsesConfiguredParameters(unittest.TestCase):
    """z_center must derive from γ and δ, not from their default values.

    It was the literal `0.3 * 2.0 + 0.5 * 0.7`. A sweep over γ or δ therefore
    moved z without moving the centre, so part of any measured sensitivity was
    the centre drifting rather than the parameter acting.
    """

    @staticmethod
    def _config(**overrides):
        config = H2LConfigV3()
        for key, value in overrides.items():
            setattr(config, key, value)
        return config

    def test_alpha_equals_base_at_the_typical_case_for_any_gamma_and_delta(self):
        typical = [{"confidence": TYPICAL_CONFIDENCE}] * int(TYPICAL_PROBLEM_COUNT)
        for gamma, delta in ((0.3, 0.5), (0.6, 0.5), (0.3, 1.0), (0.15, 0.25), (0.45, 0.75)):
            with self.subTest(gamma=gamma, delta=delta):
                alpha = calculate_adaptive_alpha(
                    typical,
                    self._config(
                        ADAPTIVE_ALPHA_GAMMA=gamma, ADAPTIVE_ALPHA_DELTA=delta, ALPHA=1.0
                    ),
                    1.0,
                )
                self.assertAlmostEqual(alpha, 1.0, places=9)

    def test_default_behaviour_is_unchanged_by_the_fix(self):
        """The reported artifacts must not need regeneration.

        With the default γ=0.3 / δ=0.5 the derived centre equals the old literal
        0.95, so every published number is unaffected.
        """
        derived = (
            DEFAULT_CONFIG_V3.ADAPTIVE_ALPHA_GAMMA * TYPICAL_PROBLEM_COUNT
            + DEFAULT_CONFIG_V3.ADAPTIVE_ALPHA_DELTA * TYPICAL_CONFIDENCE
        )
        self.assertAlmostEqual(derived, 0.95, places=9)

    def test_no_hardcoded_centre_remains(self):
        """The literal may appear in the explanatory comment, not in code."""
        offenders = [
            line
            for line in CORE_SOURCE.splitlines()
            if "0.3 * 2.0 + 0.5 * 0.7" in line and not line.lstrip().startswith("#")
        ]
        self.assertEqual(
            offenders, [], f"adaptive-α centre is hardcoded again: {offenders}"
        )


class TestIdfCorpusSizeIsHonestlyDocumented(unittest.TestCase):
    """IDF_CORPUS_SIZE said "updated at runtime" but is never assigned."""

    def test_it_is_never_assigned_anywhere(self):
        assignment = re.compile(r"IDF_CORPUS_SIZE\s*=")
        offenders = []
        for path in _production_sources():
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                stripped = line.strip()
                if assignment.search(stripped) and ":" not in stripped.split("=")[0]:
                    offenders.append(f"{path.relative_to(ROOT)}: {stripped}")
        # If this ever fires, the field really is updated at runtime and the
        # declaration comment should be changed back.
        self.assertEqual(offenders, [], f"IDF_CORPUS_SIZE is assigned at {offenders}")

    def test_declaration_does_not_claim_runtime_updates(self):
        match = re.search(r"^\s*IDF_CORPUS_SIZE\s*:.*$", CORE_SOURCE, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertNotIn("updated at runtime", match.group(0))

    def test_corpus_size_does_not_change_scores_because_idf_saturates(self):
        """Justifies leaving 500 in place against a 896-chunk corpus."""
        problem = {
            "code": "1001",
            "name": "ไม่มีรายได้",
            "keywords": ["รายได้", "เงิน", "ยากจน"],
        }
        at_declared = calculate_idf_weight(problem, config=self._config(500))
        at_real = calculate_idf_weight(problem, config=self._config(896))
        self.assertAlmostEqual(at_declared, at_real, places=9)
        self.assertAlmostEqual(at_declared, DEFAULT_CONFIG_V3.IDF_MAX, places=9)

    @staticmethod
    def _config(corpus_size):
        config = H2LConfigV3()
        config.IDF_CORPUS_SIZE = corpus_size
        return config


if __name__ == "__main__":
    unittest.main()
