// The self-organizing map of the backend (MiniSom with the settings of TrainSom), for the demo in the browser.
//
// The same procedure as MiniSom: weights start on the plane of the first two principal components, then the
// SOM sees the sequences one after another in a shuffled order, with a Gaussian neighborhood (sigma 1) and an
// asymptotic decay of learning rate and sigma. The shuffle uses another random generator than NumPy, and the
// sign of a principal component is a convention, so a map can come out mirrored or ordered a little differently
// than in the backend.

import { permutation } from './numeric.js'

const SIGMA = 1
const LEARNING_RATE = 0.5
const SHUFFLE_SEED = 0

// eigenvalues and eigenvectors (as columns, vectors[row * n + col]) of a symmetric matrix, by Jacobi rotations
function symmetricEigen(matrix, n) {
  const a = Float64Array.from(matrix)
  const vectors = new Float64Array(n * n)
  for (let i = 0; i < n; i++) {
    vectors[i * n + i] = 1
  }
  for (let sweep = 0; sweep < 100; sweep++) {
    let off = 0
    for (let p = 0; p < n; p++) {
      for (let q = p + 1; q < n; q++) {
        off += a[p * n + q] ** 2
      }
    }
    if (off < 1e-30) {
      break
    }
    for (let p = 0; p < n; p++) {
      for (let q = p + 1; q < n; q++) {
        const apq = a[p * n + q]
        if (Math.abs(apq) < 1e-300) {
          continue
        }
        const theta = (a[q * n + q] - a[p * n + p]) / (2 * apq)
        const t = Math.sign(theta || 1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1))
        const c = 1 / Math.sqrt(t * t + 1)
        const s = t * c
        for (let k = 0; k < n; k++) {
          const akp = a[k * n + p]
          const akq = a[k * n + q]
          a[k * n + p] = c * akp - s * akq
          a[k * n + q] = s * akp + c * akq
        }
        for (let k = 0; k < n; k++) {
          const apk = a[p * n + k]
          const aqk = a[q * n + k]
          a[p * n + k] = c * apk - s * aqk
          a[q * n + k] = s * apk + c * aqk
        }
        for (let k = 0; k < n; k++) {
          const vkp = vectors[k * n + p]
          const vkq = vectors[k * n + q]
          vectors[k * n + p] = c * vkp - s * vkq
          vectors[k * n + q] = s * vkp + c * vkq
        }
      }
    }
  }
  return { values: Array.from({ length: n }, (_, i) => a[i * n + i]), vectors }
}

// MiniSom's pca_weights_init: the cells span the plane of the two largest principal components around the mean.
// vectorOf(i, into) writes sequence i into `into`.
export function pcaWeights(count, length, rows, columns, vectorOf) {
  const x = new Float64Array(length)
  const mean = new Float64Array(length)
  for (let i = 0; i < count; i++) {
    vectorOf(i, x)
    for (let k = 0; k < length; k++) {
      mean[k] += x[k]
    }
  }
  for (let k = 0; k < length; k++) {
    mean[k] /= count
  }
  const covariance = new Float64Array(length * length)
  for (let i = 0; i < count; i++) {
    vectorOf(i, x)
    for (let k = 0; k < length; k++) {
      x[k] -= mean[k]
    }
    for (let k = 0; k < length; k++) {
      for (let l = k; l < length; l++) {
        covariance[k * length + l] += x[k] * x[l]
      }
    }
  }
  for (let k = 0; k < length; k++) {
    for (let l = k; l < length; l++) {
      covariance[k * length + l] /= count - 1
      covariance[l * length + k] = covariance[k * length + l]
    }
  }

  const { values, vectors } = symmetricEigen(covariance, length)
  const order = values.map((value, index) => [value, index]).sort((a, b) => b[0] - a[0])
  const component = (rank) => {
    const column = order[rank][1]
    const vector = Array.from({ length }, (_, k) => vectors[k * length + column])
    // a fixed sign: the entry of the largest size is positive
    const largest = vector.reduce((best, value) => (Math.abs(value) > Math.abs(best) ? value : best), 0)
    return largest < 0 ? vector.map((value) => -value) : vector
  }
  const first = component(0)
  const second = component(1)

  const weights = new Float64Array(rows * columns * length)
  const steps = (n) => Array.from({ length: n }, (_, i) => (n === 1 ? -1 : -1 + (2 * i) / (n - 1)))
  steps(rows).forEach((c1, i) => {
    steps(columns).forEach((c2, j) => {
      for (let k = 0; k < length; k++) {
        weights[(i * columns + j) * length + k] = mean[k] + c1 * first[k] + c2 * second[k]
      }
    })
  })
  return weights
}

// index (row * columns + column) of the cell closest to the sequence x
export function closestCell(weights, cells, x, length) {
  let best = 0
  let bestDistance = Infinity
  for (let cell = 0; cell < cells; cell++) {
    let distance = 0
    for (let k = 0; k < length; k++) {
      const d = x[k] - weights[cell * length + k]
      distance += d * d
    }
    if (distance < bestDistance) {
      bestDistance = distance
      best = cell
    }
  }
  return best
}

// MiniSom's train_batch: `iterations` updates with the sequences in the given order, one after another
export function train(weights, order, length, rows, columns, iterations, vectorOf) {
  const cells = rows * columns
  const x = new Float64Array(length)
  for (let t = 0; t < iterations; t++) {
    vectorOf(order[t % order.length], x)
    const winner = closestCell(weights, cells, x, length)
    const winnerRow = Math.floor(winner / columns)
    const winnerColumn = winner % columns
    // asymptotic decay of learning rate and sigma
    const decay = 1 + t / (iterations / 2)
    const eta = LEARNING_RATE / decay
    const sigma = SIGMA / decay
    const d = 2 * sigma * sigma
    for (let i = 0; i < rows; i++) {
      const gi = Math.exp(-((i - winnerRow) ** 2) / d)
      for (let j = 0; j < columns; j++) {
        const g = gi * Math.exp(-((j - winnerColumn) ** 2) / d) * eta
        const base = (i * columns + j) * length
        for (let k = 0; k < length; k++) {
          weights[base + k] += g * (x[k] - weights[base + k])
        }
      }
    }
  }
  return weights
}

// trains a SOM of rows x columns on `count` sequences of `length` values; vectorOf(i, into) writes sequence i.
// `start` replaces the initial weights and the order, e.g. by those of the backend in a test.
export function trainSom(count, length, rows, columns, iterations, vectorOf, start = {}) {
  const order = start.order || permutation(count, SHUFFLE_SEED)
  const weights = start.weights ? Float64Array.from(start.weights) : pcaWeights(count, length, rows, columns, vectorOf)
  return train(weights, order, length, rows, columns, iterations, vectorOf)
}
