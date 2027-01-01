import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('campusassist_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !window.location.pathname.startsWith('/login')) {
      localStorage.removeItem('campusassist_token');
      localStorage.removeItem('campusassist_user');
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(err: any, fallback = 'Something went wrong.'): string {
  if (err?.response?.data?.detail) {
    const d = err.response.data.detail;
    if (typeof d === 'string') return d;
    if (Array.isArray(d)) return d.map((x: any) => x.msg || JSON.stringify(x)).join(', ');
  }
  if (err?.message) return err.message;
  return fallback;
}

export async function downloadProtectedPdf(documentId: string, filename: string): Promise<void> {
  const resp = await api.get(`/documents/${documentId}/download`, {
    responseType: 'blob',
  });
  const url = window.URL.createObjectURL(new Blob([resp.data], { type: 'application/pdf' }));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

export async function openProtectedPdf(documentId: string): Promise<void> {
  const resp = await api.get(`/documents/${documentId}/download`, {
    responseType: 'blob',
  });
  const url = window.URL.createObjectURL(new Blob([resp.data], { type: 'application/pdf' }));
  window.open(url, '_blank', 'noopener,noreferrer');
}
