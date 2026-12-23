// Meshkah: checks before sign-up that an email's domain can receive mail,
// so confirmation emails stop bouncing off typos and made-up domains.
import { resolveMx, resolve4, resolve6 } from 'node:dns/promises';
import { appCors, isAppOrigin } from './_cors.js';

const EMAIL_RE = /^[^\s@]+@([^\s@]+\.[^\s@]+)$/;

// A light brake on abuse: at most 20 checks a minute from one address, per server instance.
// (Each Vercel instance keeps its own count; a Vercel Firewall rate-limit rule covers all of them.)
const WINDOW_MS = 60_000, MAX_PER_WINDOW = 20;
const hits = new Map();
function tooMany(ip) {
  const now = Date.now();
  if (hits.size > 5000) for (const [k, v] of hits) if (now - v.start > WINDOW_MS) hits.delete(k);
  const h = hits.get(ip);
  if (!h || now - h.start > WINDOW_MS) { hits.set(ip, { start: now, n: 1 }); return false; }
  return ++h.n > MAX_PER_WINDOW;
}

async function hasAny(fn, domain) {
  try { return (await fn(domain)).length > 0; } catch { return false; }
}

export default async function handler(req, res) {
  if (appCors(req, res)) return;
  if (req.method !== 'POST') return res.status(405).json({ code: 'method_not_allowed' });
  // Only the app's own sign-up form: JSON from the same site or the store app (other sites can't send JSON without CORS).
  if (!/^application\/json/i.test(req.headers['content-type'] || '')) return res.status(415).json({ code: 'invalid_request' });
  const origin = req.headers.origin;
  if (origin && origin !== `https://${req.headers.host}` && origin !== `http://${req.headers.host}` && !isAppOrigin(origin)) return res.status(403).json({ code: 'forbidden' });
  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || req.socket?.remoteAddress || '';
  if (tooMany(ip)) return res.status(429).json({ code: 'rate_limited' });
  const body = typeof req.body === 'string' ? safeJson(req.body) : req.body || {};
  const email = String(body.email || '').trim().toLowerCase();
  const m = email.length <= 254 && email.match(EMAIL_RE);
  if (!m) return res.status(200).json({ ok: false, reason: 'format' });
  const domain = m[1];

  let mx = null;
  try { mx = await resolveMx(domain); } catch (e) {
    // ENOTFOUND / ENODATA mean the domain has no mail records; anything else is a DNS hiccup.
    if (!['ENOTFOUND', 'ENODATA', 'ESERVFAIL', 'ENONAME'].includes(e.code)) return res.status(200).json({ ok: true, unsure: true });
  }
  // A "null MX" (RFC 7505) says the domain takes no mail.
  if (mx && mx.length && !(mx.length === 1 && mx[0].exchange === '')) return res.status(200).json({ ok: true });
  if (mx && mx.length) return res.status(200).json({ ok: false, reason: 'no_mail' });
  // No MX: mail falls back to the domain's own address record.
  const hasHost = (await hasAny(resolve4, domain)) || (await hasAny(resolve6, domain));
  if (hasHost) return res.status(200).json({ ok: true });
  // Only say no when DNS itself works, so a resolver outage never blocks sign-ups.
  if (!(await hasAny(resolveMx, 'gmail.com'))) return res.status(200).json({ ok: true, unsure: true });
  return res.status(200).json({ ok: false, reason: 'no_mail' });
}

function safeJson(s) { try { return JSON.parse(s); } catch { return {}; } }
