import { readFileSync } from 'node:fs'

const file = new URL('../../scripts/benchmark/results/linux-x86_64.json', import.meta.url)

export interface Measured {
  /** Median, or the only value */
  value: number
  /** Slowest and fastest run */
  min?: number
  max?: number
  /** The load generator had no CPU left, so the real value may be higher */
  atLeast?: boolean
  /** Used share of the server's CPUs, 0 to 100 */
  cpuPercent?: number
  /** Microseconds of CPU time per request */
  cpuTime?: number
}

export interface Server {
  id: string
  name: string
  version: string
  small: Measured
  medium?: Measured
  gzip?: Measured
  /** Microseconds of CPU time per request for the small page */
  cpu: Measured
  /** Peak; `min` is the idle value */
  memory: Measured
  image: Measured
}

declare const data: Server[]
export { data }

interface Cell {
  rps: { median: number; min: number; max: number }
  loadGeneratorSaturated: boolean
  /** Share of the server's CPUs, 0 to 100 */
  serverCpuPercent: number
}

interface Result {
  name: string
  version: string
  compressedBytes: number
  scenarios: { small: Cell; medium: Cell; gzip?: Cell | null }
  memory: { idleAnonBytes: number; peakAnonBytes: number }
}

function cell(c: Cell | null | undefined, cpus: number): Measured | undefined {
  if (!c) return undefined
  return {
    value: c.rps.median,
    min: c.rps.min,
    max: c.rps.max,
    atLeast: c.loadGeneratorSaturated,
    cpuPercent: c.serverCpuPercent,
    cpuTime: ((c.serverCpuPercent / 100) * cpus * 1e6) / c.rps.median,
  }
}

/** The few numbers the home page shows, out of the full benchmark result */
export default {
  watch: ['../../scripts/benchmark/results/linux-x86_64.json'],
  load(): Server[] {
    const { servers, environment } = JSON.parse(readFileSync(file, 'utf8')) as {
      servers: Record<string, Result>
      environment: { serverCpus: string }
    }
    const cpus = environment.serverCpus.split(',').length
    // The second run of SWS v3, with its default headers, is only in the result file
    const compared = Object.entries(servers).filter(([id]) => id !== 'sws-v3-defaults')
    return compared.map(([id, s]) => {
      const small = cell(s.scenarios.small, cpus)!
      return {
        id,
        name: s.name,
        version: /\d+\.\d+(\.\d+)?(-[\w.]+)?/.exec(s.version)?.[0] ?? s.version,
        small,
        medium: cell(s.scenarios.medium, cpus),
        gzip: cell(s.scenarios.gzip, cpus),
        cpu: { value: small.cpuTime!, cpuPercent: small.cpuPercent },
        memory: { value: s.memory.peakAnonBytes / 2 ** 20, min: s.memory.idleAnonBytes / 2 ** 20 },
        image: { value: s.compressedBytes / 1e6 },
      }
    })
  },
}
