import React from 'react';
import { RefreshCw, Trash2 } from 'lucide-react';

const CATEGORIES = ['all', 'cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash'];

export default function HistoryTable({
  items,
  total,
  loading,
  error,
  filters,
  onFilterChange,
  onRefresh,
  onDelete,
}) {
  return (
    <section className="card">
      <div className="analytics-header">
        <div>
          <h2>Classification History ({total})</h2>
          <p className="muted">Stored predictions from MongoDB</p>
        </div>

        <div className="history-controls">
          <select
            aria-label="Filter by waste category"
            value={filters.category}
            onChange={(e) => onFilterChange({ ...filters, category: e.target.value })}
          >
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat === 'all' ? 'All Categories' : cat.charAt(0).toUpperCase() + cat.slice(1)}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by recyclability"
            value={filters.recyclable}
            onChange={(e) => onFilterChange({ ...filters, recyclable: e.target.value })}
          >
            <option value="all">All Statuses</option>
            <option value="true">Recyclable Only</option>
            <option value="false">Non-Recyclable Only</option>
          </select>

          <button type="button" className="secondary-btn" onClick={onRefresh} disabled={loading}>
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>
      </div>

      {error && <p className="error-text">{error}</p>}

      {items.length === 0 ? (
        <p className="muted">No classification records match the current filters.</p>
      ) : (
        <div className="table-wrap">
          <table className="history-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Image</th>
                <th>Source</th>
                <th>Category</th>
                <th>Status</th>
                <th>Confidence</th>
                <th>Recommended Bin</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td>{new Date(item.created_at).toLocaleString()}</td>
                  <td>{item.filename}</td>
                  <td>{item.source}</td>
                  <td>
                    <strong>{item.display_name}</strong>
                  </td>
                  <td>
                    <span className={`pill ${item.recyclable ? 'pill-green' : 'pill-red'}`}>
                      {item.recyclable_status}
                    </span>
                  </td>
                  <td>{(item.confidence * 100).toFixed(1)}%</td>
                  <td>{item.bin_type}</td>
                  <td>
                    <button
                      type="button"
                      className="icon-btn"
                      title="Delete record"
                      onClick={() => onDelete(item.id)}
                    >
                      <Trash2 size={15} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
