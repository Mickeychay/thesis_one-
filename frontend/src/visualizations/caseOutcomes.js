import { ATLAS_PAIRS, isRecorded } from './evidenceAtlasData.js';

export const CASE_OUTCOME_METRIC = 'nDCG@10';
export const CASE_COMPLEXITY = {
  simple: 'เคสพื้นฐาน',
  moderate: 'ซับซ้อนปานกลาง',
  complex: 'ซับซ้อน',
  implicit_reasoning: 'ต้องอนุมานประเด็น',
  unknown: 'ไม่ระบุระดับ',
};

function topTenRank(row, system) {
  if (row.counts?.[system]?.MRR !== 1) return null;
  const reciprocalRank = row.values[system]?.MRR;
  if (!isRecorded(reciprocalRank)) return null;
  if (reciprocalRank === 0) return 'outside';
  const rank = Math.round(1 / reciprocalRank);
  if (Math.abs(reciprocalRank - 1 / rank) > 1e-12) return null;
  return rank <= 10 ? rank : 'outside';
}

export function pairedCaseOutcomes(cases) {
  return ATLAS_PAIRS.map(pair => {
    const outcomes = { better: [], same: [], worse: [] };
    const byComplexity = Object.fromEntries(Object.keys(CASE_COMPLEXITY).map(level => [level, { better: 0, same: 0, worse: 0, total: 0 }]));
    let total = 0;

    for (const row of cases) {
      const before = row.values[pair.baseline]?.[CASE_OUTCOME_METRIC];
      const after = row.values[pair.enhanced]?.[CASE_OUTCOME_METRIC];
      if (!isRecorded(before) || !isRecorded(after)) continue;
      total++;
      // Count floating-point noise as a tie without rounding away real changes.
      const delta = Math.abs(after - before) <= 1e-12 ? 0 : after - before;
      const status = delta > 0 ? 'better' : delta < 0 ? 'worse' : 'same';
      const complexity = Object.hasOwn(CASE_COMPLEXITY, row.complexity) ? row.complexity : 'unknown';
      byComplexity[complexity][status]++;
      byComplexity[complexity].total++;
      outcomes[status].push({
        id: row.id,
        category: row.category === 'adversarial_l2_test' ? 'เคสทดสอบที่ออกแบบให้ท้าทาย' : row.category,
        complexity,
        before, after, delta,
        zeroTie: before === 0 && after === 0,
        corpusRelevantCount: row.corpusRelevantCount,
        beforeRank: topTenRank(row, pair.baseline),
        afterRank: topTenRank(row, pair.enhanced),
        beforePrecision: row.values[pair.baseline]?.['P@10'],
        afterPrecision: row.values[pair.enhanced]?.['P@10'],
      });
    }

    outcomes.better.sort((a, b) => b.delta - a.delta || a.id.localeCompare(b.id));
    outcomes.same.sort((a, b) => b.before - a.before || a.id.localeCompare(b.id));
    outcomes.worse.sort((a, b) => a.delta - b.delta || a.id.localeCompare(b.id));

    const zeroTies = outcomes.same.filter(row => row.zeroTie);
    return {
      ...pair, outcomes, byComplexity, total,
      zeroTies: zeroTies.length,
      noPositiveQrels: zeroTies.filter(row => row.corpusRelevantCount === 0).length,
      missedPositiveQrels: zeroTies.filter(row => row.corpusRelevantCount > 0).length,
    };
  });
}
