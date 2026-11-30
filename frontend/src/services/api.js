const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || err.message || 'Request failed');
  }
  return res.json();
}

export const api = {
  // Status
  getStatus: () => request('/status'),

  // Documents
  listDocuments: () => request('/documents'),
  searchDocuments: (q) => request(`/documents/search?q=${encodeURIComponent(q)}`),
  deleteDocument: (id) => request(`/documents/${id}`, { method: 'DELETE' }),
  uploadDocument: async (file, subject = 'General', onProgress) => {
    const form = new FormData();
    form.append('file', file);
    form.append('subject', subject);
    // Simple fetch (progress needs XHR for full support)
    const res = await fetch(`${API_BASE}/documents/upload`, {
      method: 'POST',
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || 'Upload failed');
    }
    return res.json();
  },
  getDocumentFileUrl: (id) => `${API_BASE}/documents/${id}/file`,

  // Chat
  chat: (question, sessionId = null, documentIds = null) =>
    request('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, session_id: sessionId, document_ids: documentIds }),
    }),

  study: (tool, topic = null, sessionId = null, documentIds = null) =>
    request('/study', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tool, topic, session_id: sessionId, document_ids: documentIds }),
    }),

  // Sessions
  listSessions: () => request('/sessions'),
  getSession: (id) => request(`/sessions/${id}`),
  deleteSession: (id) => request(`/sessions/${id}`, { method: 'DELETE' }),
};
