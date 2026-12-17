// Cases of the demo's views that the synthetic data, March to May, does not reach.

import assert from 'node:assert/strict'
import { test } from 'node:test'

import { DAY, MINUTE } from '../src/demo/time.js'
import { Views } from '../src/demo/views.js'

// one person with a heart rate of 70 in every minute of the given days
function dataOf(first, days) {
  const minutes = days * (DAY / MINUTE)
  return {
    start: Date.parse(`${first}T00:00:00Z`),
    minutes,
    people: [1],
    values: { heartrate: [new Float64Array(minutes).fill(70)], steps: [new Float64Array(minutes).fill(0)] },
    weather: { start: Date.parse(`${first}T00:00:00Z`), hours: 0, icons: [] },
  }
}

test('the pixel chart by day keeps the weeks in order across New Year', () => {
  // Sunday, 1 January 2023, belongs to ISO week 52 of 2022; the same case as in the backend's tests
  const views = new Views(dataOf('2022-12-28', 14))
  const chart = views.pixelChart(1, { attribute: 'heartrate', granularity: 'D', month: 1 }, [
    '2023-01-01 00:00:00',
    '2023-01-09 00:00:00',
  ])

  assert.deepEqual(chart.y_text, ['Week 52', 'Week 1', 'Week 2'])
  assert.deepEqual(chart.row_starts, ['2022-12-26 00:00:00', '2023-01-02 00:00:00', '2023-01-09 00:00:00'])
  assert.deepEqual(chart.not_selected.values[0], ['null', 'null', 70, 70, 70, 70, 70])
  assert.deepEqual(chart.not_selected.values[2], [70, 70, 'null', 'null', 'null', 'null', 'null'])
  assert.deepEqual(chart.selected_x_y, { first_x: [6, 0], first_y: [1, 3] })
})
