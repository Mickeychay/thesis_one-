// Review actions must use the exact inputs that produced the saved analysis.
export function matchesAnalysisInputs(current, analyzed) {
  return current.caseText.trim() === analyzed.caseText.trim()
    && current.spanSignature === analyzed.spanSignature
    && current.strategy === analyzed.strategy
    && current.enableL2 === analyzed.enableL2
    && current.l2Model === analyzed.l2Model
    && current.topK === analyzed.topK;
}
