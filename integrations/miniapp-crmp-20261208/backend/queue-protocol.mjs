import { constantHex, mac } from './auth.mjs';
import { need } from './errors.mjs';

export const ACTIONS = new Set(['boot', 'heartbeat', 'claim', 'approve', 'status', 'validate', 'cancel']);
export const HEX64 = /^[a-f0-9]{64}$/;
export const SERVER_ID = /^[a-z0-9_-]{1,32}$/;
export const REQUEST_FIELDS = ['request_id','server_id','boot_id','session_epoch','account_id','action','argument','issued_at'];
export const RESPONSE_FIELDS = ['request_id','server_id','boot_id','session_epoch','account_id','action','status','claim_id','telegram_id','confirmation_nonce','expires_at','issued_at'];
export const canonicalRequest = row => `RRP-QUEUE-REQ-1|${REQUEST_FIELDS.map(k => row[k]).join('|')}`;
export const canonicalResponse = row => `RRP-QUEUE-RESP-1|${RESPONSE_FIELDS.map(k => row[k]).join('|')}`;
export const serviceCodeMAC = (key, server, code) => {
  need(typeof key === 'string' && HEX64.test(key), 'BRIDGE_KEY_NOT_CONFIGURED', 503);
  need(SERVER_ID.test(server) && typeof code === 'string' && /^[0-9]{6}$/.test(code), 'INVALID_CODE');
  // This key is distinct from GAME_BRIDGE_KEY; input exactly matches Pawn.
  return mac(key, code);
};
export function exactInteger(value, minimum, maximum) {
  if (typeof value === 'number') need(Number.isSafeInteger(value), 'INVALID_BRIDGE_REQUEST');
  else need(typeof value === 'string' && /^(0|[1-9][0-9]{0,15})$/.test(value), 'INVALID_BRIDGE_REQUEST');
  const n = Number(value); need(n >= minimum && n <= maximum, 'INVALID_BRIDGE_REQUEST'); return n;
}
export function verifyQueueRequest(row, serviceKey, expectedServer, now) {
  need(typeof serviceKey === 'string' && HEX64.test(serviceKey), 'BRIDGE_KEY_NOT_CONFIGURED', 503);
  need(row && typeof row === 'object' && HEX64.test(row.request_id) && HEX64.test(row.boot_id), 'INVALID_BRIDGE_REQUEST');
  need(typeof row.server_id === 'string' && SERVER_ID.test(row.server_id) && row.server_id === expectedServer && ACTIONS.has(row.action), 'INVALID_BRIDGE_REQUEST');
  const normalized = {
    request_id:row.request_id, server_id:row.server_id, boot_id:row.boot_id,
    session_epoch:exactInteger(row.session_epoch, 0, 2147483647),
    account_id:exactInteger(row.account_id, 0, 2147483647), action:row.action,
    argument:row.argument, issued_at:exactInteger(row.issued_at, 1, 2147483647),
  };
  need(typeof normalized.argument === 'string' && normalized.argument.length <= 130 && /^[a-f0-9:-]+$/.test(normalized.argument), 'INVALID_BRIDGE_REQUEST');
  if (normalized.action === 'boot' || normalized.action === 'heartbeat') need(normalized.account_id === 0 && normalized.session_epoch === 0 && normalized.argument === '-', 'INVALID_BRIDGE_REQUEST');
  else {
    need(normalized.account_id > 0 && normalized.session_epoch > 0, 'INVALID_BRIDGE_REQUEST');
    if (normalized.action === 'cancel') need(normalized.argument==='-' || HEX64.test(normalized.argument), 'INVALID_BRIDGE_REQUEST');
    else if (normalized.action === 'claim' || normalized.action === 'status') need(HEX64.test(normalized.argument), 'INVALID_BRIDGE_REQUEST');
    else need(/^[a-f0-9]{64}:[a-f0-9]{64}$/.test(normalized.argument), 'INVALID_BRIDGE_REQUEST');
  }
  need(constantHex(row.mac, mac(serviceKey, canonicalRequest(normalized))), 'INVALID_BRIDGE_SIGNATURE', 401);
  need(now - normalized.issued_at <= 60 && normalized.issued_at - now <= 30, 'EXPIRED_BRIDGE_REQUEST', 401);
  return normalized;
}
export function signQueueResponse(request, values, serviceKey, now) {
  const response = {
    request_id:request.request_id, server_id:request.server_id, boot_id:request.boot_id,
    session_epoch:request.session_epoch, account_id:request.account_id, action:request.action,
    status:values.status, claim_id:values.claim_id ?? '-', telegram_id:values.telegram_id ?? '-',
    confirmation_nonce:values.confirmation_nonce ?? '-', expires_at:values.expires_at ?? now + 60,
    issued_at:now,
  };
  need(/^[A-Z_]{1,16}$/.test(response.status), 'INVALID_BRIDGE_RESPONSE', 500);
  need(response.claim_id === '-' || HEX64.test(response.claim_id), 'INVALID_BRIDGE_RESPONSE', 500);
  need(response.confirmation_nonce === '-' || HEX64.test(response.confirmation_nonce), 'INVALID_BRIDGE_RESPONSE', 500);
  need(response.telegram_id === '-' || /^[1-9][0-9]{0,19}$/.test(response.telegram_id), 'INVALID_BRIDGE_RESPONSE', 500);
  response.mac = mac(serviceKey, canonicalResponse(response)); return response;
}
