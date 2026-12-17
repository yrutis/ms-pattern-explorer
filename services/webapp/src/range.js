// start, start + step, ... up to end (excluded), like Python's range
export function range(start, end, step = 1) {
  return Array.from({ length: Math.max(0, Math.ceil((end - start) / step)) }, (_, i) => start + i * step)
}
