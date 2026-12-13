import React from 'react';
import { BarChart3, Camera, History, Recycle } from 'lucide-react';

export default function Header({ activeTab, onTabChange, health }) {
  const tabs = [
    { id: 'classify', label: 'Classify Waste', icon: Camera },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'history', label: 'History', icon: History },
  ];

  return (
    <header className="header">
      <div className="header-inner">
        <div className="brand">
          <div className="brand-icon">
            <Recycle size={24} />
          </div>
          <div>
            <h1>EcoSort AI</h1>
            <p>Intelligent Waste Classification System</p>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Primary navigation">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              className={`nav-tab ${activeTab === id ? 'active' : ''}`}
              onClick={() => onTabChange(id)}
            >
              <Icon size={17} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="status-pills">
          <span
            className={`status-pill ${health?.model_loaded ? 'ok' : 'warn'}`}
            title={health?.model_path || 'Model status'}
          >
            {health?.model_loaded
              ? health.demo_mode
                ? 'Model: Demo Mode'
                : 'Model: MobileNetV2 Ready'
              : 'Model: Not Loaded'}
          </span>
          <span className={`status-pill ${health?.mongodb_connected ? 'ok' : 'error'}`}>
            {health?.mongodb_connected ? 'MongoDB: Connected' : 'MongoDB: Offline'}
          </span>
        </div>
      </div>
    </header>
  );
}
