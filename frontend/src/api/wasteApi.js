const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function parseResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed with status ${response.status}`);
  }
  return data;
}

export async function fetchHealth() {
  const response = await fetch(`${API_BASE}/api/health`);
  return parseResponse(response);
}

export async function classifyWasteImage(fileOrBlob, source = 'upload', filename = 'waste-image.jpg') {
  const formData = new FormData();
  formData.append('image', fileOrBlob, filename);
  formData.append('source', source);

  const response = await fetch(`${API_BASE}/api/classify`, {
    method: 'POST',
    body: formData,
  });
  return parseResponse(response);
}

export async function fetchAnalytics() {
  const response = await fetch(`${API_BASE}/api/analytics`);
  return parseResponse(response);
}

export async function fetchHistory({ category = 'all', recyclable = 'all', limit = 30 } = {}) {
  const params = new URLSearchParams();
  if (category && category !== 'all') params.set('category', category);
  if (recyclable !== 'all') params.set('recyclable', recyclable);
  params.set('limit', String(limit));

  const response = await fetch(`${API_BASE}/api/history?${params.toString()}`);
  return parseResponse(response);
}

export async function deleteHistoryItem(id) {
  const response = await fetch(`${API_BASE}/api/history/${id}`, {
    method: 'DELETE',
  });
  return parseResponse(response);
}
