import { motion as Motion } from 'framer-motion';
import { useCountUp } from './atlasMotion.js';
import './AtlasKpiCards.css';

function KpiNumber({ value, format, reduced }) {
  const digits = format === 'score4' ? 4 : 0;
  const shown = useCountUp(value, { digits, duration: 680, reduced });
  if (shown === null || !Number.isFinite(shown)) return '—';
  if (format === 'score4') {
    return shown.toLocaleString('en-US', { minimumFractionDigits: 4, maximumFractionDigits: 4 });
  }
  return Math.round(shown).toLocaleString('en-US');
}

/** KPI cards above the atlas: recorded counts only, '—' when unknown. */
export default function AtlasKpiCards({ cards, reduced = false }) {
  return (
    <div className="ea-kpis" aria-label="ข้อมูลภาพรวมของชุดหลักฐาน">
      {cards.map((card, index) => (
        <Motion.article
          className="ea-kpi"
          key={card.id}
          initial={reduced ? false : { opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduced ? 0 : 0.4, delay: reduced ? 0 : 0.06 + index * 0.05, ease: 'easeOut' }}
        >
          <span className={`material-symbols-outlined ea-kpi-icon ea-kpi-${card.id}`} aria-hidden="true">{card.icon}</span>
          <div className="ea-kpi-body">
            <span className="ea-kpi-label">{card.label}</span>
            <span className="ea-kpi-value">
              <KpiNumber value={card.value} format={card.format} reduced={reduced} />
            </span>
            <span className="ea-kpi-caption">{card.caption}</span>
          </div>
          <span className="ea-kpi-shine" aria-hidden="true" />
        </Motion.article>
      ))}
    </div>
  );
}