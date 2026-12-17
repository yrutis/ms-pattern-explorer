// Reads the synthetic data of the demo, written by the backend's src/mock/demo_data.py (format described there).

import { parseStamp } from './time.js'

const MAGIC = 'MSPE'

// the gzip-compressed demo file as it comes from the server, or already unpacked by it
export async function unpack(buffer) {
  const bytes = new Uint8Array(buffer)
  if (bytes[0] !== 0x1f || bytes[1] !== 0x8b) {
    return buffer
  }
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
  return new Response(stream).arrayBuffer()
}

// the unpacked demo file as minute values per person (NaN where the device was not worn) and hourly weather icons
export function decode(buffer) {
  const bytes = new Uint8Array(buffer)
  if (String.fromCharCode(...bytes.subarray(0, 4)) !== MAGIC) {
    throw new Error('not a demo data file')
  }
  const headerLength = new DataView(buffer).getUint32(4, true)
  const header = JSON.parse(new TextDecoder().decode(bytes.subarray(8, 8 + headerLength)))
  if (header.version !== 1) {
    throw new Error(`unknown version ${header.version} of the demo data`)
  }

  let offset = 8 + headerLength
  const read = (length) => {
    const part = bytes.subarray(offset, offset + length)
    offset += length
    return part
  }
  const measurement = () =>
    header.people.map(() => Float64Array.from(read(header.minutes), (v) => (v === header.missing ? NaN : v)))

  const heartrate = measurement()
  const steps = measurement()
  const icons = read(header.weather.hours)
  return {
    start: parseStamp(header.start),
    minutes: header.minutes,
    people: header.people,
    values: { heartrate, steps },
    weather: {
      start: parseStamp(header.weather.start),
      hours: header.weather.hours,
      // icon code of every hour, or null
      icons: Array.from(icons, (i) => (i === header.missing ? null : header.weather.icons[i])),
    },
  }
}
