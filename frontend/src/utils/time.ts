/**
 * The backend stores and returns timestamps as naive UTC (no timezone
 * offset in the string, e.g. "2026-09-09T11:14:17.123456" - see
 * backend/app/core/timeutils.py for why). JavaScript's `new Date(...)`
 * treats an ISO string with no offset as LOCAL time, not UTC, which made
 * every timestamp in the UI appear several hours off (matching the
 * backend/frontend timezone difference) instead of converting correctly.
 *
 * Always use this helper instead of `new Date(isoString)` for any
 * timestamp that came from the API, so it's correctly interpreted as UTC
 * and then converted to the browser's local time when displayed.
 */
export function parseUTC(iso: string): Date {
  if (!iso) return new Date(NaN);
  const hasTimezoneInfo = /Z$|[+-]\d{2}:?\d{2}$/.test(iso);
  return new Date(hasTimezoneInfo ? iso : `${iso}Z`);
}
