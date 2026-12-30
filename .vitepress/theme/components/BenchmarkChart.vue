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
    note: 'SWS comes after nginx here and before Ferron, Apache and Caddy. SWS v2 was about 10% faster than v3 in every round.',
  },
  {
    metric: 'medium',
    tab: '100 KB file',
    column: '100 KB file, req/s',
    icon: 'code',
    title: 'Requests per second for a 100 KB script',
    digits: 0,
    note: 'The first six are close together, and v3 is about 40% faster than v2. With the servers marked ≥ the load generator was at its limit, so they may be faster than shown. On a second, faster machine nginx and lighttpd were clearly ahead of SWS here.',
  },
  {
    metric: 'gzip',
    tab: 'Gzip on the fly',
    column: 'Gzip, req/s',
    icon: 'compress',
    title: 'Requests per second for the same script, compressed for every request',
    digits: 0,
    note: 'Compressing each time costs every server a lot, and SWS is in the last group. If you put .br or .gz files next to the originals, SWS sends those and skips this work. OpenLiteSpeed and darkhttpd are missing because they do not compress on each request.',
  },
  {
    metric: 'cpu',
    tab: 'CPU',
    column: 'CPU, µs per request',
    icon: 'cpu',
    title: 'CPU time in microseconds for one request of the 1 KB page',
    lowerIsBetter: true,
    digits: 0,
    note: 'Under full load almost every server takes all the CPU it gets, so this shows how much work one request costs. For the 100 KB file it is 84 µs with SWS v3, 42 µs with nginx and 303 µs with Caddy.',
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

const scale = computed(() => Math.max(...rows.value.map((r) => r.max ?? r.value)))

function format(measured: Measured | undefined, { metric, digits }: View) {
  if (!measured) return 'not measured'
  const text = (n: number) =>
    n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
  if (metric === 'memory' && measured.min) return `${text(measured.min)} / ${text(measured.value)}`
  return measured.atLeast ? `≥ ${text(measured.value)}` : text(measured.value)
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

      <TransitionGroup tag="ol" name="sws-bench" class="sws-bench-rows">
        <li
          v-for="r in rows"
          :key="r.server.id"
          :class="{ 'is-sws': r.server.id === 'sws-v3' }"
          :style="{ '--value': r.value / scale, '--min': (r.min ?? 0) / scale, '--max': (r.max ?? r.value) / scale }"
        >
          <span class="sws-bench-name">{{ r.server.name }}</span>
          <span class="sws-bench-track" aria-hidden="true">
            <span class="sws-bench-bar"></span>
            <span v-if="r.min" class="sws-bench-range"></span>
          </span>
          <span class="sws-bench-value">{{ format(r, view) }}</span>
        </li>
      </TransitionGroup>

      <p class="sws-bench-note">{{ view.note }}</p>
    </div>
  </div>

  <details class="sws-bench-more">
    <summary>How we measured, and all numbers</summary>
    <p>
      Measured on 30 December 2026 on an Intel Core i7-6500U (2 cores, 4 threads) with Linux 7.1 and Docker 29.6.
      The server had one core and two workers, the load generator wrk had the other core and 128 connections.
      HTTP/1.1 without TLS, access logs off, gzip level 4, and otherwise close to the default settings.
      Apache keeps its own default number of processes, and darkhttpd has a single thread.
    </p>
    <p>
      The bars show the median of 5 to 7 runs, and the thin line goes from the slowest to the fastest run.
      CPU and memory are those of the server's container, without other programs. The machine
      was a desktop in use, so take differences of 10% or less as a tie. This is one old laptop and two files: your
      numbers will be different.
      <a class="sws-link" href="https://github.com/static-web-server/docs/tree/master/scripts/benchmark" target="_blank" rel="noopener">Scripts and configs</a>
    </p>
    <div class="sws-bench-table" tabindex="0" role="region" aria-label="All benchmark numbers">
      <table>
        <thead>
          <tr>
            <th scope="col">Server</th>
            <th scope="col">Version</th>
            <th v-for="v in VIEWS" :key="v.metric" scope="col">{{ v.column }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in servers" :key="s.id">
            <th scope="row">{{ s.name }}</th>
            <td>{{ s.version }}</td>
            <td v-for="v in VIEWS" :key="v.metric">{{ format(s[v.metric], v) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </details>
</template>
