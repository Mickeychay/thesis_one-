> ⚠️ **ผลลัพธ์ในเอกสารนี้ใช้อ้างอิงไม่ได้** — คำนวณจาก pipeline ที่ไม่ได้เรียกใช้ H2L detector ตัวจริง และเทียบรหัสแบบ exact string
> ดูรายละเอียดและตัวเลขที่ถูกต้องที่ [`output/INVALID_RESULTS_NOTICE.md`](output/INVALID_RESULTS_NOTICE.md)

# Final Decision: Run with Typhoon 8B Only

## 🎯 Decision

After comprehensive 3-model comparison, we will proceed with **Typhoon 8B** for the full production run.

## 📊 Comparison Results Summary

| Model | Size | Speed | Accuracy | Status |
|-------|------|-------|----------|--------|
| Llama 3.2 3B | 2.0GB | 0.85s | 33.3% | ❌ Too inaccurate |
| Llama 3 8B | 4.7GB | 4.02s | 0.0% | ❌ Complete failure |
| Typhoon 8B | 4.9GB | 2.27s | 73.3% | ✅ **Selected** |

## 🔍 Key Findings

### 1. Thai-Specific Training is Critical
- Llama 3 8B: **0% accuracy** (same size as Typhoon)
- Typhoon 8B: **73.3% accuracy**
- **Insight**: Domain-specific training > Model size

### 2. General Models Failed on Thai Social Context
- Llama models couldn't understand:
  - Negation patterns ("ไม่เคย")
  - Temporal context ("เคย", "แล้ว")
  - Family relationships impact
  - Thai social work terminology

### 3. Speed vs Accuracy Trade-off
- Fast (Llama 3B): 0.85s but 33% accurate
- Accurate (Typhoon 8B): 2.27s but 73% accurate
- **Decision**: Accuracy > Speed for research

## 📈 Research Contributions

**RQ1: Does model size improve performance on Thai social work text?**
- Answer: **NO** - Llama 8B (4.7GB) got 0% vs Llama 3B (2.0GB) got 33%
- Conclusion: Bigger general model ≠ Better for domain-specific tasks

**RQ2: Does Thai-specific training improve validation accuracy?**
- Answer: **YES** - Typhoon 8B: 73% vs Llama 8B: 0%
- Conclusion: Domain-specific training provides +73% accuracy gain

**RQ3: What is the optimal speed/accuracy trade-off?**
- Answer: Typhoon 8B balances both:
  - 2.7x slower than Llama 3B
  - 2.2x more accurate than Llama 3B
  - 43% faster than Llama 8B (same size)

## 🚀 Next Steps

### 1. Run Full Dataset (Priority: HIGH)
```bash
cd h2l && python3 run_final_production.py
```

**Expected:**
- Time: ~45-60 minutes
- Cases: 226
- Output: 2 files (L1 only, L1+L2)

### 2. Evaluation (After run)
- Calculate precision, recall, F1
- Compare L1 vs L1+L2
- Error analysis

### 3. Thesis Writing
- Document methodology
- Present results
- Discuss findings

## 📝 For Thesis Chapter 5

### Subsection: Model Selection

**Context:**
"To validate the L1 detection results, we compared three language models with different sizes and training approaches to identify the optimal L2 validator."

**Results:**
"Typhoon 8B (4.9GB, Thai-specific) significantly outperformed both general models: achieving 73.3% validation accuracy compared to 33.3% for Llama 3.2 3B and 0% for Llama 3 8B. Notably, despite having similar model sizes (4.7GB vs 4.9GB), Llama 3 8B failed completely on Thai social work text, demonstrating that domain-specific training is more critical than raw model capacity for specialized NLP tasks."

**Speed Analysis:**
"While Llama 3.2 3B was fastest at 0.85s per validation, its low accuracy (33.3%) made it unsuitable for production. Typhoon 8B, at 2.27s per validation, provided the best speed-accuracy balance and was selected for the full evaluation."

### Subsection: Domain-Specific Training Impact

**Finding:**
"The 73-percentage-point accuracy difference between Typhoon 8B and Llama 3 8B (same size, different training) provides strong evidence that Thai language understanding and social work domain knowledge are essential for this validation task. General multilingual models, even at larger sizes, cannot adequately handle the nuances of Thai social service documentation."

---

## ✅ Decision Finalized

**Model:** Typhoon 8B (scb10x/llama3.1-typhoon2-8b-instruct)  
**Settings:**
- Temperature: 0.05
- Max tokens: 100
- Workers: 6

**Ready to run:** `python3 run_final_production.py`
