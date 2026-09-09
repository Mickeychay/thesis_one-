#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deprecated: this script wrote `master_thesis_table.tex` from a literal string.

Every number in that literal was typed by hand, and three of them had drifted
away from the artifacts by the time the table was audited on 2026-09-09:

    Exact Match  (1) 9.9%   -> measured 5.0%   (the literal was ~2x the truth)
    Exact Match  (2) 22.8%  -> measured 21.8%
    Micro-F1     (1) 0.2310 -> artifact 0.1990
    Micro-F1     (2) 0.3120 -> artifact 0.2579

Because two scripts wrote the same .tex file, whichever ran last won, so running
this one silently reverted the artifact-derived table to the stale figures.

The single source of truth is now `summarize_thesis_master_results.py`, which
builds both the console table and the LaTeX rows from
`evaluation_results/l1_variants_evaluation.json` and the L2 model-comparison
artifact. Use that instead:

    python summarize_thesis_master_results.py

This file is kept as a tombstone rather than deleted so that anyone following an
older instruction gets an explanation instead of a missing-file error.
"""

import sys

MESSAGE = __doc__


if __name__ == "__main__":
    sys.stderr.write(MESSAGE)
    sys.stderr.write(
        "\nRefusing to overwrite evaluation_results/master_thesis_table.tex with "
        "hardcoded values.\nRun: python summarize_thesis_master_results.py\n"
    )
    raise SystemExit(1)
