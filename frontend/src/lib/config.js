export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
let baseWs = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000/api/v1/ws/stream';
if (!baseWs.endsWith('/stream')) baseWs += '/stream';
export const WS_URL = baseWs;
export const API_TOKEN = 'Bearer demo-secret-key-123';

export const fetchWithAuth = async (url, options = {}) => {
  // Ensure URL path ends with / to avoid 307 redirects that strip auth headers
  const urlObj = new URL(url);
  if (!urlObj.pathname.endsWith('/')) {
    urlObj.pathname += '/';
  }
  const headers = {
    ...options.headers,
    'Authorization': API_TOKEN,
    'Content-Type': 'application/json',
  };
  return fetch(urlObj.toString(), { ...options, headers });
};
