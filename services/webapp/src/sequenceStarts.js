// Sequences are identified by where they start: the person and the time stamp
// ("YYYY-MM-DD HH:MM:SS") of their first value. The Pattern Explorer gets, for
// every cell and person, the starts of its sequences as [first, last] ranges of
// time steps counted from an origin (see `sequence_starts` of the backend).
//
// Time stamps are converted in UTC, so that daylight saving time of the browser
// cannot shift them.

const MINUTE = 60 * 1000

function toMillis(stamp) {
  return Date.parse(stamp.replace(' ', 'T') + 'Z')
}

function toStamp(millis) {
  return new Date(millis).toISOString().slice(0, 19).replace('T', ' ')
}

// time stamps at which the sequences of one person in one cell (e.g. "(2, 3)") start
export function startsOf(sequenceStarts, cell, patientId) {
  const ranges = sequenceStarts.cells[cell]?.[patientId] || []
  const origin = toMillis(sequenceStarts.origin)
  const step = sequenceStarts.step_minutes * MINUTE
  const starts = []
  for (const [first, last] of ranges) {
    for (let index = first; index <= last; index += sequenceStarts.window) {
      starts.push(toStamp(origin + index * step))
    }
  }
  return starts
}

// the cell (e.g. "(2, 3)") with the sequence of this person that starts at this time stamp; null if there is none
export function cellOf(sequenceStarts, patientId, stamp) {
  const index = (toMillis(stamp) - toMillis(sequenceStarts.origin)) / (sequenceStarts.step_minutes * MINUTE)
  for (const [cell, people] of Object.entries(sequenceStarts.cells)) {
    for (const [first, last] of people[patientId] || []) {
      if (index >= first && index <= last && (index - first) % sequenceStarts.window === 0) {
        return cell
      }
    }
  }
  return null
}

// time stamp of a cell of the pixel chart, from the start of its row (from 1) and its column (from 0)
export function stampAt(rowStarts, stepMinutes, row, column) {
  return toStamp(toMillis(rowStarts[row - 1]) + column * stepMinutes * MINUTE)
}
