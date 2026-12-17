// Parity of the demo with the backend: the demo computes in the browser what the backend's endpoints answer.
// Needs the demo data and the backend's answers (see the README of the frontend):
//
//   npm run demo:data && npm run demo:parity && npm run test:demo

import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { describe, test } from 'node:test'
import { fileURLToPath } from 'node:url'

import { decode, unpack } from '../src/demo/data.js'
import { handle } from '../src/demo/router.js'
import { pcaWeights } from '../src/demo/som.js'
import { Views } from '../src/demo/views.js'

const folder = (name) => fileURLToPath(new URL(`../demo-data/${name}`, import.meta.url))
const file = readFileSync(folder('demo-data.bin.gz'))
const views = new Views(decode(await unpack(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength))))
const cases = JSON.parse(readFileSync(folder('parity/cases.json'), 'utf8')).map((name) =>
  JSON.parse(readFileSync(folder(`parity/${name}`), 'utf8')),
)

// fields the backend sends as JSON text
const parse = (value) => (typeof value === 'string' && /^[[{]/.test(value) ? JSON.parse(value) : value)

// equal, with numbers equal up to rounding: pandas writes floats with 10 decimals
function same(actual, expected, where = 'answer') {
  if (typeof expected === 'number' && typeof actual === 'number') {
    assert.ok(Math.abs(actual - expected) <= 1e-9 + 1e-9 * Math.abs(expected), `${where}: ${actual} != ${expected}`)
  } else if (Array.isArray(expected)) {
    assert.ok(Array.isArray(actual), `${where}: not a list`)
    assert.equal(actual.length, expected.length, `${where}: length`)
    expected.forEach((item, i) => same(actual[i], item, `${where}[${i}]`))
  } else if (expected && typeof expected === 'object') {
    assert.ok(actual && typeof actual === 'object', `${where}: not an object`)
    assert.deepEqual(Object.keys(actual).sort(), Object.keys(expected).sort(), `${where}: keys`)
    for (const key of Object.keys(expected)) {
      same(parse(actual[key]), parse(expected[key]), `${where}.${key}`)
    }
  } else {
    assert.equal(actual, expected, where)
  }
}

const path = (c) => `${c.path}?${new URLSearchParams(c.query)}`
const without = (answer, ...keys) => Object.fromEntries(Object.entries(answer).filter(([key]) => !keys.includes(key)))

describe('the demo answers like the backend', () => {
  for (const c of cases) {
    test(c.name, () => {
      const { status, body } = handle(views, c.method, path(c), c.body, c.start)
      assert.equal(status, c.status)
      if (status !== 200) {
        assert.equal(body.status, c.answer.status)
        return
      }
      // run times differ, of course
      same(without(body, 'time needed', 'time_dif'), without(c.answer, 'time needed', 'time_dif'))
    })
  }
})

describe('the SOM of the demo', () => {
  const explorers = cases.filter((c) => c.start)

  test('starts on the plane of the same principal components as MiniSom, maybe mirrored', () => {
    for (const c of explorers) {
      const size = Number(c.query.somShape)
      const length = Number(c.query.seqLen)
      const sequences = views.sequences(Number(c.path.split('/')[2]), settingsOf(c))
      const own = pcaWeights(sequences.count, length, size, size, sequences.vectorOf)
      const mirrored = (flipRows, flipColumns) =>
        Array.from(own, (_, index) => {
          const k = index % length
          const cell = Math.floor(index / length)
          const row = flipRows ? size - 1 - Math.floor(cell / size) : Math.floor(cell / size)
          const column = flipColumns ? size - 1 - (cell % size) : cell % size
          return own[(row * size + column) * length + k]
        })
      const close = (weights) => weights.every((w, i) => Math.abs(w - c.start.weights[i]) < 1e-9)
      const matches = [
        [false, false],
        [true, false],
        [false, true],
        [true, true],
      ].some(([rows, columns]) => close(mirrored(rows, columns)))
      assert.ok(matches, `${c.name}: initial weights differ`)
    }
  })

  test('trains on its own order without errors and uses every cell sensibly', () => {
    const c = explorers[0]
    const { status, body } = handle(views, c.method, path(c), c.body)
    assert.equal(status, 200)
    const counted = body.message.reduce((sum, cell) => sum + cell[4], 0)
    const expected = parse(c.answer.message).reduce((sum, cell) => sum + cell[4], 0)
    assert.equal(counted, expected)
  })
})

// the settings of a Pattern Explorer request, as the router reads them
function settingsOf(c) {
  const granularity = { 1: '1min', 2: '15min', 3: 'h', 4: 'D' }[c.query.granularityLevel]
  const norm = { MinMax: 'min_max', 'Z-Score': 'z_score' }[c.query.norm]
  return { ...c.query, granularity, norm, seqLen: Number(c.query.seqLen), windowSize: Number(c.query.windowSize) }
}
