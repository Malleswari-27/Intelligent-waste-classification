import React from 'react';
import { AlertTriangle, CheckCircle2, Info, Leaf, Trash2 } from 'lucide-react';

export default function ResultCard({ result }) {
  if (!result) {
    return (
      <section className="card result-card empty-state">
        <Leaf size={40} />
        <h3>Ready to Classify</h3>
        <p className="muted">
          Upload or capture an image of cardboard, glass, metal, paper, plastic, or general trash
          to inspect its recyclability and disposal instructions.
        </p>
      </section>
    );
  }

  const confidencePct = (result.confidence * 100).toFixed(1);

  return (
    <section className="card result-card">
      {result.is_demo && (
        <div className="banner warning-banner">
          <AlertTriangle size={16} />
          <span>
            <strong>Demo Mode:</strong> Using ImageNet MobileNetV2 heuristic mapping. Train on
            TrashNet for production accuracy.
          </span>
        </div>
      )}

      {!result.stored_in_db && (
        <div className="banner info-banner">
          <Info size={16} />
          <span>Classification succeeded, but MongoDB is offline so history was not saved.</span>
        </div>
      )}

      <div className="result-hero">
        <div>
          <span className="eyebrow">Predicted Category</span>
          <h2>{result.display_name}</h2>
          <p className="confidence-text">Confidence: <strong>{confidencePct}%</strong></p>
        </div>

        <div className={`recycle-badge ${result.recyclable ? 'recyclable' : 'non-recyclable'}`}>
          {result.recyclable ? <CheckCircle2 size={20} /> : <Trash2 size={20} />}
          <span>{result.recyclable_status}</span>
        </div>
      </div>

      <div className="bin-callout" style={{ borderLeftColor: result.bin_color }}>
        <span className="bin-dot" style={{ backgroundColor: result.bin_color }} />
        <div>
          <span className="eyebrow">Recommended Bin</span>
          <strong>{result.bin_type}</strong>
        </div>
      </div>

      <div className="result-section">
        <h4>Disposal Recommendations</h4>
        <ul className="recommendations-list">
          {result.recommendations.map((tip, index) => (
            <li key={index}>{tip}</li>
          ))}
        </ul>
      </div>

      <div className="result-notes">
        <div className="note-box avoid-box">
          <strong>What to Avoid:</strong> {result.avoid}
        </div>
        <div className="note-box eco-box">
          <strong>Environmental Impact:</strong> {result.environmental_note}
        </div>
      </div>

      <div className="result-section">
        <h4>Category Confidence Breakdown</h4>
        <div className="prob-list">
          {result.all_probabilities.map((item) => {
            const pct = (item.probability * 100).toFixed(1);
            return (
              <div key={item.category} className="prob-row">
                <span className="prob-label">{item.category}</span>
                <div className="prob-track">
                  <div
                    className={`prob-fill ${item.category === result.category ? 'top' : ''}`}
                    style={{ width: `${Math.max(2, item.probability * 100)}%` }}
                  />
                </div>
                <span className="prob-value">{pct}%</span>
              </div>
            );
          })}
        </div>
      </div>

      <div className="image-tech-meta">
        <span>
          OpenCV Preprocessed: {result.image_metadata.width}×{result.image_metadata.height}px
        </span>
        <span>Sharpness Score: {result.image_metadata.blur_score}</span>
        <span>Source: {result.source}</span>
      </div>
    </section>
  );
}
