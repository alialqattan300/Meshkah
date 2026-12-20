// Meshkah: the daily AI allowance shared by /api/claude and /api/voice.
// Files in api/ whose name starts with "_" are helpers, not endpoints.
//
// The check and the record happen in one database call (midad_ai_take in supabase-setup.sql),
// under a per-user lock, so many requests sent at the same moment can't all slip under the limit.

const DAILY_LIMIT = Number(process.env.MIDAD_DAILY_LIMIT || 60);
// Admins convert whole books to diacritized text (3 pages per request), so they get more.
const ADMIN_DAILY_LIMIT = Number(process.env.MIDAD_ADMIN_DAILY_LIMIT || 400);

// Returns null when the request may go ahead, else an error code for the client:
// 'rate_limited' (over today's allowance) or 'not_granted' (an admin-only task).
export async function takeUsage(sb, userId, adminOnly = false) {
  const { data, error } = await sb.rpc('midad_ai_take', { user_limit: DAILY_LIMIT, admin_limit: ADMIN_DAILY_LIMIT, admin_only: adminOnly });
  if (!error) return data === 'ok' ? null : data || 'rate_limited';
  // PGRST202: the function isn't in the database yet (the SQL update hasn't been run).
  // Fall back to the older count-then-insert check so the app keeps working until it is.
  if (error.code !== 'PGRST202') {
    console.error('midad_ai_take failed:', error.code, error.message);
    return 'rate_limited'; // fail closed
  }
  const since = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
  const [{ count, error: countError }, { data: admin }] = await Promise.all([
    sb.from('midad_ai_usage').select('id', { count: 'exact', head: true }).gte('created_at', since),
    sb.from('midad_admins').select('user_id').eq('user_id', userId).maybeSingle(),
  ]);
  if (countError) return 'rate_limited';
  if (adminOnly && !admin) return 'not_granted';
  if ((count || 0) >= (admin ? ADMIN_DAILY_LIMIT : DAILY_LIMIT)) return 'rate_limited';
  const { error: insertError } = await sb.from('midad_ai_usage').insert({ user_id: userId });
  return insertError ? 'rate_limited' : null;
}
