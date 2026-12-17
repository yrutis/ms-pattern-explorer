// Time stamps without time zone, as the backend writes them ("YYYY-MM-DD HH:MM:SS"). They are handled as UTC
// milliseconds, so that daylight saving time of the browser cannot shift them.

export const MINUTE = 60 * 1000
export const DAY = 24 * 60 * MINUTE

export function parseStamp(stamp) {
  return Date.parse(stamp.replace(' ', 'T') + 'Z')
}

export function formatStamp(millis) {
  return new Date(millis).toISOString().slice(0, 19).replace('T', ' ')
}

// 0 for Monday to 6 for Sunday, like pandas' day_of_week
export function weekday(millis) {
  return (new Date(millis).getUTCDay() + 6) % 7
}

// ISO 8601 week number, like pandas' isocalendar().week
export function isoWeek(millis) {
  const thursday = millis - weekday(millis) * DAY + 3 * DAY
  const yearStart = Date.UTC(new Date(thursday).getUTCFullYear(), 0, 1)
  return 1 + Math.floor((thursday - yearStart) / (7 * DAY))
}

export function monthStart(year, month) {
  return Date.UTC(year, month - 1, 1)
}

export function daysInMonth(year, month) {
  return new Date(Date.UTC(year, month, 0)).getUTCDate()
}
