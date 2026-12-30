<script setup lang="ts">
import { computed } from 'vue'
import { data as servers, type Measured, type Server } from '../benchmark.data'
import HomeIcon, { type IconName } from './HomeIcon.vue'
import { useTabs } from '../composables/tabs'

type Metric = 'small' | 'medium' | 'gzip' | 'cpu' | 'memory' | 'image'

interface View {
  metric: Metric
  tab: string
  /** Column title in the table */
  column: string
  icon: IconName
  /** What the bars show */
  title: string
  lowerIsBetter?: boolean
  digits: number
  note: string
}

const VIEWS: View[] = [
  {
    metric: 'small',
    tab: '1 KB page',
    column: '1 KB page, req/s',
    icon: 'log',
    title: 'Requests per second for a 1 KB HTML page',
    digits: 0,
    note: 'SWS comes after lighttpd and nginx here. SWS v2 and OpenLiteSpeed are within 10% of it, and Ferron, Apache and Caddy follow. With the headers that SWS v3 adds by default it answers about 15% fewer of these small requests.',
  },
  {
    metric: 'medium',
    tab: '100 KB file',
    column: '100 KB file, req/s',
    icon: 'code',
    title: 'Requests per second for a 100 KB script',
    digits: 0,
    note: 'SWS copies a file through its own memory, while nginx and lighttpd let the system send it, which costs less. SWS v3 is still about 25% faster than v2. With the servers marked ≥ the load generator was at its limit, so they may be faster than shown.',
  },
  {
    metric: 'gzip',
    tab: 'Gzip on the fly',
    column: 'Gzip, req/s',
    icon: 'compress',
    title: 'Requests per second for the same script, gzipped each time',
    digits: 0,
    note: 'Caddy is ahead because its gzip library is faster, not because of a cache. If you put .br or .gz files next to the originals, SWS sends those and skips this work. OpenLiteSpeed stores the compressed copy and darkhttpd has no compression, so both are missing.',
  },
  {
    metric: 'cpu',
    tab: 'CPU',
    column: 'CPU, 1 KB page',
    icon: 'cpu',
    title: 'CPU time in microseconds for one request of the 1 KB page',
    lowerIsBetter: true,
    digits: 0,
    note: 'How much work one request costs, and in small print how much of its two CPU threads the server used at full speed. darkhttpd has a single thread, so it cannot go over 50%. For the 100 KB file it is 88 µs with SWS v3, 43 µs with nginx and 300 µs with Caddy.',
  },
  {
    metric: 'memory',
    tab: 'Memory',
    column: 'Memory idle / peak, MiB',
    icon: 'memory',
    title: 'Memory in MiB, idle / peak while sending the 1 KB page',
    lowerIsBetter: true,
    digits: 1,
    note: 'Memory of the server processes, without the file cache of the system. The bar shows the peak, the thin line how much was added under load.',
  },
  {
    metric: 'image',
    tab: 'Image size',
    column: 'Image, MB',
    icon: 'download',
    title: 'Download size of the Docker image in MB',
    lowerIsBetter: true,
    digits: 1,
    note: 'Default images for x86_64. Those of nginx and Apache are based on Debian, their Alpine versions are smaller. lighttpd and darkhttpd have no official image, so they are Alpine packages.',
  },
]

/** What a server keeps between requests, seen in its system calls */
const cacheOf = (server: Server) => (server.id === 'lighttpd' ? 'keeps the file open' : 'none')

const { active, onKeydown } = useTabs(VIEWS.length)
const view = computed(() => VIEWS[active.value])

interface Row extends Measured {
  server: Server
}

const rows = computed<Row[]>(() => {
  const { metric, lowerIsBetter } = view.value
  return servers
    .flatMap((server) => (server[metric] ? [{ server, ...server[metric] }] : []))
    .sort((a, b) => (lowerIsBetter ? a.value - b.value : b.value - a.value))
})

// The longest bar takes the whole width
const scale = computed(() => Math.max(...rows.value.map((r) => r.value)))

function format(measured: Measured | undefined, { metric, digits }: View) {
  if (!measured) return 'not measured'
  const text = (n: number) =>
    n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
  if (metric === 'memory' && measured.min) return `${text(measured.min)} / ${text(measured.value)}`
  if (metric === 'cpu') return `${text(measured.value)} µs`
  return measured.atLeast ? `≥ ${text(measured.value)}` : text(measured.value)
}

/** Slowest and fastest run */
function runs({ min, max }: Measured) {
  if (min === undefined || max === undefined) return ''
  return `${Math.round(min).toLocaleString('en-US')} to ${Math.round(max).toLocaleString('en-US')}`
}

/** CPU load of the server, and the CPU time of one request if the bars do not show it */
function cpuText({ cpuPercent, cpuTime }: Measured) {
  if (cpuPercent === undefined) return ''
  if (cpuTime === undefined) return `${cpuPercent}% CPU`
  const time = cpuTime < 1000 ? `${cpuTime.toFixed(0)} µs` : `${(cpuTime / 1000).toFixed(1)} ms`
  return `${cpuPercent}% CPU, ${time} each`
}
</script>

<template>
  <div class="sws-bench" data-reveal>
    <div class="sws-bench-tabs" role="tablist" aria-label="What was measured" @keydown="onKeydown">
      <button
        v-for="(v, i) in VIEWS"
        :id="`bench-tab-${i}`"
        :key="v.metric"
        type="button"
        role="tab"
        :aria-selected="active === i"
        aria-controls="bench-panel"
        :tabindex="active === i ? 0 : -1"
        @click="active = i"
      ><HomeIcon :name="v.icon" />{{ v.tab }}</button>
    </div>

    <div id="bench-panel" role="tabpanel" :aria-labelledby="`bench-tab-${active}`">
      <h3>{{ view.title }} <small>{{ view.lowerIsBetter ? 'less is better' : 'more is better' }}</small></h3>

      <TransitionGroup tag="ol" name="sws-bench" class="sws-bench-rows" :class="{ 'has-cpu': rows[0].cpuPercent !== undefined }">
        <li
          v-for="r in rows"
          :key="r.server.id"
          :class="{ 'is-sws': r.server.id === 'sws-v3' }"
          :style="{ '--value': r.value / scale, '--min': (r.min ?? 0) / scale }"
        >
          <span class="sws-bench-name">{{ r.server.name }}</span>
          <span class="sws-bench-track" aria-hidden="true">
            <span class="sws-bench-bar"></span>
            <span v-if="view.metric === 'memory'" class="sws-bench-range"></span>
          </span>
          <span class="sws-bench-value">{{ format(r, view) }}</span>
          <span v-if="r.cpuPercent !== undefined" class="sws-bench-cpu">{{ cpuText(r) }}</span>
        </li>
      </TransitionGroup>

      <div class="sws-bench-text">
        <p class="sws-bench-note">{{ view.note }}</p>
        <p class="sws-bench-cache">
          <strong>No file cache in these tests.</strong>
          SWS has an optional memory cache, but it was off. Like the others, SWS opens the file again for every request.
          Only lighttpd is a mix: it holds no copy of the file, but keeps it open and just checks if it has changed.
        </p>
      </div>
    </div>
  </div>

  <details class="sws-bench-more">
    <summary>How we measured, and all numbers</summary>
    <div class="sws-bench-method">
      <p>
        Measured on 30 December 2026 on an Intel Core i7-6500U (2 cores, 4 threads) with Linux 7.1 and Docker 29.6.
        The server had one core and two workers, the load generator wrk had the other core and 128 connections.
        HTTP/1.1 without TLS, 5 seconds per run.
      </p>
      <p>
        All servers had the same settings as far as they allow it: two workers, access log off, gzip level 4, and response
        headers of about the same size. For that SWS ran without the security and Cache-Control headers it sends by default.
        The caches of OpenLiteSpeed and lighttpd were turned off, and the system keeps the files in RAM for every server
        alike. Two things could not be made equal: darkhttpd has a single thread, and lighttpd keeps files open.
        Under this load Apache closed a connection early about once per 100 requests.
      </p>
      <p>
        The bars show the median of 5 to 7 runs. The table also has the slowest and the fastest run.
        CPU and memory are those of the server's container, without other programs. The machine
        was a desktop in use, so take differences of 10% or less as a tie. This is one old laptop and two files: your
        numbers will be different.
        <a class="sws-link" href="https://github.com/static-web-server/docs/tree/master/scripts/benchmark" target="_blank" rel="noopener">Scripts and configs</a>
      </p>
    </div>
    <div class="sws-bench-table" tabindex="0" role="region" aria-label="All benchmark numbers">
      <table>
        <thead>
          <tr>
            <th scope="col">Server</th>
            <th scope="col">Version</th>
            <th scope="col">File cache</th>
            <th v-for="v in VIEWS" :key="v.metric" scope="col">{{ v.column }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in servers" :key="s.id">
            <th scope="row">{{ s.name }}</th>
            <td>{{ s.version }}</td>
            <td>{{ cacheOf(s) }}</td>
            <td v-for="v in VIEWS" :key="v.metric">{{ v.metric === 'cpu' ? `${s.cpu.cpuPercent}%, ` : '' }}{{ format(s[v.metric], v) }}<small v-if="s[v.metric]?.max">{{ runs(s[v.metric]!) }}</small></td>
          </tr>
        </tbody>
      </table>
    </div>
  </details>
</template>
