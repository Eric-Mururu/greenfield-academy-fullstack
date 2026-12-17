export const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.message || 'Request failed');
    this.status = status;
    this.data = data;
  }
}

export async function apiFetch(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = localStorage.getItem('school_token');
  if (auth && token) headers.Authorization = `Token ${token}`;
  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => ({}));
  if (response.status === 401) {
    localStorage.removeItem('school_token');
    window.location.assign('/login');
  }
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}
