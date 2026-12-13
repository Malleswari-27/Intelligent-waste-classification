import React, { useCallback, useEffect, useState } from 'react';
import {
  classifyWasteImage,
  deleteHistoryItem,
  fetchAnalytics,
  fetchHealth,
  fetchHistory,
} from './api/wasteApi';
import AnalyticsDashboard from './components/AnalyticsDashboard';
import Header from './components/Header';
import HistoryTable from './components/HistoryTable';
import ImageUploader from './components/ImageUploader';
import ResultCard from './components/ResultCard';

export default function App() {
  const [activeTab, setActiveTab] = useState('classify');
  const [health, setHealth] = useState(null);

  const [classificationResult, setClassificationResult] = useState(null);
  const [classifyLoading, setClassifyLoading] = useState(false);
  const [classifyError, setClassifyError] = useState('');

  const [analytics, setAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState('');

  const [historyData, setHistoryData] = useState({ items: [], total: 0 });
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');
  const [filters, setFilters] = useState({ category: 'all', recyclable: 'all' });

  const loadHealth = useCallback(async () => {
    try {
      const data = await fetchHealth();
      setHealth(data);
    } catch {
      setHealth(null);
    }
  }, []);

  const loadAnalytics = useCallback(async () => {
    setAnalyticsLoading(true);
    setAnalyticsError('');
    try {
      const data = await fetchAnalytics();
      setAnalytics(data);
    } catch (err) {
      setAnalyticsError(err.message);
    } finally {
      setAnalyticsLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true);
    setHistoryError('');
    try {
      const data = await fetchHistory(filters);
      setHistoryData(data);
    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadHealth();
  }, [loadHealth]);

  useEffect(() => {
    if (activeTab === 'analytics') loadAnalytics();
    if (activeTab === 'history') loadHistory();
  }, [activeTab, loadAnalytics, loadHistory]);

  const handleClassify = async (fileOrBlob, source, filename) => {
    setClassifyLoading(true);
    setClassifyError('');
    try {
      const result = await classifyWasteImage(fileOrBlob, source, filename);
      setClassificationResult(result);
      loadHealth();
    } catch (err) {
      setClassifyError(err.message);
    } finally {
      setClassifyLoading(false);
    }
  };

  const handleDeleteHistory = async (id) => {
    try {
      await deleteHistoryItem(id);
      await loadHistory();
      if (analytics) loadAnalytics();
    } catch (err) {
      setHistoryError(err.message);
    }
  };

  return (
    <div className="app-shell">
      <Header activeTab={activeTab} onTabChange={setActiveTab} health={health} />

      <main className="main-content">
        {activeTab === 'classify' && (
          <>
            {classifyError && <div className="banner error-banner">{classifyError}</div>}
            <div className="classify-grid">
              <ImageUploader onClassify={handleClassify} isLoading={classifyLoading} />
              <ResultCard result={classificationResult} />
            </div>
          </>
        )}

        {activeTab === 'analytics' && (
          <AnalyticsDashboard
            analytics={analytics}
            loading={analyticsLoading}
            error={analyticsError}
            onRefresh={loadAnalytics}
          />
        )}

        {activeTab === 'history' && (
          <HistoryTable
            items={historyData.items}
            total={historyData.total}
            loading={historyLoading}
            error={historyError}
            filters={filters}
            onFilterChange={setFilters}
            onRefresh={loadHistory}
            onDelete={handleDeleteHistory}
          />
        )}
      </main>
    </div>
  );
}
