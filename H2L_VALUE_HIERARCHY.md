# H2L V6 Value Hierarchy & Computation Levels
## สรุประดับการคำนวณและขอบเขตของค่าแต่ละตัว

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        QUERY / CASE LEVEL                       │
│  คำนวณครั้งเดียวต่อ case — ไม่เปลี่ยนตามเอกสาร                  │
├─────────────────────────────────────────────────────────────────┤
│  • P(p₁), P(p₂), ..., P(pₙ)    — Problem Priors               │
│  • H_severity                   — Shannon Entropy               │
│  • KL_penalty                   — Concentration Penalty         │
│  • α_adaptive                   — Context-dependent Alpha       │
│  • α_eff                        — Effective Alpha               │
│  • P(rel|profile)               — Bayesian Prior                │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                       PROBLEM LEVEL                             │
│  คำนวณครั้งเดียวต่อปัญหาในแต่ละ case — ไม่เปลี่ยนตามเอกสาร      │
├─────────────────────────────────────────────────────────────────┤
│  For each problem pᵢ:                                          │
│  • C(pᵢ|q)                      — Calibrated Confidence        │
│  • IDF(pᵢ)                      — Document Specificity         │
│  • G_polarity(pᵢ)               — Sentence Polarity            │
│    - G_neg                      — Negation Gate                │
│    - G_len                      — Length Gate                  │
│    - G_sub                      — Subject Gate                 │
│  • wᵢ                           — Co-occurrence Weight         │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      DOCUMENT LEVEL                             │
│  คำนวณต่อเอกสารแต่ละฉบับ — เปลี่ยนทุกครั้งที่ score เอกสารใหม่   │
├─────────────────────────────────────────────────────────────────┤
│  For each document d and problem pᵢ:                           │
│  • P(d|pᵢ)                      — Document-Problem Probability │
│    - sim(d, pᵢ)                 — Cosine Similarity            │
│    - Gated Fusion               — Semantic + Keyword           │
│    - Ω(d|pᵢ)                    — Margin-aware Activation      │
│                                                                 │
│  Aggregation:                                                   │
│  • Φᵢ(d)                        — Feature Vector               │
│  • Σ wᵢ · Φᵢ(d)                 — Weighted Sum                 │
│  • S_final(d)                   — Final Score                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📊 Detailed Value Table

| Value | Formula | Scope | Dependencies | Code Location |
|-------|---------|-------|--------------|---------------|
| **P(p)** | `(sev + μ·P_bg) / (Σsev + μ)` | **Query** | severities only | [core.py:404-476](core.py:404-476) |
| **H_severity** | `-Σ P(p)·log₂ P(p)` | **Query** | P(p) | [core.py:1338-1356](core.py:1338-1356) |
| **KL_penalty** | `Σ P(p)·log(P(p)/uniform)` | **Query** | P(p) | [core.py:916-961](core.py:916-961) |
| **α_adaptive** | `α₀·2·σ(γ·\|P\|+δ·avg_conf)` | **Query** | problem count, confidences | [core.py:1139-1204](core.py:1139-1204) |
| **α_eff** | `α_adaptive·(1+δH)·(1-κKL)` | **Query** | α_adaptive, H, KL | [core.py:1431-1442](core.py:1431-1442) |
| **P(rel\|profile)** | `Σ P(p)·confidence` | **Query** | P(p), confidences | [core.py:1211-1264](core.py:1211-1264) |
| **C(p\|q)** | `P(p\|q)^(1/T_i)` | **Problem** | confidence, severity | [core.py:722-772](core.py:722-772) |
| **IDF(p)** | `log(1+N/(1+DF))` | **Problem** | keywords, corpus size | [core.py:780-853](core.py:780-853) |
| **G_neg** | `1-λ·neg_ratio` | **Problem** | query text, keywords | [core.py:995-1121](core.py:995-1121) |
| **G_len** | `log₁₀(len/10+1)+0.5` | **Query** | query length | [core.py:1083-1089](core.py:1083-1089) |
| **G_sub** | `λ if other_subject` | **Problem** | query text, severity | [core.py:1091-1108](core.py:1091-1108) |
| **wᵢ** | `1+γ·avg_sim(pᵢ,others)` | **Problem** | problem embeddings | [core.py:661-714](core.py:661-714) |
| **P(d\|p)** | `gated_fusion(sem, kw)` | **Document** | doc/problem embeddings | [core.py:606-655](core.py:606-655) |
| **Ω(d\|p)** | `σ((sim-m)/τ)` | **Document** | doc/problem embeddings | [core.py:861-908](core.py:861-908) |
| **Φᵢ** | `Σ wₖ·φₖ` | **Document** | all above features | [core.py:1271-1330](core.py:1271-1330) |
| **S_final** | `S_rerank·exp(α·Σw·Φ)·P(rel)` | **Document** | all components | [core.py:1358-1622](core.py:1358-1622) |

---

## 🔄 Computation Flow

### Stage 1: Query-Level Preprocessing (once per case)

```python
# Input: detected problems with severities and confidences
problems = [
    {"code": "P01", "severity": 4, "confidence": 0.85, ...},
    {"code": "P05", "severity": 5, "confidence": 0.75, ...}
]

# Step 1.1: Dirichlet-smoothed priors
priors = calculate_problem_prior(problems, config)
# → {"P01": 0.4545, "P05": 0.5455}

# Step 1.2: Shannon entropy
h_severity = _compute_severity_entropy(priors)
# → 0.994

# Step 1.3: KL penalty
kl_penalty = calculate_kl_concentration_penalty(priors, config)
# → 0.004

# Step 1.4: Adaptive alpha
alpha_adaptive = calculate_adaptive_alpha(problems, config, alpha_base)
# → 1.026

# Step 1.5: Effective alpha with regularization
alpha_eff = alpha_adaptive * (1 + delta*h_severity) * (1 - kappa*kl_penalty)
# → 1.535

# Step 1.6: Bayesian prior
bayesian_prior = calculate_bayesian_prior(problems, priors, config)
# → 0.898

# Cache these values for all documents in this case
precomputed = {
    'priors': priors,
    'h_severity': h_severity,
    'kl_penalty': kl_penalty,
    'alpha_eff': alpha_eff,
    'bayesian_prior': bayesian_prior,
    'max_severity': 5
}
```

### Stage 2: Problem-Level Preprocessing (once per problem per case)

```python
# For each problem in the case
calibrations = {}
idfs = {}
neg_gates = {}
co_weights = calculate_co_occurrence_weights(problems, problem_embeddings, config)

for problem in problems:
    code = problem['code']
    
    # Step 2.1: Calibrated confidence
    raw = calculate_detection_probability(problem)
    calibrations[code] = (
        raw,
        calibrate_confidence(raw, problem['severity'], max_severity, config)
    )
    # P01: (0.85, 0.817), P05: (0.75, 0.563)
    
    # Step 2.2: IDF weight
    idfs[code] = calculate_idf_weight(problem, config=config)
    # P01: 2.474, P05: 3.0
    
    # Step 2.3: Sentence polarity
    neg_gates[code] = calculate_sentence_polarity(problem, query_text, config)
    # P01: {"gate_total": 1.0, "gate_neg": 1.0, "gate_len": 1.0, "gate_sub": 1.0}

# Add to precomputed cache
precomputed.update({
    'calibrations': calibrations,
    'idfs': idfs,
    'neg_gates': neg_gates,
    'co_weights': co_weights
})
```

### Stage 3: Document-Level Scoring (for each document)

```python
# For each candidate document
for doc in candidate_documents:
    
    # Step 3.1: Compute P(d|p) for each problem
    weighted_sum = 0.0
    
    for problem in problems:
        code = problem['code']
        
        # Get precomputed values
        _, c_detection = precomputed['calibrations'][code]
        idf_w = precomputed['idfs'][code]
        g_neg = precomputed['neg_gates'][code]['gate_total']
        p_prior = precomputed['priors'][code]
        w_i = precomputed['co_weights'][code]
        
        # Compute document-specific P(d|p)
        prob_emb = problem_embeddings[code]
        sim = cosine_similarity(doc.embedding, prob_emb)
        p_doc_problem = gated_fusion(doc, problem, sim, config)
        omega = margin_aware_activation(doc.embedding, prob_emb, config)
        p_doc_final = max(p_doc_problem, omega)
        # Doc A + P01: 0.963
        
        # Step 3.2: Multi-granularity feature aggregation
        feature_dict = {
            'detect': c_detection,
            'semantic': p_doc_final,
            'prior': p_prior,
            'specificity': normalize_idf(idf_w),
            'negation': g_neg,
        }
        phi = aggregate_features_v6(feature_dict, config)
        # Φ(A, P01) = 0.822
        
        weighted_sum += w_i * phi
    
    # Step 3.3: Final score
    n_problems = len(problems)
    mean_weighted = weighted_sum / n_problems
    exponent = precomputed['alpha_eff'] * mean_weighted
    boost = math.exp(exponent)
    
    final_score = (
        doc.rerank_score 
        * boost 
        * precomputed['bayesian_prior']
    )
    # Doc A: 0.75 × 3.279 × 0.898 = 2.209
```

---

## 💾 Caching Strategy

### What to Cache?

```python
class CaseCache:
    """Cache for query-level and problem-level values"""
    
    def __init__(self, problems, query_text, config):
        # Query-level (computed once)
        self.priors = calculate_problem_prior(problems, config)
        self.h_severity = _compute_severity_entropy(self.priors)
        self.kl_penalty = calculate_kl_concentration_penalty(self.priors, config)
        self.alpha_eff = self._compute_alpha_eff(problems, config)
        self.bayesian_prior = calculate_bayesian_prior(problems, self.priors, config)
        
        # Problem-level (computed once per problem)
        self.calibrations = {}
        self.idfs = {}
        self.neg_gates = {}
        self.co_weights = calculate_co_occurrence_weights(
            problems, problem_embeddings, config
        )
        
        for problem in problems:
            code = problem['code']
            self.calibrations[code] = self._compute_calibration(problem)
            self.idfs[code] = calculate_idf_weight(problem, config=config)
            self.neg_gates[code] = calculate_sentence_polarity(
                problem, query_text, config
            )
    
    def to_dict(self):
        """Convert to dict for calculate_final_score_probabilistic"""
        return {
            'priors': self.priors,
            'h_severity': self.h_severity,
            'kl_penalty': self.kl_penalty,
            'alpha_eff': self.alpha_eff,
            'bayesian_prior': self.bayesian_prior,
            'calibrations': self.calibrations,
            'idfs': self.idfs,
            'neg_gates': self.neg_gates,
            'co_weights': self.co_weights,
            'max_severity': max(p['severity'] for p in self.problems)
        }
```

### Usage Pattern

```python
# Evaluate 50 documents for 1 case
problems = detect_problems(query)
cache = CaseCache(problems, query, config)
precomputed = cache.to_dict()

scores = []
for doc in candidate_documents:  # 50 iterations
    score, breakdown = calculate_final_score_probabilistic(
        rerank_score=doc.score,
        problems=problems,
        doc_embedding=doc.embedding,
        problem_embeddings=problem_embeddings,
        config=config,
        precomputed=precomputed  # ← reuse cached values!
    )
    scores.append((doc.id, score))
```

### Performance Impact

**Without caching** (compute everything per document):
```
Per document:
  - P(p) calculation: ~0.1ms
  - Entropy/KL: ~0.2ms
  - Alpha computation: ~0.3ms
  - Per-problem calibration (×2): ~0.4ms
  - IDF lookups (×2): ~0.2ms
  - Negation analysis (×2): ~1.0ms
  Total: ~2.2ms per document

50 documents: 50 × 2.2ms = 110ms
```

**With caching** (compute once, reuse):
```
Initial computation:
  - Query-level values: ~0.6ms (once)
  - Problem-level values: ~1.6ms (once)
  Total: ~2.2ms (once)

Per document:
  - P(d|p) computation (×2): ~0.5ms
  - Feature aggregation: ~0.1ms
  - Final score: ~0.1ms
  Total: ~0.7ms per document

50 documents: 2.2ms + (50 × 0.7ms) = 37ms

Speedup: 110ms / 37ms = 3× faster ✓
```

---

## 🎯 Key Design Principles

### 1. **Separation of Concerns**

```
Query-Level Values → Global context about the case
Problem-Level Values → Individual problem characteristics
Document-Level Values → Document-problem relevance
```

### 2. **Computational Efficiency**

```
Avoid redundant computation by recognizing:
- What depends only on the query
- What depends on query + problem
- What depends on query + problem + document
```

### 3. **Theoretical Grounding**

```
Query-Level:
  - P(p) → Dirichlet smoothing (Zhai & Lafferty 2001)
  - KL → Information theory (Kullback & Leibler 1951)
  - H → Shannon entropy (Shannon 1948)

Problem-Level:
  - C(p|q) → Platt scaling (Platt 1999)
  - IDF → Robertson & Sparck Jones (1976)
  - G_polarity → Negation scope (Morante & Blanco 2012)

Document-Level:
  - P(d|p) → Query likelihood (Ponte & Croft 1998)
  - Ω → Margin learning (Schroff et al. 2015)
```

### 4. **Generalizability**

All query-level and problem-level values are **domain-agnostic**:
- No Thai-specific logic in priors, entropy, KL, α
- Language-specific markers only in G_neg/G_sub (easily configurable)
- Embeddings are the only domain-specific component at document-level

---

## 🧪 Ablation Study Implications

### RQ1: L2 Impact

**What stays constant**: Everything except detection confidence
- L1 only: confidence from keyword matching
- L1+L2: confidence from keyword + semantic
- ✓ P(p), IDF, G_polarity, α stay identical

### RQ2: Reranker Impact

**What changes**: Only S_rerank (base score)
- No reranker: S_rerank = retrieval score
- With reranker: S_rerank = CrossEncoder score
- ✓ All H2L components (P(p), C(p|q), IDF, ...) stay identical

### RQ3: Matching Granularity

**What changes**: Only P(d|p) computation mode
- `soft`: semantic + keyword gated fusion
- `keyword_soft`: keyword proportion only
- `hard`: binary keyword indicator
- ✓ P(p), IDF, G_polarity, α stay identical

### RQ4: Prior Mode

**What changes**: Only P(p) calculation
- `severity`: Dirichlet-smoothed MLE
- `uniform`: 1/k for all problems
- ✓ Everything else stays identical (but H and KL change as consequence of P(p))

---

## 📈 Sensitivity Analysis Guide

### To measure impact of α:
```python
# α only affects the exponent, not the features
for alpha in [0.5, 1.0, 2.0]:
    # All precomputed values stay the same!
    # Only boost = exp(alpha * mean_weighted) changes
    scores = score_documents(alpha_override=alpha, precomputed=cache)
```

### To measure impact of IDF:
```python
# IDF only affects φ_specificity component
for idf_enable in [False, True]:
    config.IDF_ENABLE = idf_enable
    # Need to recompute IDF cache, but P(p), α stay same
    cache.idfs = {code: 1.0 for code in codes}  # neutral
    scores = score_documents(config=config, precomputed=cache)
```

### To measure impact of Negation:
```python
# G_neg only affects φ_negation component
for neg_enable in [False, True]:
    config.NEG_ENABLE = neg_enable
    # Need to recompute neg_gates, but P(p), IDF, α stay same
    cache.neg_gates = {code: 1.0 for code in codes}  # bypass
    scores = score_documents(config=config, precomputed=cache)
```

---

## 🔬 Example: Full Breakdown for One Document

```
Case: 2 problems detected (P01, P05)
Document: Doc A

┌─ QUERY-LEVEL VALUES (computed once) ─────────────────┐
│ P(P01) = 0.4545                                      │
│ P(P05) = 0.5455                                      │
│ H_severity = 0.994                                   │
│ KL_penalty = 0.004                                   │
│ α_adaptive = 1.026                                   │
│ α_eff = 1.535                                        │
│ P(rel|profile) = 0.898                               │
└──────────────────────────────────────────────────────┘
                         ↓
┌─ PROBLEM-LEVEL VALUES (computed once per problem) ───┐
│ Problem P01:                                         │
│   C(p|q) = 0.817                                     │
│   IDF = 2.474                                        │
│   G_polarity = 1.0 (G_neg=1.0, G_len=1.0, G_sub=1.0)│
│   w_i = 1.105                                        │
│                                                       │
│ Problem P05:                                         │
│   C(p|q) = 0.563                                     │
│   IDF = 3.0                                          │
│   G_polarity = 1.0                                   │
│   w_i = 1.105                                        │
└──────────────────────────────────────────────────────┘
                         ↓
┌─ DOCUMENT-LEVEL VALUES (computed for Doc A) ─────────┐
│ P(doc_A | P01):                                      │
│   sim = 0.72 → P_fused = 0.963, Ω = 0.943           │
│   P(d|p) = 0.963                                     │
│                                                       │
│ P(doc_A | P05):                                      │
│   sim = 0.45 → P_fused = 0.578, Ω = 0.520           │
│   P(d|p) = 0.578                                     │
└──────────────────────────────────────────────────────┘
                         ↓
┌─ FEATURE AGGREGATION ─────────────────────────────────┐
│ Φ(A, P01) = 0.35×0.817 + 0.30×0.963 + 0.15×0.4545  │
│           + 0.10×0.790 + 0.10×1.0                    │
│           = 0.822                                     │
│                                                       │
│ Φ(A, P05) = 0.35×0.563 + 0.30×0.578 + 0.15×0.5455  │
│           + 0.10×1.0 + 0.10×1.0                      │
│           = 0.578                                     │
└──────────────────────────────────────────────────────┘
                         ↓
┌─ FINAL SCORE ─────────────────────────────────────────┐
│ Σ(w·Φ) = 1.105×0.822 + 1.105×0.578 = 1.547          │
│ mean = 1.547 / 2 = 0.7735                            │
│ exponent = 1.535 × 0.7735 = 1.187                   │
│ boost = exp(1.187) = 3.279                           │
│                                                       │
│ S_final = 0.75 × 3.279 × 0.898                      │
│         = 2.209                                       │
└──────────────────────────────────────────────────────┘
```

---

## 🎓 For Thesis Documentation

### Table: Value Hierarchy

| Level | Values | Count | Complexity | Cacheable |
|-------|--------|-------|------------|-----------|
| **Query** | P(p), H, KL, α_eff, P(rel) | 5-7 | O(k) | ✓ |
| **Problem** | C(p\|q), IDF, G_polarity, w | 4k | O(k²) | ✓ |
| **Document** | P(d\|p), Φ, S_final | 3kn | O(kn) | ✗ |

where k = problems per case, n = documents to rank

### Complexity Analysis

```
Traditional (no caching):
  Per document: O(k) for all k problems
  Total: O(kn) with expensive constant

H2L V6 (with caching):
  Preprocessing: O(k²) once (co-occurrence)
  Per document: O(k) with cheap constant (only P(d|p))
  Total: O(k²) + O(kn) ≈ O(kn) with 3× speedup in practice
```

---

End of value hierarchy documentation.
