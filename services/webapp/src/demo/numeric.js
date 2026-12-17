// Number helpers that behave like the NumPy functions the backend uses, so that the demo shows the same numbers.

// np.round: halves go to the even neighbor (Math.round takes them up)
export function roundHalfEven(x) {
  const rounded = Math.round(x)
  return Math.abs(x - Math.trunc(x)) === 0.5 && rounded % 2 !== 0 ? rounded - 1 : rounded
}

// np.round(x, 2) and pandas' round(2): scale, round half to even, scale back
export function round2(x) {
  return roundHalfEven(x * 100) / 100
}

// NumPy's linear interpolation between a and b, which computes from the nearer end
export function lerp(a, b, t) {
  return t >= 0.5 ? b - (b - a) * (1 - t) : a + (b - a) * t
}

// np.percentile with the default linear interpolation; nth(k) is the k-th smallest of `count` values
export function percentile(nth, count, q) {
  const index = (q / 100) * (count - 1)
  const lower = Math.floor(index)
  return lerp(nth(lower), nth(Math.min(lower + 1, count - 1)), index - lower)
}

// NumPy's pairwise summation, used by np.sum and np.mean over contiguous data
export function pairwiseSum(values, start = 0, length = values.length - start) {
  if (length < 8) {
    let sum = 0
    for (let i = 0; i < length; i++) {
      sum += values[start + i]
    }
    return sum
  }
  if (length <= 128) {
    const r = [0, 1, 2, 3, 4, 5, 6, 7].map((j) => values[start + j])
    let i = 8
    for (; i < length - (length % 8); i += 8) {
      for (let j = 0; j < 8; j++) {
        r[j] += values[start + i + j]
      }
    }
    let sum = r[0] + r[1] + (r[2] + r[3]) + (r[4] + r[5] + (r[6] + r[7]))
    for (; i < length; i++) {
      sum += values[start + i]
    }
    return sum
  }
  let half = Math.floor(length / 2)
  half -= half % 8
  return pairwiseSum(values, start, half) + pairwiseSum(values, start + half, length - half)
}

// small deterministic random numbers (mulberry32), for the order in which the SOM sees the sequences
export function randomNumbers(seed) {
  let state = seed >>> 0
  return () => {
    state = (state + 0x6d2b79f5) >>> 0
    let t = state
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// a random order of 0 .. n - 1 (Fisher-Yates)
export function permutation(n, seed) {
  const random = randomNumbers(seed)
  const order = new Int32Array(n)
  for (let i = 0; i < n; i++) {
    order[i] = i
  }
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1))
    const swap = order[i]
    order[i] = order[j]
    order[j] = swap
  }
  return order
}
