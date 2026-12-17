// The backend's endpoints for the demo: reads path and query parameters as the Flask app does, with the same
// checks, and answers with the same JSON, computed by Views.

import { DemoError } from './views.js'

const GRANULARITY = { 1: '1min', 2: '15min', 3: 'h', 4: 'D' }
const NORM = { MinMax: 'min_max', 'Z-Score': 'z_score' }
const ATTRIBUTES = ['heartrate', 'steps']

// a query parameter as a whole number from low to high, as the backend's whole_number: digits only, as
// Python's int() reads them, so neither "1e1" nor "0x10"
function wholeNumber(query, name, low, high) {
  const text = query.get(name)
  const value = Number(text)
  if (text === null || !/^\s*[+-]?\d+\s*$/.test(text) || value < low || value > high) {
    throw new DemoError(400, `${name} must be a whole number from ${low} to ${high}`)
  }
  return value
}

function oneOf(query, name, choices) {
  const value = query.get(name)
  if (!choices.includes(value)) {
    throw new DemoError(400, `${name} must be one of ${choices.join(', ')}`)
  }
  return value
}

// the settings every view needs, as the backend's parse_basic_args
function settings(query) {
  return {
    attribute: oneOf(query, 'attribute', ATTRIBUTES),
    windowSize: wholeNumber(query, 'windowSize', 1, 10),
    seqLen: wholeNumber(query, 'seqLen', 2, 24),
    granularity: GRANULARITY[wholeNumber(query, 'granularityLevel', 1, 4)],
    norm: NORM[oneOf(query, 'norm', Object.keys(NORM))],
  }
}

function checkPerson(views, person, everyone = true) {
  if (person === 0 && everyone) return
  if (person === 0) {
    throw new DemoError(400, 'this request needs one person; 0 means everyone')
  }
  if (!views.data.people.includes(person)) {
    throw new DemoError(404, `there is no person ${person}`)
  }
}

// the body of a request as the backend's json_body reads it: a JSON object, or none
function jsonBody(body) {
  if (body === undefined) return {}
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    throw new DemoError(400, 'the body must be a JSON object')
  }
  return body
}

// start times of the sequences to frame, as the backend's parse_starts
function parseStarts(starts) {
  if (starts === undefined || starts === null) return []
  if (!Array.isArray(starts) || !starts.every((start) => typeof start === 'string')) {
    throw new DemoError(400, 'starts must be a list of time stamps')
  }
  return starts
}

const METHODS = { ping: 'GET', patients: 'GET', patternexplorer: 'GET', pixelchart: 'POST', similarpatterns: 'POST' }

// { status, body } for a request; `start` is passed on to the SOM (see Views.patternExplorer)
export function handle(views, method, path, body, start) {
  const { pathname, searchParams: query } = new URL(path, 'http://demo')
  const [resource, id, extra] = pathname.split('/').filter(Boolean)
  const person = id === undefined ? undefined : Number(id)
  const ok = (answer) => ({ status: 200, body: answer })
  try {
    if (extra !== undefined || (id !== undefined && !Number.isInteger(person))) {
      throw new DemoError(404, `${pathname} is no endpoint`)
    }
    if (method === 'GET' && resource === 'ping' && id === undefined) {
      return ok({ status: 'success', message: 'pong!' })
    }
    if (method === 'GET' && resource === 'patients') {
      if (id === undefined) {
        return ok(views.patients())
      }
      checkPerson(views, person, false)
      return ok(views.patient(person))
    }
    if (method === 'GET' && resource === 'patternexplorer' && id !== undefined) {
      checkPerson(views, person)
      const chosen = settings(query)
      const somShape = wholeNumber(query, 'somShape', 3, 9)
      const iterations = wholeNumber(query, 'trainingIter', 1, 100) * 100
      return ok(views.patternExplorer(person, { ...chosen, somShape, iterations }, start))
    }
    if (method === 'POST' && resource === 'pixelchart' && id !== undefined) {
      checkPerson(views, person, false)
      const chosen = settings(query)
      const month = wholeNumber(query, 'month', 1, 12)
      if (!views.patient(person).available_months.includes(month)) {
        throw new DemoError(400, `person ${person} has no data in month ${month}`)
      }
      return ok(views.pixelChart(person, { ...chosen, month }, parseStarts(jsonBody(body).starts)))
    }
    if (method === 'POST' && resource === 'similarpatterns' && id !== undefined) {
      checkPerson(views, person)
      const chosen = settings(query)
      const showTop = wholeNumber(query, 'showTop', 1, 100)
      const { patterns, start: from } = jsonBody(body)
      return ok(views.similarPatterns(person, { ...chosen, showTop }, patterns, from))
    }
    if (resource in METHODS && method !== METHODS[resource]) {
      throw new DemoError(405, 'The method is not allowed for the requested URL.')
    }
    throw new DemoError(404, `${method} ${pathname} is no endpoint`)
  } catch (error) {
    if (error instanceof DemoError) {
      return { status: error.status, body: { status: 'fail', message: error.message } }
    }
    return { status: 500, body: { status: 'fail', message: String(error) } }
  }
}
