export class ApiError extends Error {
  constructor(code, status = 400) { super(code); this.name = 'ApiError'; this.code = code; this.status = status; }
}
export function need(value, code, status = 400) { if (!value) throw new ApiError(code, status); }
