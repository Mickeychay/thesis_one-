"""
Final Production Run with Optimized Settings

Based on 3-model comparison results:
- Model: Typhoon 8B (73% accuracy, 2.27s/validation)
- Workers: 3 (reduced from 6 to prevent timeout)
- Timeout: 15s (reduced from 30s)
- Retries: 2 (new feature)

Expected time: ~45-60 minutes for 226 cases
"""

import json
import sys
import time
from pathlib import Path
from optimized_pipeline import OptimizedDetectionPipeline

# Force unbuffered output
sys.stdout = sys.__stdout__
sys.stderr = sys.__stderr__

def main():
    print("=" * 80)
    print("FINAL PRODUCTION RUN - Thesis Dataset")
    print("=" * 80)

    # Paths
    ROOT = Path(__file__).parent.parent
    input_file = ROOT / 'data' / 'expanded_ground_truth.json'
    taxonomy_path = ROOT / 'data' / 'problem_codes.json'

    output_l1 = ROOT / 'output' / 'final_l1_only.jsonl'
    output_l1_l2 = ROOT / 'output' / 'final_l1_l2.jsonl'

    # Ensure output directory
    output_l1.parent.mkdir(exist_ok=True)

    # Settings
    print("\n⚙️ Configuration:")
    print(f"  Model: Typhoon Gemma 4B (scb10x/typhoon2.1-gemma3-4b)")
    print(f"  Input: {input_file}")
    print(f"  Cases: 226")
    print(f"  L1 Batch Size: 32")
    print(f"  L2 Workers: 4 (faster model)")
    print(f"  L2 Timeout: 10s per validation")
    print(f"  L2 Retries: 2")

    # Create pipeline
    pipeline = OptimizedDetectionPipeline(
        taxonomy_path=str(taxonomy_path),
        batch_size=32,
        l2_workers=4,  # Increased for faster model
        enable_l2=True
    )

    print("\n" + "=" * 80)
    print("STAGE 1: L1-Only Detection")
    print("=" * 80)

    start_l1 = time.time()

    # Run L1 only
    pipeline.enable_l2 = False
    stats_l1 = pipeline.process_file(str(input_file), str(output_l1))

    time_l1 = time.time() - start_l1

    print(f"\n✅ L1 Complete!")
    print(f"  Time: {time_l1:.2f}s")
    print(f"  Cases: {stats_l1['total_cases']}")
    print(f"  Output: {output_l1}")

    print("\n" + "=" * 80)
    print("STAGE 2: L1 + L2 Validation")
    print("=" * 80)

    start_l2 = time.time()

    # Run L1 + L2
    pipeline.enable_l2 = True
    stats_l2 = pipeline.process_file(str(input_file), str(output_l1_l2))

    time_l2 = time.time() - start_l2

    print(f"\n✅ L1+L2 Complete!")
    print(f"  Time: {time_l2:.2f}s")
    print(f"  Cases: {stats_l2['total_cases']}")
    print(f"  L2 validations: {stats_l2['l2_triggered']}")
    print(f"  Output: {output_l1_l2}")

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)

    total_time = time_l1 + time_l2

    print(f"\n⏱️ Time:")
    print(f"  L1 Only: {time_l1:.2f}s ({time_l1/60:.1f} min)")
    print(f"  L1+L2: {time_l2:.2f}s ({time_l2/60:.1f} min)")
    print(f"  Total: {total_time:.2f}s ({total_time/60:.1f} min)")

    print(f"\n📊 Detection:")
    print(f"  L1 cases processed: {stats_l1['total_cases']}")
    print(f"  L2 validations: {stats_l2['l2_triggered']}")

    if stats_l2['l2_triggered'] > 0:
        avg_time = stats_l2['l2_time'] / stats_l2['l2_triggered']
        print(f"  Avg validation time: {avg_time:.2f}s")

    print(f"\n📁 Output Files:")
    print(f"  1. {output_l1}")
    print(f"     → L1 keyword detection only")
    print(f"  2. {output_l1_l2}")
    print(f"     → L1 + L2 LLM validation")

    print("\n" + "=" * 80)
    print("✅ PRODUCTION RUN COMPLETE!")
    print("=" * 80)

    print("\n📝 Next Steps:")
    print("  1. Run evaluation: python3 evaluate_results.py")
    print("  2. Compare L1 vs L1+L2 performance")
    print("  3. Write thesis results chapter")


if __name__ == '__main__':
    main()
