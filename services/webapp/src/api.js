// Requests of the app: to the backend, or in the demo to the computation in the browser. vite.config.js points
// '@request' at request/backend.js or at demo/client.js.
export { DEMO, request } from '@request'

// The backend sends some fields as JSON text (for example from pandas' to_json)
// and others as plain JSON values. This returns the value in both cases.
export function parseField(value) {
  return typeof value === 'string' ? JSON.parse(value) : value
}
