// Meshkah: checks before sign-up that an email's domain can receive mail,
// so confirmation emails stop bouncing off typos and made-up domains.
import { resolveMx, resolve4, resolve6 } from 'node:dns/promises';

const EMAIL_RE = /^[^\s@]+@([^\s@]+\.[^\s@]+)$/;

async function hasAny(fn, domain) {
  try { return (await fn(domain)).length > 0; } catch { return false; }
}

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ code: 'method_not_allowed' });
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
