#!/usr/bin/env python3
"""Embed audited paired retrieval observations into a portable, single-file dashboard."""
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'frontend/dashboard/clinical-dashboard.template.html'
DATA = ROOT / 'frontend/public/clinical-dashboard-data.json'
OUTPUT = ROOT / 'frontend/public/clinical-dashboard.html'


def build():
    template = TEMPLATE.read_text(encoding='utf-8')
    if template.count('__CLINICAL_DATA_JSON__') != 1:
        raise ValueError('Dashboard template must contain exactly one data slot')
    with tempfile.TemporaryDirectory(prefix='h2l-dashboard-css-') as directory:
        input_css = Path(directory) / 'input.css'
        output_css = Path(directory) / 'output.css'
        input_css.write_text('@tailwind base;\n@tailwind components;\n@tailwind utilities;\n')
        subprocess.run(['node', str(ROOT / 'frontend/node_modules/tailwindcss/lib/cli.js'),
                        '-i', str(input_css), '-o', str(output_css),
                        '--content', str(TEMPLATE), '--minify'], check=True, cwd=ROOT / 'frontend')
        template = template.replace('__TAILWIND_CSS__', output_css.read_text())
    data = json.loads(DATA.read_text(encoding='utf-8'))
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    OUTPUT.write_text(template.replace('__CLINICAL_DATA_JSON__', payload), encoding='utf-8')
    return OUTPUT


if __name__ == '__main__':
    print(build().relative_to(ROOT))
