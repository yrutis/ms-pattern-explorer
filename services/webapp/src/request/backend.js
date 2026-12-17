// Requests of the app to the backend. The demo replaces this module with demo/client.js (see vite.config.js).

// Address of the backend. The backend README starts it on port 5001, because macOS often uses port 5000 for
// AirPlay. To use another address, set VITE_API_URL, for example in services/webapp/.env.local.
const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5001'

export const DEMO = false

// the JSON answer of an endpoint, e.g. request('/patients'); a body is sent as JSON
export async function request(path, { method = 'GET', body, signal } = {}) {
  const options = { method, signal }
  if (body !== undefined) {
    options.body = JSON.stringify(body)
    options.headers = { 'Content-type': 'application/json; charset=UTF-8' }
  }
  let response
  try {
    response = await fetch(API_URL + path, options)
  } catch (error) {
    if (error.name === 'AbortError') {
      throw error
    }
    throw new Error(`No answer from the backend at ${API_URL}. Start it as described in the README.`, {
      cause: error,
    })
  }
  if (!response.ok) {
    // the backend explains invalid requests in `message`
    const answer = await response.json().catch(() => ({}))
    throw new Error(`${path}: ${answer.message || `the backend answered ${response.status}`}`)
  }
  return response.json()
}
