#!/usr/bin/env python3
"""
Quick pipeline status checker
Usage: python3 check_pipeline_status.py
"""

import json
import subprocess
import os

LOG_FILE = "/tmp/production_run_v2.log"
OUTPUT_FILE = "/Users/rischen/Documents/GitHub/thesis_one-/output/final_l1_l2.jsonl"

def check_process():
    """Check if process is running"""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "run_final_production.py"],
            capture_output=True,
            text=True
        )
        return result.returncode == 0
    except:
        return False

def get_progress():
    """Extract progress from log"""
    if not os.path.exists(LOG_FILE):
        return "Log file not found"

    with open(LOG_FILE, 'r') as f:
        lines = f.readlines()

    # Find last progress line
    progress_lines = [l for l in lines if '/' in l and 'completed' in l]
    if progress_lines:
        return progress_lines[-1].strip()
    return "No progress info"

def check_output():
    """Check output file"""
    if not os.path.exists(OUTPUT_FILE):
        return None

    # Count lines
    with open(OUTPUT_FILE, 'r') as f:
        lines = f.readlines()

    # Parse only complete JSON lines
    cases = []
    for line in lines:
        try:
            cases.append(json.loads(line))
        except json.JSONDecodeError:
            # Skip incomplete lines (file being written)
            continue

    stats = {
        'total_cases': len(cases),
        'l2_validated': sum(1 for c in cases if c.get('l2_validated')),
        'total_validations': sum(len(c.get('l2_validated', [])) for c in cases),
        'confirmed': 0,
        'rejected': 0,
        'uncertain': 0,
        'errors': 0
    }

    for case in cases:
        for item in case.get('l2_validated', []):
            if 'API error' in item.get('reasoning', ''):
                stats['errors'] += 1
            elif item.get('validated'):
                if item.get('is_valid'):
                    stats['confirmed'] += 1
                else:
                    stats['rejected'] += 1
            else:
                stats['uncertain'] += 1

    return stats

def main():
    print("="*80)
    print("PIPELINE STATUS CHECK")
    print("="*80)

    is_running = check_process()
    print(f"\nProcess Status: {'🏃 RUNNING' if is_running else '✅ COMPLETED'}")

    progress = get_progress()
    print(f"\nLatest Progress:\n  {progress}")

    stats = check_output()
    if stats:
        print(f"\nOutput Statistics:")
        print(f"  Total Cases: {stats['total_cases']}")
        print(f"  Cases with L2: {stats['l2_validated']}")
        print(f"  Total L2 Validations: {stats['total_validations']}")
        print(f"  ✓ Confirmed: {stats['confirmed']}")
        print(f"  ✗ Rejected: {stats['rejected']}")
        print(f"  ? Uncertain: {stats['uncertain']}")
        print(f"  ⚠ Errors: {stats['errors']}")

        if stats['total_validations'] > 0:
            success_rate = (stats['confirmed'] + stats['rejected']) / stats['total_validations'] * 100
            print(f"\n  Success Rate: {success_rate:.1f}%")
    else:
        print("\nOutput: Not yet generated")

    print("\n" + "="*80)

if __name__ == "__main__":
    main()
