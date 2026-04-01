import axios from 'axios';

const API_BASE_URL = '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Submit text for verification (async - returns verification ID)
 */
export async function submitVerification(text, url = null) {
  const response = await api.post('/verify', { text, url });
  return response.data;
}

/**
 * Submit text for verification (sync - waits for complete result)
 */
export async function verifySync(text, url = null) {
  const response = await api.post('/verify/sync', { text, url });
  return response.data;
}

/**
 * Get verification status/result by ID
 */
export async function getVerification(verificationId) {
  const response = await api.get(`/verify/${verificationId}`);
  return response.data;
}

/**
 * Get verification history
 */
export async function getHistory(page = 1, pageSize = 20) {
  const response = await api.get('/history', {
    params: { page, page_size: pageSize },
  });
  return response.data;
}

/**
 * Delete a verification from history
 */
export async function deleteVerification(verificationId) {
  const response = await api.delete(`/history/${verificationId}`);
  return response.data;
}

/**
 * Health check
 */
export async function healthCheck() {
  const response = await api.get('/health');
  return response.data;
}

export default api;
