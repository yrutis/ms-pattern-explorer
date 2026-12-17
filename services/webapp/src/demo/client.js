// Requests of the app in the demo, which has no backend: Web Workers compute what the backend's endpoints would
// answer, from the synthetic data. The SOM has a worker of its own, so a long training does not hold up the other
// views. vite.config.js uses this module instead of request/backend.js when building the demo.

// written by `npm run demo:data`, from the backend's generator of the synthetic data
import dataFile from '../../demo-data/demo-data.bin.gz?url'

export const DEMO = true

const DATA_URL = new URL(dataFile, document.baseURI).href
const workers = new Map()
const pending = new Map()
let nextId = 0

function workerFor(path) {
  const kind = path.startsWith('/patternexplorer') ? 'som' : 'views'
  if (!workers.has(kind)) {
    const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' })
    worker.onmessage = ({ data }) => {
      const request = pending.get(data.id)
      if (!request) {
        return // cancelled
      }
      pending.delete(data.id)
      if (data.status < 400) {
        request.resolve(data.body)
      } else {
        request.reject(new Error(`${request.path}: the demo answered ${data.status}: ${data.body?.message}`))
      }
    }
    worker.onerror = (event) => {
      for (const [id, request] of pending) {
        if (request.kind === kind) {
          pending.delete(id)
          request.reject(new Error(`the demo stopped: ${event.message}`))
        }
      }
    }
    worker.postMessage({ type: 'load', url: DATA_URL })
    workers.set(kind, worker)
  }
  return workers.get(kind)
}

// the same as request/backend.js: the JSON the backend would answer
export function request(path, { method = 'GET', body, signal } = {}) {
  return new Promise((resolve, reject) => {
    const id = nextId++
    const kind = path.startsWith('/patternexplorer') ? 'som' : 'views'
    pending.set(id, { resolve, reject, path, kind })
    signal?.addEventListener('abort', () => {
      if (pending.delete(id)) {
        reject(new DOMException('The request was cancelled.', 'AbortError'))
      }
    })
    // as JSON, like a request to the backend: also turns Vue's reactive objects into plain data
    const json = body === undefined ? undefined : JSON.parse(JSON.stringify(body))
    workerFor(path).postMessage({ id, method, path, body: json })
  })
}
