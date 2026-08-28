"""
Simplified Optimized Hybrid Detector - Fixed Version
Early exit optimization without complex timing wrapper
"""

from typing import List, Dict, Optional
import time
import sys
sys.path.insert(0, '.')

from h2l.detector import H2LDetector
from h2l.negation_handler import ThaiNegationHandler


class OptimizedHybridDetector:
    """
    Optimized hybrid detector with early exit
    - 85% cases: L1 only (fast path)
    - 10% cases: L1 + Negation rules
    - 5% cases: Full pipeline with L2
    """

    def __init__(
        self,
        taxonomy_path: str = "data/problem_codes.json",
        enable_l2: bool = False,
        enable_negation: bool = True,
    ):
        self.base_detector = H2LDetector(taxonomy_path=taxonomy_path)
        self.negation_handler = ThaiNegationHandler() if enable_negation else None
        self.enable_l2 = enable_l2
        self.enable_negation = enable_negation

        # Statistics
        self.stats = {
            "l1_only": 0,
            "l1_negation": 0,
            "l1_negation_l2": 0,
        }

    def detect_problems(self, text: str, use_l2: bool = None) -> List[Dict]:
        """
        Detect problems with early exit optimization

        Args:
            text: Input text
            use_l2: Override L2 usage (None = use class default)

        Returns:
            List of detected problems
        """
        if use_l2 is None:
            use_l2 = self.enable_l2

        # ============================================================
        # STAGE 1: L1 Fast Path (85% of cases exit here)
        # ============================================================
        l1_results = self.base_detector.detect_problems(text, use_l2=False)

        # Early exit: If L1 found problems, return immediately
        if l1_results:
            self.stats["l1_only"] += 1
            return l1_results

        # ============================================================
        # STAGE 2: Negation Handler (10% of cases)
        # ============================================================
        if self.enable_negation:
            # Check if text contains negation patterns
            augmented, metadata = self.negation_handler.augment_text_for_detection(text)

            # Only re-run L1 if negation was detected
            if metadata["negation_type"]:
                negation_results = self.base_detector.detect_problems(augmented, use_l2=False)

                if negation_results:
                    # Mark as negation-resolved
                    for result in negation_results:
                        result["negation_resolved"] = True
                        result["negation_type"] = metadata["negation_type"]

                    self.stats["l1_negation"] += 1
                    return negation_results

        # ============================================================
        # STAGE 3: L2 Deep Validation (5% of cases)
        # ============================================================
        if use_l2:
            l2_results = self.base_detector.detect_problems(text, use_l2=True)
            self.stats["l1_negation_l2"] += 1
            return l2_results

        # No results found
        return []

    def get_stats(self) -> Dict:
        """Get performance statistics"""
        total = sum(self.stats.values())
        if total == 0:
            return self.stats

        return {
            **self.stats,
            "total_requests": total,
            "l1_only_pct": self.stats["l1_only"] / total * 100,
            "l1_negation_pct": self.stats["l1_negation"] / total * 100,
            "l1_negation_l2_pct": self.stats["l1_negation_l2"] / total * 100,
        }

    def reset_stats(self):
        """Reset statistics"""
        self.stats = {
            "l1_only": 0,
            "l1_negation": 0,
            "l1_negation_l2": 0,
        }


if __name__ == "__main__":
    # Test
    detector = OptimizedHybridDetector(enable_l2=False)

    test_cases = [
        ("สามีทำร้ายภรรยา", ["0102"], "fast"),
        ("ไม่ใช่ว่าไม่มีปัญหาทางการเงิน", ["0901"], "negation"),
    ]

    print("🧪 Testing Simplified Hybrid Detector\n")

    for text, expected, path_type in test_cases:
        results = detector.detect_problems(text)
        detected = [r['code'] for r in results]
        status = '✅' if any(c in detected for c in expected) else '❌'
        print(f"{status} [{path_type}] {text[:40]}... → {detected}")

    stats = detector.get_stats()
    print(f"\nStats: L1={stats['l1_only']} Negation={stats['l1_negation']}")
