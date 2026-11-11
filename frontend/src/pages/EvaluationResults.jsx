import React, { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts';
import './EvaluationResults.css';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

/**
 * Evaluation Results Dashboard
 * Real evaluation data from thesis experiments
 */
export const EvaluationResults = () => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);
  const [activeMetric, setActiveMetric] = useState('map');
  const [activeView, setActiveView] = useState('strategies');

  useEffect(() => {
    fetchEvaluationData();
  }, []);

  const fetchEvaluationData = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(`${API_BASE_URL}/evaluation/artifacts`);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();
      setData(result.data);
    } catch (err) {
      console.error('Error fetching evaluation data:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="eval-results-container">
        <div className="loading-state">
          <div className="spinner"></div>
          <p>กำลังโหลดข้อมูล evaluation...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="eval-results-container">
        <div className="error-state">
          <div className="error-icon">⚠️</div>
          <h3>ไม่สามารถโหลดข้อมูลได้</h3>
          <p>{error}</p>
          <button onClick={fetchEvaluationData} className="retry-button">
            ลองอีกครั้ง
          </button>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="eval-results-container">
        <div className="empty-state">
          <p>ไม่มีข้อมูล evaluation</p>
        </div>
      </div>
    );
  }

  const { strategies, polarity_metrics, comparison_pairs, metadata } = data;

  // Prepare chart data
  const chartData = strategies.map(s => ({
    name: s.strategy,
    map: s.map || 0,
    mrr: s.mrr || 0,
    ndcg_at_5: s.ndcg_at_5 || 0,
    group: s.group,
  }));

  const metricConfig = {
    map: { label: 'MAP', color: '#3B6DFF', format: (v) => v.toFixed(4) },
    mrr: { label: 'MRR', color: '#38BDF8', format: (v) => v.toFixed(4) },
    ndcg_at_5: { label: 'nDCG@5', color: '#6EE7B7', format: (v) => v.toFixed(4) },
  };

  const config = metricConfig[activeMetric];

  return (
    <div className="eval-results-container">
      <header className="eval-header">
        <h1>Evaluation Results</h1>
        <p className="eval-subtitle">
          ผลการประเมินจาก {metadata?.test_cases || 0} test cases
        </p>
      </header>

      <nav className="eval-tabs">
        <button
          className={activeView === 'strategies' ? 'active' : ''}
          onClick={() => setActiveView('strategies')}
        >
          Strategy Comparison
        </button>
        <button
          className={activeView === 'polarity' ? 'active' : ''}
          onClick={() => setActiveView('polarity')}
        >
          Polarity Gate
        </button>
        <button
          className={activeView === 'pairs' ? 'active' : ''}
          onClick={() => setActiveView('pairs')}
        >
          Paired Tests
        </button>
      </nav>

      {activeView === 'strategies' && (
        <section className="eval-section">
          <div className="metric-selector">
            <label>เลือก Metric:</label>
            {Object.entries(metricConfig).map(([key, conf]) => (
              <button
                key={key}
                className={`metric-button ${activeMetric === key ? 'active' : ''}`}
                onClick={() => setActiveMetric(key)}
              >
                {conf.label}
              </button>
            ))}
          </div>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height={400}>
              <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2636" />
                <XAxis
                  dataKey="name"
                  angle={-45}
                  textAnchor="end"
                  height={80}
                  stroke="#94A3B8"
                />
                <YAxis stroke="#94A3B8" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0F131C',
                    border: '1px solid #1E2636',
                    borderRadius: '8px',
                  }}
                  formatter={(value) => config.format(value)}
                />
                <Legend />
                <Bar dataKey={activeMetric} name={config.label}>
                  {chartData.map((entry, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={entry.group === 'H2L-enhanced' ? config.color : '#475569'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="strategies-table">
            <table>
              <thead>
                <tr>
                  <th>Strategy</th>
                  <th>Group</th>
                  <th>MAP</th>
                  <th>MRR</th>
                  <th>nDCG@5</th>
                </tr>
              </thead>
              <tbody>
                {strategies.map((s, idx) => (
                  <tr key={idx} className={s.group === 'H2L-enhanced' ? 'h2l-row' : ''}>
                    <td>{s.strategy}</td>
                    <td>{s.group}</td>
                    <td>{(s.map || 0).toFixed(4)}</td>
                    <td>{(s.mrr || 0).toFixed(4)}</td>
                    <td>{(s.ndcg_at_5 || 0).toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {activeView === 'polarity' && polarity_metrics && (
        <section className="eval-section">
          <h2>Polarity Gate Performance</h2>
          <div className="polarity-grid">
            <div className="metric-card">
              <div className="metric-label">Accuracy</div>
              <div className="metric-value">
                {(polarity_metrics.accuracy * 100).toFixed(2)}%
              </div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Negation Detection Rate</div>
              <div className="metric-value">
                {(polarity_metrics.negation_detection_rate * 100).toFixed(2)}%
              </div>
            </div>
            <div className="metric-card">
              <div className="metric-label">False Positive Rate</div>
              <div className="metric-value warning">
                {(polarity_metrics.false_positive_rate * 100).toFixed(2)}%
              </div>
            </div>
            <div className="metric-card">
              <div className="metric-label">F1 Score</div>
              <div className="metric-value">
                {(polarity_metrics.f1_score || 0).toFixed(4)}
              </div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Precision</div>
              <div className="metric-value">
                {(polarity_metrics.precision * 100).toFixed(2)}%
              </div>
            </div>
          </div>
        </section>
      )}

      {activeView === 'pairs' && comparison_pairs && (
        <section className="eval-section">
          <h2>Paired Baseline vs H2L Comparisons</h2>
          <div className="pairs-list">
            {comparison_pairs.map((pair, idx) => (
              <div key={idx} className="pair-card">
                <h3>{pair.baseline} → {pair.h2l}</h3>
                <div className="pair-stats">
                  <div className="stat">
                    <span className="stat-label">Δ MAP:</span>
                    <span className={`stat-value ${pair.metrics?.MAP?.delta_mean > 0 ? 'positive' : ''}`}>
                      {pair.metrics?.MAP?.delta_mean > 0 ? '+' : ''}
                      {(pair.metrics?.MAP?.delta_mean || 0).toFixed(4)}
                    </span>
                  </div>
                  <div className="stat">
                    <span className="stat-label">Δ nDCG@10:</span>
                    <span className={`stat-value ${pair.metrics?.['nDCG@10']?.delta_mean > 0 ? 'positive' : ''}`}>
                      {pair.metrics?.['nDCG@10']?.delta_mean > 0 ? '+' : ''}
                      {(pair.metrics?.['nDCG@10']?.delta_mean || 0).toFixed(4)}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      <footer className="eval-footer">
        <p>
          Data source: {metadata?.benchmark_source || 'evaluation_results/'}
        </p>
        <p className="muted">
          {metadata?.strategies_evaluated} strategies evaluated on {metadata?.test_cases} test cases
        </p>
      </footer>
    </div>
  );
};
