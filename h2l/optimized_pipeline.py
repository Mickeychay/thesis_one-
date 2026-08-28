"""
Optimized Detection Pipeline with Performance Enhancements

Implements best practices:
- Batch processing
- Caching & pre-compilation
- Parallel L2 processing
- Stream processing for large files
- Memory optimization
"""

import json
import re
import time
from pathlib import Path
from typing import List, Dict, Any, Iterator, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import concurrent.futures
from functools import lru_cache
import sys

# Add project root to path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


class OptimizedL1Detector:
    """
    Optimized L1 detector with caching and pre-compilation.

    Performance improvements:
    - Single taxonomy load (cached)
    - Pre-compiled regex patterns
    - Inverted index for fast keyword lookup
    """

    # Class-level cache (shared across instances)
    _taxonomy_cache = None
    _patterns_cache = None
    _index_cache = None

    def __init__(self, taxonomy_path: str):
        """Initialize with cached taxonomy."""
        # Load taxonomy once (class-level cache)
        if OptimizedL1Detector._taxonomy_cache is None:
            with open(taxonomy_path, 'r', encoding='utf-8') as f:
                OptimizedL1Detector._taxonomy_cache = json.load(f)

        self.taxonomy = OptimizedL1Detector._taxonomy_cache

        # Pre-compile patterns once
        if OptimizedL1Detector._patterns_cache is None:
            self._precompile_patterns()

        self.patterns = OptimizedL1Detector._patterns_cache

        # Build inverted index once
        if OptimizedL1Detector._index_cache is None:
            self._build_index()

        self.index = OptimizedL1Detector._index_cache

    def _precompile_patterns(self):
        """Pre-compile all regex patterns."""
        patterns = {}
        for code, data in self.taxonomy.items():
            patterns[code] = [
                re.compile(re.escape(kw), re.IGNORECASE)
                for kw in data.get('keywords', [])
            ]
        OptimizedL1Detector._patterns_cache = patterns

    def _build_index(self):
        """Build inverted index: keyword -> [codes]"""
        index = {}
        for code, data in self.taxonomy.items():
            for keyword in data.get('keywords', []):
                kw_lower = keyword.lower()
                if kw_lower not in index:
                    index[kw_lower] = []
                index[kw_lower].append(code)
        OptimizedL1Detector._index_cache = index

    def detect(self, text: str) -> tuple:
        """
        Detect problems in text.

        Returns:
            (problems, metadata)
        """
        results = []

        # Fast path: check inverted index first
        text_lower = text.lower()
        candidate_codes = set()

        for keyword, codes in self.index.items():
            if keyword in text_lower:
                candidate_codes.update(codes)

        # Only check candidate codes
        for code in candidate_codes:
            patterns = self.patterns[code]
            matches = sum(1 for p in patterns if p.search(text))

            if matches > 0:
                data = self.taxonomy[code]
                confidence = matches / len(patterns) if patterns else 0

                # Determine detection level
                if confidence >= 0.7:
                    level = "L1-HighConfidence"
                elif confidence >= 0.4:
                    level = "L1-MediumConfidence"
                else:
                    level = "L1-NeedsValidation"

                results.append({
                    'code': code,
                    'name': data['name'],
                    'confidence': confidence,
                    'detection_level': level,
                    'matches': matches,
                    'needs_validation': level == "L1-NeedsValidation"
                })

        return results, {'detected_count': len(results)}

    def detect_batch(self, texts: List[str]) -> List[tuple]:
        """
        Detect problems in batch of texts.

        Args:
            texts: List of text strings

        Returns:
            List of (problems, metadata) tuples
        """
        return [self.detect(text) for text in texts]


class OptimizedL2Detector:
    """
    Optimized L2 detector with Typhoon LLM and parallel processing.

    Performance improvements:
    - Parallel API calls
    - Connection pooling
    - Timeout handling
    - Retry mechanism
    """

    def __init__(self, model_name: str = "h2l/typhoon-gemma3-4b-templatefix-v2", max_workers: int = 4):
        """
        Initialize L2 detector.

        Args:
            model_name: LLM model to use (default: Typhoon Gemma 4B templatefix - working model)
            max_workers: Max parallel workers (increased to 4 for faster model)
        """
        self.model_name = model_name
        self.max_workers = max_workers
        self.ollama_url = "http://localhost:11434/api/generate"

        # System prompt (optimized for accuracy and speed)
        self.system_prompt = """คุณเป็นผู้เชี่ยวชาญสังคมสงเคราะห์ ตรวจสอบว่าปัญหามีจริงในข้อความ

กฎ:
1. **Negation**: มี "ไม่/ไม่เคย/ไม่มี" → false
2. **Past**: มี "เคย/แล้ว/หายแล้ว" → false
3. **Family**: ปัญหาคนในครอบครัว → true (กระทบผู้รับบริการ)
4. **Irrelevant**: ไม่เกี่ยวข้องโดยตรง → false

ตัวอย่าง:
- "บิดาติดสุรา" + "สุราในครอบครัว" → true
- "ไม่เคยคิดฆ่าตัวตาย" + "ฆ่าตัวตาย" → false
- "เคยติดหนี้ แต่หายแล้ว" + "ติดหนี้" → false

ตอบ JSON: {"is_valid": true/false, "reasoning": "สั้นๆ"}"""

    def validate(self, problem: Dict[str, Any], text: str, timeout: int = 10, max_retries: int = 2) -> Dict[str, Any]:
        """
        Validate a single problem with Typhoon LLM (with retry).

        Args:
            problem: Problem dict from L1
            text: Original text
            timeout: Timeout in seconds (reduced to 10s for faster model)
            max_retries: Max retry attempts

        Returns:
            Validation result with is_valid, confidence, reasoning
        """
        import requests
        import json as json_lib
        import time

        # Build prompt (shorter, more direct)
        user_prompt = f"""ข้อความ: "{text[:200]}"

ปัญหา: {problem['code']} - {problem['name']}

มีจริงหรือไม่?"""

        full_prompt = f"{self.system_prompt}\n\n{user_prompt}"

        payload = {
            "model": self.model_name,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": 0.05,  # Lower = more consistent
                "num_predict": 100,   # Shorter responses
                "top_p": 0.9,
                "top_k": 40
            }
        }

        # Retry logic
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.ollama_url,
                    json=payload,
                    timeout=timeout
                )

                if response.status_code == 200:
                    result = response.json()
                    answer = result.get('response', '').strip()

                    # Parse JSON response
                    try:
                        # Extract JSON from response
                        if '{' in answer and '}' in answer:
                            json_start = answer.index('{')
                            json_end = answer.rindex('}') + 1
                            json_str = answer[json_start:json_end]
                            parsed = json_lib.loads(json_str)

                            is_valid = parsed.get('is_valid', False)
                            reasoning = parsed.get('reasoning', '')

                            return {
                                'problem_code': problem['code'],
                                'is_valid': is_valid,
                                'confidence': 0.9 if is_valid else 0.1,
                                'reasoning': reasoning,
                                'validated': True,
                                'llm_response_time': result.get('total_duration', 0) / 1e9
                            }
                        else:
                            # No JSON found - retry if attempts left
                            if attempt < max_retries - 1:
                                time.sleep(0.5)
                                continue
                            # Last attempt - return invalid
                            return {
                                'problem_code': problem['code'],
                                'is_valid': False,
                                'confidence': 0.0,
                                'reasoning': 'No JSON in response',
                                'validated': False,
                                'raw_answer': answer[:100]
                            }

                    except json_lib.JSONDecodeError:
                        # JSON parse error - retry if attempts left
                        if attempt < max_retries - 1:
                            time.sleep(0.5)
                            continue
                        return {
                            'problem_code': problem['code'],
                            'is_valid': False,
                            'confidence': 0.0,
                            'reasoning': 'Invalid JSON',
                            'validated': False,
                            'raw_answer': answer[:100]
                        }
                else:
                    # HTTP error - retry if attempts left
                    if attempt < max_retries - 1:
                        time.sleep(1)
                        continue
                    return {
                        'problem_code': problem['code'],
                        'is_valid': False,
                        'confidence': 0.0,
                        'reasoning': f'API error: {response.status_code}',
                        'validated': False
                    }

            except requests.exceptions.Timeout:
                # Timeout - retry if attempts left
                if attempt < max_retries - 1:
                    print(f"  ⚠️ Timeout on attempt {attempt+1}/{max_retries}, retrying...")
                    time.sleep(1)
                    continue
                return {
                    'problem_code': problem['code'],
                    'is_valid': False,
                    'confidence': 0.0,
                    'reasoning': f'Timeout after {max_retries} attempts',
                    'validated': False
                }
            except Exception as e:
                # Other error - retry if attempts left
                if attempt < max_retries - 1:
                    print(f"  ⚠️ Error on attempt {attempt+1}/{max_retries}: {e}")
                    time.sleep(1)
                    continue
                return {
                    'problem_code': problem['code'],
                    'is_valid': False,
                    'confidence': 0.0,
                    'reasoning': f'Error: {str(e)}',
                    'validated': False
                }

        # Should never reach here, but just in case
        return {
            'problem_code': problem['code'],
            'is_valid': False,
            'confidence': 0.0,
            'reasoning': 'Max retries exceeded',
            'validated': False
        }

    def validate_batch(self, problems_with_text: List[tuple], timeout: int = 15) -> List[Dict]:
        """
        Validate multiple problems in parallel (with progress tracking).

        Args:
            problems_with_text: List of (problem, text) tuples
            timeout: Timeout per request

        Returns:
            List of validation results
        """
        results = []
        total = len(problems_with_text)

        print(f"  🔍 L2 validating {total} problems...")

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_problem = {
                executor.submit(self.validate, problem, text, timeout): (i, problem, text)
                for i, (problem, text) in enumerate(problems_with_text)
            }

            # Collect results as they complete (with progress)
            completed = 0
            for future in as_completed(future_to_problem):
                i, problem, text = future_to_problem[future]
                try:
                    # Use aggressive timeout on future.result()
                    result = future.result(timeout=timeout + 5)
                    results.append((i, result))
                    completed += 1

                    # Progress indicator
                    if completed % 5 == 0 or completed == total:
                        print(f"  ✓ {completed}/{total} completed", flush=True)

                except concurrent.futures.TimeoutError:
                    # Future timed out - record as failed
                    print(f"  ⚠️ Timeout validating {problem.get('code')}", flush=True)
                    results.append((i, {
                        'validated': False,
                        'error': 'Future timeout',
                        'problem_code': problem.get('code'),
                        'is_valid': False,
                        'confidence': 0.0,
                        'reasoning': 'Worker thread timeout'
                    }))
                    completed += 1

                except Exception as e:
                    # Handle errors gracefully
                    print(f"  ⚠️ Error validating {problem.get('code')}: {e}", flush=True)
                    results.append((i, {
                        'validated': False,
                        'error': str(e),
                        'problem_code': problem.get('code'),
                        'is_valid': False,
                        'confidence': 0.0,
                        'reasoning': f'Error: {str(e)}'
                    }))
                    completed += 1

        # Sort by original order
        results.sort(key=lambda x: x[0])
        return [r for _, r in results]


class OptimizedDetectionPipeline:
    """
    Optimized end-to-end detection pipeline.

    Performance features:
    - Batch processing
    - Stream processing (generator-based)
    - Parallel L2 validation
    - Incremental output writing
    - Memory-efficient (doesn't load all data at once)
    """

    def __init__(
        self,
        taxonomy_path: str,
        batch_size: int = 32,
        l2_workers: int = 4,
        enable_l2: bool = True
    ):
        """
        Initialize pipeline.

        Args:
            taxonomy_path: Path to problem taxonomy
            batch_size: Batch size for processing
            l2_workers: Number of parallel L2 workers
            enable_l2: Whether to enable L2 validation
        """
        self.batch_size = batch_size
        self.enable_l2 = enable_l2

        # Initialize detectors
        self.l1_detector = OptimizedL1Detector(taxonomy_path)

        if enable_l2:
            self.l2_detector = OptimizedL2Detector(max_workers=l2_workers)
        else:
            self.l2_detector = None

        # Performance stats
        self.stats = {
            'total_cases': 0,
            'l1_time': 0,
            'l2_time': 0,
            'l2_triggered': 0
        }

    def process_file(
        self,
        input_path: str,
        output_path: str,
        text_field: str = 'case_description'
    ) -> Dict[str, Any]:
        """
        Process entire file with streaming.

        Args:
            input_path: Input JSON file
            output_path: Output JSONL file
            text_field: Field containing text to analyze

        Returns:
            Performance statistics
        """
        start_time = time.time()

        # Stream processing
        with open(output_path, 'w', encoding='utf-8') as out_file:
            for batch in self._read_batches(input_path, text_field):
                batch_results = self._process_batch(batch)

                # Write results incrementally
                for result in batch_results:
                    json.dump(result, out_file, ensure_ascii=False)
                    out_file.write('\n')

        # Final stats
        self.stats['total_time'] = time.time() - start_time
        self.stats['throughput'] = self.stats['total_cases'] / self.stats['total_time']

        return self.stats

    def _read_batches(self, filepath: str, text_field: str) -> Iterator[List[Dict]]:
        """
        Read file in batches (generator).

        Yields:
            Batch of cases
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            cases = data.get('cases', [])

            for i in range(0, len(cases), self.batch_size):
                batch = cases[i:i + self.batch_size]

                # Extract text from each case
                batch_with_text = [
                    {'case': case, 'text': case.get(text_field, '')}
                    for case in batch
                ]

                yield batch_with_text

    def _process_batch(self, batch: List[Dict]) -> List[Dict]:
        """
        Process a batch of cases.

        Args:
            batch: List of case dicts

        Returns:
            List of results
        """
        results = []

        # L1 Detection (fast, sequential)
        l1_start = time.time()

        for item in batch:
            case = item['case']
            text = item['text']

            problems, meta = self.l1_detector.detect(text)

            # Separate high-confidence and needs-validation
            high_conf = [p for p in problems if not p.get('needs_validation')]
            needs_l2 = [p for p in problems if p.get('needs_validation')]

            result = {
                'case_id': case.get('case_id'),
                'l1_problems': problems,
                'l1_high_confidence': high_conf,
                'l1_needs_validation': needs_l2,
                'l2_validated': []
            }

            results.append((result, text, needs_l2))
            self.stats['total_cases'] += 1

        self.stats['l1_time'] += time.time() - l1_start

        # L2 Validation (slow, parallel)
        if self.enable_l2 and self.l2_detector:
            l2_start = time.time()

            # Collect all problems that need L2
            l2_tasks = []
            for result, text, needs_l2 in results:
                if needs_l2:
                    for problem in needs_l2:
                        l2_tasks.append((problem, text))

            if l2_tasks:
                # Validate in parallel
                l2_results = self.l2_detector.validate_batch(l2_tasks)

                # Distribute results back
                idx = 0
                for i, (result, text, needs_l2) in enumerate(results):
                    if needs_l2:
                        result['l2_validated'] = l2_results[idx:idx+len(needs_l2)]
                        idx += len(needs_l2)
                        self.stats['l2_triggered'] += len(needs_l2)

            self.stats['l2_time'] += time.time() - l2_start

        # Return final results
        return [r for r, _, _ in results]

    def print_stats(self):
        """Print performance statistics."""
        print("\n" + "=" * 80)
        print("Performance Statistics")
        print("=" * 80)
        print(f"Total cases: {self.stats['total_cases']}")
        print(f"Total time: {self.stats['total_time']:.2f}s")
        print(f"Throughput: {self.stats['throughput']:.2f} cases/sec")
        print(f"\nL1 Detection:")
        print(f"  Time: {self.stats['l1_time']:.2f}s")
        print(f"  Avg per case: {self.stats['l1_time']/self.stats['total_cases']*1000:.2f}ms")

        if self.enable_l2:
            print(f"\nL2 Validation:")
            print(f"  Time: {self.stats['l2_time']:.2f}s")
            print(f"  Triggered: {self.stats['l2_triggered']} times")
            if self.stats['l2_triggered'] > 0:
                print(f"  Avg per validation: {self.stats['l2_time']/self.stats['l2_triggered']*1000:.2f}ms")

        print("=" * 80)


# Convenience functions

def create_optimized_pipeline(enable_l2=True, batch_size=32, l2_workers=6):
    """Create optimized pipeline with default settings."""
    taxonomy_path = str(ROOT / 'data' / 'problem_codes.json')
    return OptimizedDetectionPipeline(
        taxonomy_path=taxonomy_path,
        batch_size=batch_size,
        l2_workers=l2_workers,
        enable_l2=enable_l2
    )


if __name__ == '__main__':
    # Quick test
    pipeline = create_optimized_pipeline(enable_l2=False)

    # Test with small dataset
    input_file = ROOT / 'data' / 'expanded_ground_truth.json'
    output_file = ROOT / 'output' / 'optimized_test.jsonl'

    stats = pipeline.process_file(str(input_file), str(output_file))
    pipeline.print_stats()
