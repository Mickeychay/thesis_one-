#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Detection Cache for Ablation Studies
==========================================

สร้าง detected-problems cache สำหรับ RQ2-5 โดยรัน L1 detection ครั้งเดียว
แล้วบันทึกผลลัพธ์ให้ ablation_study.py นำไปใช้ต่อ

Cache format:
{
  "metadata": {
    "created_at": "2026-09-08T...",
    "ground_truth": "data/expanded_ground_truth.json",
    "test_cases": 101,
    "model": "h2l/typhoon2-8b-instruct:latest",
    "repeat": 1,
    "split": "test"
  },
  "per_case": {
    "h2l/typhoon2-8b-instruct:latest": [
      {
        "case_id": "MENTAL_009",
        "repeat": 1,
        "detected_problems": [
          {"problem_code": "0101", "severity": 2, ...},
          ...
        ]
      },
      ...
    ]
  }
}

Usage:
    python build_detection_cache.py --output ablation_results/detection_cache.json
    python build_detection_cache.py --split test --max-cases 10  # Quick test
"""

import json
import hashlib
import logging
import argparse
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def file_sha256(path: Path) -> str:
    """คำนวณ SHA256 ของไฟล์"""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_ground_truth(path: str, split: str = "test", max_cases: int = None) -> List[Dict]:
    """โหลด ground truth cases"""
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    cases = data.get('cases', [])

    # กรองตาม split
    if split != "all":
        cases = [case for case in cases if case.get("split") == split]

    # จำกัดจำนวน
    if max_cases:
        cases = cases[:max_cases]

    logger.info(f"Loaded {len(cases)} cases (split={split})")
    return cases


def run_detection_for_case(runner, case: Dict) -> List[Dict]:
    """รัน L1 detection สำหรับ case เดียว"""
    case_id = case.get('case_id', 'unknown')
    text = case.get('case_description', '')

    if not text:
        logger.warning(f"Case {case_id} has no text")
        return []

    try:
        # ใช้ detect_problems() จาก EvaluationRunner
        detected = runner.detect_problems(text)

        if detected is None:
            logger.warning(f"Case {case_id}: detection returned None")
            return []

        # แปลงเป็น list of dicts
        if isinstance(detected, list):
            problems = detected
        else:
            problems = []

        logger.info(f"Case {case_id}: detected {len(problems)} problems")
        return problems

    except Exception as e:
        logger.error(f"Case {case_id}: detection failed - {e}")
        return []


def build_cache(
    ground_truth_path: str,
    output_path: str,
    split: str = "test",
    max_cases: int = None,
    model: str = "h2l/typhoon2-8b-instruct:latest",
    repeat: int = 1
):
    """สร้าง detection cache"""

    logger.info("=" * 80)
    logger.info("Building Detection Cache")
    logger.info("=" * 80)
    logger.info(f"Ground truth: {ground_truth_path}")
    logger.info(f"Split: {split}")
    logger.info(f"Model: {model}")
    logger.info(f"Repeat: {repeat}")
    logger.info(f"Output: {output_path}")
    logger.info("=" * 80)

    # โหลด cases
    cases = load_ground_truth(ground_truth_path, split, max_cases)

    # Initialize EvaluationRunner
    logger.info("Initializing EvaluationRunner (loading models)...")
    from evaluate_h2l_proper import EvaluationRunner
    runner = EvaluationRunner()
    logger.info("✅ EvaluationRunner ready")

    # รัน detection สำหรับทุก case
    per_case_results = []

    for i, case in enumerate(cases, 1):
        case_id = case.get('case_id', f'case_{i}')
        logger.info(f"[{i}/{len(cases)}] Processing {case_id}...")

        detected_problems = run_detection_for_case(runner, case)

        per_case_results.append({
            "case_id": case_id,
            "repeat": repeat,
            "detected_problems": detected_problems
        })

    # สร้าง metadata
    gt_path = Path(ground_truth_path)

    metadata = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "ground_truth": ground_truth_path,
        "ground_truth_sha256": file_sha256(gt_path) if gt_path.exists() else None,
        "test_cases": len(cases),
        "model": model,
        "repeat": repeat,
        "split": split,
        "max_cases": max_cases,
    }

    # สร้าง cache structure
    cache = {
        "metadata": metadata,
        "per_case": {
            model: per_case_results
        }
    }

    # บันทึกลงไฟล์
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open('w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

    logger.info("=" * 80)
    logger.info(f"✅ Cache saved: {output_path}")
    logger.info(f"   Total cases: {len(cases)}")
    logger.info(f"   Total problems detected: {sum(len(r['detected_problems']) for r in per_case_results)}")
    logger.info("=" * 80)

    # แสดงสถิติ
    detected_counts = [len(r['detected_problems']) for r in per_case_results]
    logger.info(f"Detection statistics:")
    logger.info(f"  Cases with 0 problems: {sum(1 for c in detected_counts if c == 0)}")
    logger.info(f"  Cases with 1+ problems: {sum(1 for c in detected_counts if c > 0)}")
    logger.info(f"  Average problems/case: {sum(detected_counts) / len(detected_counts):.2f}")
    logger.info(f"  Max problems in one case: {max(detected_counts)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Build detection cache for ablation studies')
    parser.add_argument('--ground-truth', default='data/expanded_ground_truth.json',
                        help='Path to ground truth JSON')
    parser.add_argument('--output', default='ablation_results/detection_cache.json',
                        help='Output cache file path')
    parser.add_argument('--split', choices=['all', 'train', 'test'], default='test',
                        help='Ground truth split (default: test)')
    parser.add_argument('--max-cases', type=int, default=None,
                        help='Limit number of cases (for testing)')
    parser.add_argument('--model', default='h2l/typhoon2-8b-instruct:latest',
                        help='Model identifier')
    parser.add_argument('--repeat', type=int, default=1,
                        help='Repeat number')

    args = parser.parse_args()

    build_cache(
        ground_truth_path=args.ground_truth,
        output_path=args.output,
        split=args.split,
        max_cases=args.max_cases,
        model=args.model,
        repeat=args.repeat
    )
