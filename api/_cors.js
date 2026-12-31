// Meshkah: lets the store app (Capacitor) call the API from its own origin.
// The app's page is served from inside the app (https://localhost on Android, capacitor://localhost on iOS),
// so its requests to this site are cross-origin. Only those two origins are allowed; the website itself
// is same-origin and needs nothing. Returns true when the request was a preflight that is now answered.
const APP_ORIGINS = new Set(['https://localhost', 'capacitor://localhost']);

export function appCors(req, res) {
  const origin = req.headers.origin;
  if (!origin || !APP_ORIGINS.has(origin)) return false;
  res.setHeader('Access-Control-Allow-Origin', origin);
  res.setHeader('Vary', 'Origin');
  if (req.method !== 'OPTIONS') return false;
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'authorization, content-type');
  res.setHeader('Access-Control-Max-Age', '86400');
  res.status(204).end();
  return true;
}

export const isAppOrigin = (origin) => APP_ORIGINS.has(origin);
