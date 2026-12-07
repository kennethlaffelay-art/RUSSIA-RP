import { createHash, createHmac, randomBytes, timingSafeEqual } from 'node:crypto';
import { need } from './errors.mjs';

export const sha256 = value => createHash('sha256').update(value).digest('hex');
export const mac = (key, value) => createHmac('sha256', key).update(value).digest('hex');
export const randomHex = () => randomBytes(32).toString('hex');
export const randomToken = () => randomBytes(32).toString('base64url');
export function constantHex(a, b) {
  return typeof a === 'string' && typeof b === 'string' && /^[a-f0-9]{64}$/.test(a) && /^[a-f0-9]{64}$/.test(b) && timingSafeEqual(Buffer.from(a, 'hex'), Buffer.from(b, 'hex'));
}
export function decimalID(value, maximum = 2147483647n) {
  need(typeof value === 'string' && /^[1-9][0-9]{0,19}$/.test(value), 'INVALID_ID');
  const n = BigInt(value); need(n <= maximum, 'INVALID_ID'); return value;
}
export function cleanText(value, maximum = 128) {
  if (typeof value !== 'string') return '';
  return [...value.replace(/\{[a-fA-F0-9]{6,8}\}/g, '').replace(/[\x00-\x1f\x7f-\x9f]/g, '')].slice(0, maximum).join('');
}

/** Official Telegram HMAC path: exclude hash only, retaining signature if sent. */
export function validateTelegramInitData(raw, botToken, now = Math.floor(Date.now() / 1000)) {
  need(typeof botToken === 'string' && botToken.length >= 20, 'TELEGRAM_NOT_CONFIGURED', 503);
  need(typeof raw === 'string' && raw.length > 0 && Buffer.byteLength(raw, 'utf8') <= 16384, 'INVALID_TELEGRAM_AUTH', 401);
  need(!/%(?![0-9a-fA-F]{2})/.test(raw), 'INVALID_TELEGRAM_AUTH', 401);
  const entries = [...new URLSearchParams(raw)], seen = new Set();
  need(entries.length > 2 && entries.length <= 32, 'INVALID_TELEGRAM_AUTH', 401);
  for (const [key, value] of entries) {
    need(/^[a-z_]{1,64}$/.test(key) && !seen.has(key) && !/[\r\n\0]/.test(value), 'INVALID_TELEGRAM_AUTH', 401);
    seen.add(key);
  }
  const params = new Map(entries), hash = params.get('hash');
  need(typeof hash === 'string' && /^[a-f0-9]{64}$/.test(hash), 'INVALID_TELEGRAM_AUTH', 401);
  const check = entries.filter(([key]) => key !== 'hash').sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0).map(([k, v]) => `${k}=${v}`).join('\n');
  const secret = createHmac('sha256', 'WebAppData').update(botToken).digest();
  need(constantHex(hash, mac(secret, check)), 'INVALID_TELEGRAM_AUTH', 401);
  const timestamp = params.get('auth_date');
  need(typeof timestamp === 'string' && /^[1-9][0-9]{0,10}$/.test(timestamp), 'INVALID_TELEGRAM_AUTH', 401);
  const authDate = Number(timestamp);
  need(Number.isSafeInteger(now) && now - authDate <= 300 && authDate - now <= 30, 'EXPIRED_TELEGRAM_AUTH', 401);
  let user;
  try { user = JSON.parse(params.get('user')); } catch { need(false, 'INVALID_TELEGRAM_AUTH', 401); }
  need(user && typeof user === 'object' && !Array.isArray(user) && Number.isSafeInteger(user.id) && user.id > 0 && user.id <= 2 ** 52 - 1 && user.is_bot !== true, 'INVALID_TELEGRAM_AUTH', 401);
  return {
    telegramId: String(user.id), firstName: cleanText(user.first_name),
    username: typeof user.username === 'string' && /^[A-Za-z0-9_]{1,32}$/.test(user.username) ? user.username : null,
    authDate, replayDigest: sha256(`RRP-TG-INIT-1\n${check}\n${hash}`), replayExpiresAt: authDate + 331,
  };
}
