import React from 'react';
import { RefreshCw } from 'lucide-react';

function RecyclableDonut({ recyclable, nonRecyclable }) {
  const total = recyclable + nonRecyclable;
  const pct = total > 0 ? Math.round((recyclable / total) * 100) : 0;
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (pct / 100) * circumference;

  return (
    <div className="donut-wrap">
      <svg width="144" height="144" viewBox="0 0 144 144" aria-label="Recyclable ratio chart">
        <circle
          cx="72"
          cy="72"
          r={radius}
          fill="none"
          stroke="#fee2e2"
          strokeWidth="16"
        />
        <circle
          cx="72"
          cy="72"
          r={radius}
          fill="none"
          stroke="#10b981"
          strokeWidth="16"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          transform="rotate(-90 72 72)"
        />
        <text x="72" y="68" textAnchor="middle" className="donut-value">
          {pct}%
        </text>
        <text x="72" y="88" textAnchor="middle" className="donut-label">
          Recyclable
        </text>
      </svg>
      <div className="donut-legend">
        <div>
          <span className="legend-dot green" /> Recyclable: <strong>{recyclable}</strong>
        </div>
        <div>
          <span className="legend-dot red" /> Non-Recyclable: <strong>{nonRecyclable}</strong>
        </div>
      </div>
    </div>
  );
}

export default function AnalyticsDashboard({ analytics, loading, error, onRefresh }) {
  if (loading && !analytics) {
    return <div className="card">Loading waste analytics...</div>;
  }

  if (error) {
    return (
      <div className="card">
        <p className="error-text">{error}</p>
        <button type="button" className="secondary-btn" onClick={onRefresh}>
          <RefreshCw size={15} />
          Retry
        </button>
      </div>
    );
  }

  if (!analytics) return null;

  const maxCategoryCount = Math.max(
    1,
    ...analytics.category_breakdown.map((item) => item.count)
  );

  return (
    <div className="analytics-layout">
      <div className="analytics-header">
        <div>
          <h2>Waste Classification Analytics</h2>
          <p className="muted">Aggregated live statistics from MongoDB</p>
        </div>
        <button type="button" className="secondary-btn" onClick={onRefresh} disabled={loading}>
          <RefreshCw size={15} />
          Refresh
        </button>
      </div>

      <div className="kpi-grid">
        <div className="card kpi-card">
          <span className="eyebrow">Total Items Classified</span>
          <strong>{analytics.total_classifications}</strong>
        </div>
        <div className="card kpi-card">
          <span className="eyebrow">Recyclable Items</span>
          <strong className="text-green">{analytics.recyclable_count}</strong>
        </div>
        <div className="card kpi-card">
          <span className="eyebrow">Non-Recyclable Items</span>
          <strong className="text-red">{analytics.non_recyclable_count}</strong>
        </div>
        <div className="card kpi-card">
          <span className="eyebrow">Avg Model Confidence</span>
          <strong>{(analytics.average_confidence * 100).toFixed(1)}%</strong>
        </div>
      </div>

      <div className="analytics-grid">
        <section className="card">
          <h3>Category-Wise Breakdown</h3>
          <div className="category-bars">
            {analytics.category_breakdown.map((cat) => (
              <div key={cat.category} className="cat-bar-row">
                <div className="cat-bar-meta">
                  <span className="cat-name">
                    {cat.display_name}
                    <small className={cat.recyclable ? 'tag-rec' : 'tag-nonrec'}>
                      {cat.recyclable ? 'Recyclable' : 'Trash'}
                    </small>
                  </span>
                  <span>
                    {cat.count} ({cat.percentage}%)
                  </span>
                </div>
                <div className="cat-track">
                  <div
                    className={`cat-fill ${cat.recyclable ? 'green' : 'red'}`}
                    style={{
                      width: cat.count === 0 ? '0%' : `${Math.max(4, (cat.count / maxCategoryCount) * 100)}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="card">
          <h3>Recyclability & Input Channels</h3>
          <RecyclableDonut
            recyclable={analytics.recyclable_count}
            nonRecyclable={analytics.non_recyclable_count}
          />
          <div className="source-summary">
            <div>
              <span>File Uploads</span>
              <strong>{analytics.source_breakdown?.upload ?? 0}</strong>
            </div>
            <div>
              <span>Camera Captures</span>
              <strong>{analytics.source_breakdown?.camera ?? 0}</strong>
            </div>
          </div>
        </section>
      </div>

      {analytics.daily_trend.length > 0 && (
        <section className="card">
          <h3>Daily Classification Trend</h3>
          <div className="trend-list">
            {analytics.daily_trend.map((day) => (
              <div key={day.date} className="trend-row">
                <span>{day.date}</span>
                <span>Total: <strong>{day.total}</strong></span>
                <span className="text-green">Recyclable: {day.recyclable}</span>
                <span className="text-red">Non-Recyclable: {day.non_recyclable}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
