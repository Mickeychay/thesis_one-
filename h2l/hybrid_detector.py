"""
Optimized Hybrid H2L Detector
Fast path for 85% cases, deep analysis only when needed
"""

from typing import List, Dict, Optional, Tuple
from .detector import L1ContextAwareDetector, L2SemanticDetector
from .negation_handler import ThaiNegationHandler
import logging
import time

logger = logging.getLogger(__name__)


class OptimizedHybridDetector:
    """
    Multi-stage detector with early exit optimization

    Design principles:
    1. Fast path first: L1 handles majority of cases
    2. Lazy evaluation: Only compute what's needed
    3. Early exit: Stop as soon as confident
    4. No redundant work: Cache intermediate results
    """

    def __init__(
        self,
        taxonomy_path: str = "data/problem_codes.json",
        taxonomy: Dict = None,
        enable_l2: bool = True,
        enable_negation: bool = True,
        confidence_threshold: float = 0.5,
        enable_timing: bool = False
    ):
        """
        Args:
            confidence_threshold: Exit early if L1 confidence >= this
            enable_timing: Log timing for each stage
        """
        self.l1 = L1ContextAwareDetector(taxonomy_path, taxonomy)
        self.negation_handler = ThaiNegationHandler() if enable_negation else None
        self.l2 = L2SemanticDetector() if enable_l2 else None

        self.confidence_threshold = confidence_threshold
        self.enable_timing = enable_timing
        self.enable_negation = enable_negation
        self.enable_l2 = enable_l2

        # Statistics
        self.stats = {
            "l1_only": 0,
            "l1_negation": 0,
            "l1_negation_l2": 0,
            "total_time_l1": 0.0,
            "total_time_negation": 0.0,
            "total_time_l2": 0.0,
        }

        logger.info("✅ [OptimizedHybrid] Initialized with early-exit optimization")

    def detect_problems(
        self,
        text: str,
        force_l2: bool = False,
        return_timing: bool = False
    ) -> List[Dict]:
        """
        Smart detection with early exit

        Args:
            text: Input text
            force_l2: Skip early exit, always use L2
            return_timing: Include timing info in results

        Returns:
            List of detected problems with metadata
        """
        timing = {"l1": 0, "negation": 0, "l2": 0, "path": ""}

        # ============================================================
        # STAGE 1: L1 Fast Path (85% of cases exit here)
        # ============================================================
        t0 = time.time()
        l1_results = self.l1.detect(text)
        timing["l1"] = time.time() - t0

        # Early exit condition 1: High-confidence L1 results
        if l1_results and not force_l2:
            # Check if results are dict objects with confidence
            if isinstance(l1_results[0], dict):
                avg_confidence = sum(r.get('confidence', 0.5) for r in l1_results) / len(l1_results)
            else:
                # Fallback: assume list of codes
                avg_confidence = 0.5

            if avg_confidence >= self.confidence_threshold:
                timing["path"] = "l1_only"
                self.stats["l1_only"] += 1
                self.stats["total_time_l1"] += timing["l1"]

                if return_timing:
                    return self._add_timing(l1_results, timing)
                return l1_results

        # ============================================================
        # STAGE 2: Negation Handler (10% of cases)
        # ============================================================
        if self.enable_negation and (not l1_results or force_l2):
            t0 = time.time()

            # Check if text contains negation patterns
            augmented, metadata = self.negation_handler.augment_text_for_detection(text)

            timing["negation"] = time.time() - t0

            # Only re-run L1 if negation was detected
            if metadata["negation_type"]:
                t0 = time.time()
                negation_results = self.l1.detect(augmented)
                timing["l1"] += time.time() - t0

                # If negation handling found results, use them
                if negation_results:
                    # Add negation metadata
                    for result in negation_results:
                        result["negation_resolved"] = True
                        result["negation_type"] = metadata["negation_type"]

                    # Early exit condition 2: Negation-resolved results
                    if not force_l2:
                        timing["path"] = "l1_negation"
                        self.stats["l1_negation"] += 1
                        self.stats["total_time_l1"] += timing["l1"]
                        self.stats["total_time_negation"] += timing["negation"]

                        if return_timing:
                            return self._add_timing(negation_results, timing)
                        return negation_results

                    l1_results = negation_results

        # ============================================================
        # STAGE 3: L2 Deep Validation (5% of cases)
        # ============================================================
        if self.enable_l2 and (force_l2 or not l1_results):
            t0 = time.time()

            # L2 semantic detection
            l2_results = self.l2.detect(text)

            timing["l2"] = time.time() - t0
            timing["path"] = "l1_negation_l2" if timing["negation"] > 0 else "l1_l2"

            self.stats["l1_negation_l2"] += 1
            self.stats["total_time_l1"] += timing["l1"]
            self.stats["total_time_negation"] += timing["negation"]
            self.stats["total_time_l2"] += timing["l2"]

            # Merge L1 and L2 results
            final_results = self._merge_results(l1_results, l2_results)

            if return_timing:
                return self._add_timing(final_results, timing)
            return final_results

        # Default: return L1 results (even if empty)
        timing["path"] = "l1_only"
        self.stats["l1_only"] += 1
        self.stats["total_time_l1"] += timing["l1"]

        if return_timing:
            return self._add_timing(l1_results, timing)
        return l1_results

    def _merge_results(
        self,
        l1_results: List[Dict],
        l2_results: List[Dict]
    ) -> List[Dict]:
        """Merge L1 and L2 results, preferring L2 for conflicts"""
        if not l1_results:
            return l2_results
        if not l2_results:
            return l1_results

        # Use L2 codes as base
        l2_codes = {r['code'] for r in l2_results}

        # Add L1 results that L2 didn't find
        merged = list(l2_results)
        for l1_result in l1_results:
            if l1_result['code'] not in l2_codes:
                l1_result['source'] = 'L1'
                merged.append(l1_result)

        return merged

    def _add_timing(
        self,
        results: List,
        timing: Dict
    ) -> List[Dict]:
        """Add timing metadata to results"""
        if not results:
            return []

        # Convert results to list of dicts if needed
        output = []
        for result in results:
            if isinstance(result, dict):
                result["timing"] = timing
                output.append(result)
            else:
                # If result is not a dict, wrap it
                output.append({"code": str(result), "timing": timing})

        return output

    def get_stats(self) -> Dict:
        """Get performance statistics"""
        total = sum([
            self.stats["l1_only"],
            self.stats["l1_negation"],
            self.stats["l1_negation_l2"]
        ])

        if total == 0:
            return self.stats

        avg_time_l1 = self.stats["total_time_l1"] / total if total > 0 else 0
        avg_time_negation = (
            self.stats["total_time_negation"] / self.stats["l1_negation"]
            if self.stats["l1_negation"] > 0 else 0
        )
        avg_time_l2 = (
            self.stats["total_time_l2"] / self.stats["l1_negation_l2"]
            if self.stats["l1_negation_l2"] > 0 else 0
        )

        return {
            **self.stats,
            "total_requests": total,
            "l1_only_pct": self.stats["l1_only"] / total * 100,
            "l1_negation_pct": self.stats["l1_negation"] / total * 100,
            "l1_negation_l2_pct": self.stats["l1_negation_l2"] / total * 100,
            "avg_time_l1_ms": avg_time_l1 * 1000,
            "avg_time_negation_ms": avg_time_negation * 1000,
            "avg_time_l2_ms": avg_time_l2 * 1000,
        }

    def reset_stats(self):
        """Reset performance statistics"""
        self.stats = {
            "l1_only": 0,
            "l1_negation": 0,
            "l1_negation_l2": 0,
            "total_time_l1": 0.0,
            "total_time_negation": 0.0,
            "total_time_l2": 0.0,
        }


# Convenience alias for backward compatibility
HybridH2LDetector = OptimizedHybridDetector
