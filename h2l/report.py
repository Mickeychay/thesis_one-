"""Assemble the cross-configuration comparison table for the paper.

Takes the evaluation JSONs produced by :mod:`h2l.evaluate` — one per system
configuration — and emits the same table as console text, CSV and LaTeX so the
manuscript, the appendix and the repository never drift apart.

Each configuration contributes one row per requested arm, e.g.::

    python3 -m h2l.report \\
        "L1 (strict)=output/runs/test_l1_strict_evaluation.json:l1" \\
        "L1 (derived)=output/runs/test_typhoon8b_evaluation.json:l1" \\
        "H2L + Typhoon 8B=output/runs/test_typhoon8b_evaluation.json:h2l"
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

COLUMNS: Tuple[Tuple[str, str, str], ...] = (
    ("micro_precision", "micro-P", "{:.3f}"),
    ("micro_recall", "micro-R", "{:.3f}"),
    ("micro_f1", "micro-F1", "{:.3f}"),
    ("micro_f2", "micro-F2", "{:.3f}"),
    ("macro_f1", "macro-F1", "{:.3f}"),
    ("tp", "TP", "{:d}"),
    ("fp", "FP", "{:d}"),
    ("fn", "FN", "{:d}"),
)


def parse_spec(spec: str) -> Tuple[str, Path, str]:
    """Parse ``label=path/to/evaluation.json:arm``.

    Split at the *last* ``=`` so that labels may contain one — "H2L = L1 + L2"
    is a natural thing to write, whereas a path containing ``=`` is not.
    """
    if "=" not in spec:
        raise ValueError(f"missing 'label=' in {spec!r}")
    label, _, remainder = spec.rpartition("=")
    path_text, _, arm = remainder.rpartition(":")
    if not path_text or arm not in {"l1", "h2l"}:
        raise ValueError(
            f"{spec!r} must end in ':l1' or ':h2l' after the evaluation path"
        )
    return label.strip(), Path(path_text), arm


def collect(specs: Sequence[str]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for spec in specs:
        label, path, arm = parse_spec(spec)
        evaluation = json.loads(path.read_text(encoding="utf-8"))
        overall = evaluation["arms"][arm]["overall"]
        runtime = evaluation.get("runtime", {})
        rows.append(
            {
                "configuration": label,
                "model": evaluation["metadata"].get("model") or "—",
                "cases": overall["cases"],
                "seconds_per_case": runtime.get(
                    "h2l_mean_seconds" if arm == "h2l" else "l1_mean_seconds", 0.0
                ),
                **{key: overall[key] for key, _, _ in COLUMNS},
            }
        )
    return rows


def render_console(rows: Sequence[Dict[str, object]]) -> str:
    width = max(len(str(r["configuration"])) for r in rows) + 2
    header = f"{'configuration':<{width}}" + "".join(
        f"{title:>10}" for _, title, _ in COLUMNS
    ) + f"{'s/case':>10}"
    lines = ["=" * len(header), header, "-" * len(header)]
    best_f1 = max(float(r["micro_f1"]) for r in rows)
    for row in rows:
        cells = "".join(
            f"{fmt.format(row[key]):>10}" for key, _, fmt in COLUMNS
        )
        marker = "  *" if float(row["micro_f1"]) == best_f1 else ""
        lines.append(
            f"{row['configuration']:<{width}}{cells}"
            f"{row['seconds_per_case']:>10.2f}{marker}"
        )
    lines.append("=" * len(header))
    lines.append("* highest micro-F1")
    return "\n".join(lines)


def render_latex(rows: Sequence[Dict[str, object]], caption: str, label: str) -> str:
    columns = "l" + "r" * (len(COLUMNS) + 1)
    head = " & ".join(["Configuration", *[t for _, t, _ in COLUMNS], "s/case"])
    body = []
    for row in rows:
        cells = [str(row["configuration"]).replace("&", r"\&")]
        cells += [fmt.format(row[key]) for key, _, fmt in COLUMNS]
        cells.append(f"{row['seconds_per_case']:.2f}")
        body.append(" & ".join(cells) + r" \\")
    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            rf"\caption{{{caption}}}",
            rf"\label{{{label}}}",
            rf"\begin{{tabular}}{{{columns}}}",
            r"\hline",
            head + r" \\",
            r"\hline",
            *body,
            r"\hline",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "specs", nargs="+", help="label=path/to/evaluation.json:{l1|h2l}"
    )
    parser.add_argument("--out-dir", type=Path, default=ROOT / "output" / "runs")
    parser.add_argument("--basename", default="configuration_comparison")
    parser.add_argument(
        "--caption",
        default="Detection performance by system configuration (test split, n=101).",
    )
    parser.add_argument("--latex-label", default="tab:config-comparison")
    args = parser.parse_args(argv)

    rows = collect(args.specs)
    print(render_console(rows))

    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.out_dir / f"{args.basename}.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    tex_path = args.out_dir / f"{args.basename}.tex"
    tex_path.write_text(
        render_latex(rows, args.caption, args.latex_label), encoding="utf-8"
    )

    print(f"\ncsv:   {csv_path}\nlatex: {tex_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
