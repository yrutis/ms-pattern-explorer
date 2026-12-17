// What the backend's endpoints compute, for the demo in the browser. Each method returns the same JSON as the
// endpoint of the same name, from the synthetic data the backend generates (see data.js).

import { pairwiseSum, percentile, round2, roundHalfEven } from './numeric.js'
import { closestCell, trainSom } from './som.js'
import { DAY, MINUTE, daysInMonth, formatStamp, isoWeek, monthStart, weekday } from './time.js'

export const STEP_MINUTES = { '1min': 1, '15min': 15, h: 60, D: 24 * 60 }
const PARTS_OF_DAY = ['morning', 'afternoon', 'evening', 'night']
const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

function partOfDay(millis) {
  const hour = new Date(millis).getUTCHours()
  if (hour >= 3 && hour < 9) return 'morning'
  if (hour >= 9 && hour < 15) return 'afternoon'
  if (hour >= 15 && hour < 21) return 'evening'
  return 'night'
}

// a value for JSON: NaN becomes null, as in the backend's answers
const json = (value) => (Number.isNaN(value) ? null : value)

// [first, last] runs of sorted integers in which each is `step` above the one before
function ranges(sorted, step) {
  const runs = []
  for (const value of sorted) {
    const last = runs[runs.length - 1]
    if (last && value - last[1] === step) {
      last[1] = value
    } else {
      runs.push([value, value])
    }
  }
  return runs
}

export class Views {
  constructor(data) {
    this.data = data
    this.cache = new Map()
  }

  // the people of a request: everyone for 0
  peopleOf(patientId) {
    return patientId === 0 ? this.data.people : this.data.people.filter((person) => person === patientId)
  }

  // values of one person per time step of `step` minutes over all data: mean heart rate, sum of steps
  series(attribute, person, step) {
    const key = `${attribute} ${person} ${step}`
    if (!this.cache.has(key)) {
      const minutes = this.data.values[attribute][this.data.people.indexOf(person)]
      const values = new Float64Array(Math.ceil(minutes.length / step))
      for (let bucket = 0; bucket < values.length; bucket++) {
        let sum = 0
        let count = 0
        for (let m = bucket * step; m < Math.min((bucket + 1) * step, minutes.length); m++) {
          if (!Number.isNaN(minutes[m])) {
            sum += minutes[m]
            count++
          }
        }
        // a time step without any value is a gap, for steps as for the heart rate
        values[bucket] = count ? (attribute === 'heartrate' ? sum / count : sum) : NaN
      }
      this.cache.set(key, values)
    }
    return this.cache.get(key)
  }

  // time of time step `bucket` of a series
  stampOf(bucket, step) {
    return this.data.start + bucket * step * MINUTE
  }

  dataYear() {
    return new Date(this.data.start).getUTCFullYear()
  }

  // windows of `length` time steps, every `window` steps, per person, like the backend's preprocessors;
  // a person with fewer time steps than one window has is left out, as there
  windows(attribute, people, step, length, window) {
    const result = []
    let row = 0
    for (const person of people) {
      const values = this.series(attribute, person, step)
      const n = values.length
      const count = n >= length ? Math.floor((n - length) / window) + 1 : 0
      if (count > 0) {
        result.push({ person, values, count, firstRow: row })
      }
      row += n
    }
    return result
  }

  patients() {
    return { patients: [...this.data.people] }
  }

  patient(patientId) {
    if (!this.data.people.includes(patientId)) {
      return { available_months: [] }
    }
    const months = new Set()
    for (let day = this.data.start; day < this.data.start + this.data.minutes * MINUTE; day += DAY) {
      months.add(new Date(day).getUTCMonth() + 1)
    }
    return { available_months: [...months].sort((a, b) => a - b) }
  }

  // smallest and largest value of everyone at this granularity, for a color scale shared by all people
  valueRange(attribute, step) {
    let low = Infinity
    let high = -Infinity
    for (const person of this.data.people) {
      for (const value of this.series(attribute, person, step)) {
        if (!Number.isNaN(value)) {
          low = Math.min(low, value)
          high = Math.max(high, value)
        }
      }
    }
    return [low, high]
  }

  weatherAt(millis) {
    const hour = Math.round((millis - this.data.weather.start) / (60 * MINUTE))
    return hour >= 0 && hour < this.data.weather.hours ? this.data.weather.icons[hour] : null
  }

  pixelChart(patientId, { attribute, granularity, month }, starts) {
    const step = STEP_MINUTES[granularity]
    const values = this.series(attribute, patientId, step)
    const cell = (bucket) =>
      bucket >= 0 && bucket < values.length && !Number.isNaN(values[bucket]) ? roundHalfEven(values[bucket]) : 'null'
    const rows = []

    let grid
    let weatherIcons = []
    let yText
    let xText
    let rowStarts
    if (granularity !== 'D') {
      const year = this.dataYear()
      const days = daysInMonth(year, month)
      const slots = (24 * 60) / step
      const first = (monthStart(year, month) - this.data.start) / (step * MINUTE)
      grid = []
      for (let day = 0; day < days; day++) {
        const row = []
        for (let slot = 0; slot < slots; slot++) {
          const bucket = first + day * slots + slot
          const value = cell(bucket)
          row.push(value)
          rows.push({ stamp: this.stampOf(bucket, step), value, x: slot + 1, y: day + 1 })
        }
        grid.push(row)
      }
      yText = grid.map((_, day) => {
        const stamp = monthStart(year, month) + day * DAY
        return `${WEEKDAYS[weekday(stamp)]} the ${day + 1}.`
      })
      xText = Array.from({ length: 24 }, (_, hour) => String(hour))
      weatherIcons = grid.map((_, day) => this.weatherAt(monthStart(year, month) + day * DAY + 12 * 60 * MINUTE))
      rowStarts = grid.map((_, day) => formatStamp(monthStart(year, month) + day * DAY))
    } else {
      // all weeks of the person, Monday to Sunday, in their order, also across the turn of a year
      const weeks = new Map()
      for (let bucket = 0; bucket < values.length; bucket++) {
        const stamp = this.stampOf(bucket, step)
        const monday = stamp - weekday(stamp) * DAY
        if (!weeks.has(monday)) {
          weeks.set(monday, [])
        }
        const row = { stamp, value: cell(bucket), x: weekday(stamp), y: weeks.size }
        rows.push(row)
        weeks.get(monday).push(row)
      }
      const mondays = [...weeks.keys()]
      grid = mondays.map((monday) => weeks.get(monday).map((row) => row.value))
      grid[0] = [...Array(7 - grid[0].length).fill('null'), ...grid[0]]
      const last = grid.length - 1
      grid[last] = [...grid[last], ...Array(7 - grid[last].length).fill('null')]
      yText = mondays.map((monday) => `Week ${isoWeek(monday)}`)
      xText = [...WEEKDAYS]
      rowStarts = mondays.map((monday) => formatStamp(monday))
    }

    let selected = 'null'
    if (starts && starts.length) {
      const wanted = new Set(starts)
      const hits = rows.filter((row) => wanted.has(formatStamp(row.stamp)))
      selected = { first_x: hits.map((row) => row.x), first_y: hits.map((row) => row.y) }
    }

    return {
      status: 'success',
      weather_icons: weatherIcons,
      x_text: xText,
      y_text: yText,
      not_selected: { values: grid },
      selected_x_y: selected,
      row_starts: rowStarts,
      step_minutes: step,
      value_range: this.valueRange(attribute, step),
    }
  }

  // the sequences of a Pattern Explorer request as the backend's SOMPreprocessor makes them: without gaps,
  // rounded, normalized over the whole matrix. Each is kept as person and first time step; vectorOf(i, into)
  // writes the normalized values of sequence i.
  sequences(patientId, { attribute, granularity, seqLen: length, windowSize: window, norm }) {
    const step = STEP_MINUTES[granularity]
    const owners = this.windows(attribute, this.peopleOf(patientId), step, length, window)
    const rounded = new Map(owners.map(({ person, values }) => [person, Int32Array.from(values, roundHalfEven)]))
    const complete = (values, first) => {
      for (let j = 0; j < length; j++) {
        if (Number.isNaN(values[first + j])) return false
      }
      return true
    }
    let count = 0
    for (const { values, count: windows } of owners) {
      for (let k = 0; k < windows; k++) {
        if (complete(values, k * window)) count++
      }
    }
    const sequencePerson = new Int32Array(count)
    const sequenceStart = new Int32Array(count)
    const windowsOfPerson = {}
    let low = Infinity
    let high = -Infinity
    let next = 0
    for (const { person, values, count: windows } of owners) {
      // the sequences of the person without gaps, the ones the SOM sees
      windowsOfPerson[person] = 0
      const own = rounded.get(person)
      for (let k = 0; k < windows; k++) {
        const first = k * window
        if (complete(values, first)) {
          windowsOfPerson[person]++
          sequencePerson[next] = person
          sequenceStart[next++] = first
          for (let j = 0; j < length; j++) {
            low = Math.min(low, own[first + j])
            high = Math.max(high, own[first + j])
          }
        }
      }
    }
    const valueAt = (i, j) => rounded.get(sequencePerson[i])[sequenceStart[i] + j]

    // the values are whole numbers, so a table maps each one to its normalized value
    let normalize
    let normValues
    if (norm === 'min_max') {
      normValues = [low, high]
      normalize = (value) => (value - low) / (high - low)
    } else if (norm === 'z_score') {
      let total = 0
      for (let i = 0; i < count; i++) {
        for (let j = 0; j < length; j++) {
          total += valueAt(i, j)
        }
      }
      const mean = total / (count * length)
      const squared = (index) => (valueAt(Math.floor(index / length), index % length) - mean) ** 2
      const std = Math.sqrt(pairwiseSumOf(squared, 0, count * length) / (count * length))
      normValues = [mean, std]
      normalize = (value) => (value - mean) / std
    } else {
      throw new DemoError(400, 'choose min_max or z_score as normalization')
    }
    const table = Float64Array.from({ length: high - low + 1 }, (_, v) => normalize(low + v))
    const vectorOf = (i, into) => {
      const own = rounded.get(sequencePerson[i])
      for (let j = 0; j < length; j++) {
        into[j] = table[own[sequenceStart[i] + j] - low]
      }
      return into
    }
    return { count, sequencePerson, sequenceStart, windowsOfPerson, valueAt, low, table, normValues, vectorOf }
  }

  // `start` replaces the SOM's initial weights and the order of the sequences, e.g. by the backend's in a test
  patternExplorer(patientId, query, start = {}) {
    const began = Date.now()
    const { granularity, seqLen: length, windowSize: window, somShape, iterations } = query
    const step = STEP_MINUTES[granularity]
    const { count, sequencePerson, sequenceStart, windowsOfPerson, valueAt, low, table, normValues, vectorOf } =
      this.sequences(patientId, query)

    const weights = trainSom(count, length, somShape, somShape, iterations, vectorOf, start)

    // the sequences of every cell; cells in the order of their first sequence, as in the backend
    const cells = new Map()
    const x = new Float64Array(length)
    for (let i = 0; i < count; i++) {
      const cell = closestCell(weights, somShape * somShape, vectorOf(i, x), length)
      if (!cells.has(cell)) {
        cells.set(cell, [])
      }
      cells.get(cell).push(i)
    }

    const message = []
    const contextInfo = []
    const ratios = []
    const starts = {}
    const partsAnywhere = new Set()
    const histogram = new Int32Array(table.length)
    for (const [cell, members] of cells) {
      const row = Math.floor(cell / somShape)
      const column = cell % somShape
      const n = members.length

      // per step of the sequence: minimum, mean, maximum and quartiles of the normalized values
      const minimum = []
      const mean = []
      const maximum = []
      const lowerQuartile = []
      const upperQuartile = []
      for (let j = 0; j < length; j++) {
        histogram.fill(0)
        let sum = 0
        for (const i of members) {
          const value = valueAt(i, j) - low
          histogram[value]++
          sum += table[value]
        }
        // the k-th smallest value, from the counts of the values
        const nth = (k) => {
          let seen = 0
          for (let v = 0; v < histogram.length; v++) {
            seen += histogram[v]
            if (seen > k) return table[v]
          }
          return table[histogram.length - 1]
        }
        minimum.push(nth(0))
        mean.push(sum / n)
        maximum.push(nth(n - 1))
        lowerQuartile.push(percentile(nth, n, 25))
        upperQuartile.push(percentile(nth, n, 75))
      }
      message.push([[row, column], minimum, mean, maximum, n, lowerQuartile, upperQuartile])

      if (granularity !== 'D') {
        // share of the sequences that start in each part of the day
        const counts = {}
        for (const i of members) {
          const part = partOfDay(this.stampOf(sequenceStart[i], step))
          counts[part] = (counts[part] || 0) + 1
        }
        for (const part of Object.keys(counts)) {
          counts[part] = round2(counts[part] / n)
          partsAnywhere.add(part)
        }
        contextInfo.push({ ...counts, position: `${row}, ${column}` })
      } else {
        // share of all days of the sequences that fall on each weekday
        const counts = Array(7).fill(0)
        for (const i of members) {
          for (let j = 0; j < length; j++) {
            counts[weekday(this.stampOf(sequenceStart[i] + j, step))]++
          }
        }
        const total = n * length
        contextInfo.push({
          ...Object.fromEntries(WEEKDAYS.map((day, d) => [day, round2(counts[d] / total)])),
          position: `${row}, ${column}`,
        })
      }

      const perPerson = new Map()
      for (const i of members) {
        if (!perPerson.has(sequencePerson[i])) {
          perPerson.set(sequencePerson[i], [])
        }
        perPerson.get(sequencePerson[i]).push(sequenceStart[i])
      }

      if (patientId === 0) {
        // the three people with the largest share of their sequences in this cell; ties keep their order
        const top = [...perPerson]
          .map(([person, firsts]) => ({ seq_dist: firsts.length / windowsOfPerson[person], id: person }))
          .sort((a, b) => b.seq_dist - a.seq_dist)
          .slice(0, 3)
        ratios.push({
          ...Object.fromEntries(
            top.map((entry, k) => [`patient_${k + 1}`, { seq_dist: round2(entry.seq_dist), id: entry.id }]),
          ),
          position: `(${row}, ${column})`,
        })
      }

      // where the sequences start, per person, as ranges of time steps
      starts[`(${row}, ${column})`] = Object.fromEntries(
        [...perPerson].map(([person, firsts]) => [String(person), ranges(firsts, window)]),
      )
    }

    if (granularity !== 'D') {
      // a part of the day without sequences in one cell but with some in another gets 0 there
      for (const info of contextInfo) {
        for (const part of PARTS_OF_DAY) {
          if (partsAnywhere.has(part) && !(part in info)) {
            info[part] = 0
          }
        }
      }
    }

    return {
      patients_seq_ratio_list: ratios,
      'time needed': (Date.now() - began) / 1000,
      norm_values: normValues,
      message,
      context_info: contextInfo,
      sequence_starts: { origin: formatStamp(this.data.start), step_minutes: step, window, cells: starts },
    }
  }

  // `start` ({ patient_id, time_stamp }) is where the selected sequence starts; it comes first, as the input
  similarPatterns(patientId, { attribute, granularity, seqLen: length, windowSize: window, showTop }, pattern, start) {
    const began = Date.now()
    if (
      !Array.isArray(pattern) ||
      pattern.length !== length ||
      !pattern.every((value) => typeof value === 'number' && Number.isFinite(value))
    ) {
      throw new DemoError(400, 'the pattern needs a value for every step of the sequence')
    }
    const step = STEP_MINUTES[granularity]

    // Euclidean distance of every sequence to the pattern; NaN for sequences with gaps, which come last
    const candidates = []
    for (const { person, values, count, firstRow } of this.windows(
      attribute,
      this.peopleOf(patientId),
      step,
      length,
      window,
    )) {
      for (let k = 0; k < count; k++) {
        const first = k * window
        let sum = 0
        for (let j = 0; j < length; j++) {
          const difference = pattern[j] - values[first + j]
          sum += difference * difference
        }
        candidates.push({ person, values, first, row: firstRow + first, distance: Math.sqrt(sum) })
      }
    }
    candidates.sort((a, b) => {
      if (Number.isNaN(a.distance)) return Number.isNaN(b.distance) ? 0 : 1
      if (Number.isNaN(b.distance)) return -1
      return a.distance - b.distance
    })
    if (start != null) {
      if (!Number.isInteger(start.patient_id) || typeof start.time_stamp !== 'string') {
        throw new DemoError(400, 'start needs "patient_id" and "time_stamp"')
      }
      const own = candidates.findIndex(
        (c) => c.person === start.patient_id && formatStamp(this.stampOf(c.first, step)) === start.time_stamp,
      )
      if (own > 0) {
        candidates.unshift(...candidates.splice(own, 1))
      }
    }
    const top = candidates.slice(0, showTop)

    const results = top.map(({ person, values, first, row, distance }) => {
      const stamp = this.stampOf(first, step)
      let completeData
      let patternStart
      let patternEnd
      if (granularity !== 'D') {
        // the whole day of the sequence
        const perDay = (24 * 60) / step
        const dayStart = Math.floor(first / perDay) * perDay
        completeData = Array.from(values.subarray(dayStart, dayStart + perDay), json)
        const date = new Date(stamp)
        patternStart = (date.getUTCHours() * 60) / step + date.getUTCMinutes() / step
        patternEnd = Math.min(patternStart + length, perDay) - 1
      } else {
        // the whole week of the sequence, Monday to Sunday, as far as there is data
        const monday = first - weekday(stamp)
        completeData = []
        for (let bucket = Math.max(monday, 0); bucket < Math.min(monday + 7, values.length); bucket++) {
          completeData.push(json(values[bucket]))
        }
        patternStart = weekday(stamp)
        patternEnd = Math.min(patternStart + length - 1, 6)
      }
      return {
        patient_id: person,
        time_stamp: formatStamp(stamp),
        values: json(values[first]),
        id: row,
        distance: json(distance),
        // the values of the sequence itself, which may reach into the next day or week, unlike complete_data
        sequence: Array.from(values.subarray(first, first + length), json),
        complete_data: completeData,
        pattern_start: patternStart,
        pattern_end: patternEnd,
        weekday: weekday(stamp),
      }
    })

    const parts = Object.fromEntries(PARTS_OF_DAY.map((part) => [part, 0]))
    const days = Object.fromEntries(WEEKDAYS.map((day) => [day, 0]))
    for (const result of results) {
      const stamp = Date.parse(result.time_stamp.replace(' ', 'T') + 'Z')
      parts[partOfDay(stamp)] += 1
      days[WEEKDAYS[weekday(stamp)]] += 1
    }
    for (const part of PARTS_OF_DAY) {
      parts[part] /= results.length
    }
    for (const day of WEEKDAYS) {
      days[day] /= results.length
    }

    return {
      status: 'success',
      time_dif: (Date.now() - began) / 1000,
      message: results,
      context_info: [parts],
      week_day_info: [days],
    }
  }
}

// NumPy's pairwise summation over values given by a function of their index, without storing them
function pairwiseSumOf(valueAt, start, length) {
  if (length <= 128) {
    const values = new Float64Array(length)
    for (let i = 0; i < length; i++) {
      values[i] = valueAt(start + i)
    }
    return pairwiseSum(values)
  }
  let half = Math.floor(length / 2)
  half -= half % 8
  return pairwiseSumOf(valueAt, start, half) + pairwiseSumOf(valueAt, start + half, length - half)
}

export class DemoError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}
