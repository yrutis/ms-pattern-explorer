// A Web Worker of the demo: loads the synthetic data once, then answers requests like the backend.

import { decode, unpack } from './data.js'
import { handle } from './router.js'
import { Views } from './views.js'

let views

async function load(url) {
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`the demo data (${url}) could not be loaded: ${response.status}`)
  }
  return new Views(decode(await unpack(await response.arrayBuffer())))
}

self.onmessage = async ({ data: message }) => {
  if (message.type === 'load') {
    views = load(message.url)
    return
  }
  let answer
  try {
    answer = handle(await views, message.method, message.path, message.body)
  } catch (error) {
    answer = { status: 500, body: { status: 'fail', message: String(error.message || error) } }
  }
  self.postMessage({ id: message.id, ...answer })
}
