<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useData } from 'vitepress'
import { data as servers, type Server } from '../benchmark.data'
import HomeIcon, { type IconName } from './HomeIcon.vue'

/*
 * Regular files after merging all layers of each image (`docker save`),
 * measured on 2026-12-30 with nginx:1.30.9 and static-web-server:3.0.0-beta.7.
 */
const NGINX_FILES = 3716
const SWS_FILES = 2

interface Step {
  title: string
  text: string
  link?: { text: string; href: string }
}

const STEPS: Step[] = [
  {
    title: 'Safer: there is less to attack',
    text: 'Each grey dot is a file in the official nginx Docker image, most of them from the Debian system under it. SWS is the two blue ones: the server and a sample page. There is no shell, package manager or plugin that could be misused, needs updates or turns up in a security scan. SWS is written in Rust and has no unsafe code of its own, which rules out bugs like buffer overflows there.',
  },
  {
    title: 'Secure before you change a setting',
    text: 'Hidden files such as .env and .git are not served. Symlinks and requests that try to write are refused, paths cannot leave the root folder, and folders are not listed. Every page is sent with headers against framing and content sniffing. All of this is on from the first start.',
    link: { text: 'All defaults', href: '/v3/defaults' },
  },
  {
    title: 'Fast, and light on memory',
    text: 'In our tests SWS answers more small requests per second than Apache, Ferron and Caddy, while nginx and lighttpd are ahead of it. It uses little memory for that: under 10 MB when idle and under 20 MB in every test we ran. That leaves room for everything else on a small server.',
    link: { text: 'All results', href: '#benchmarks' },
  },
  {
    title: 'Reliable when you deploy',
    text: 'When you stop it, SWS finishes the downloads that are still running and then exits. It reads the whole config at the start: a wrong value or a broken rule stops it right there with a message, not later on a live site. With --health on, /livez and /readyz tell Kubernetes or your load balancer how it is doing.',
    link: { text: 'Graceful shutdown', href: '/v3/features/graceful-shutdown' },
  },
  {
    title: 'Easy to run anywhere',
    text: 'Put one program on the machine, start it in your site folder and it works. Compression, caching and URLs without .html are already set up. It takes the same options on your laptop, in a container and on a server. When you need more, add a flag, an environment variable or a few lines of TOML.',
    link: { text: 'Quick start', href: '/v3/quick-start' },
  },
]

/** Real answers of SWS v3 with only the root folder set */
const ANSWERS = [
  { request: 'GET /.env', status: 404, note: 'hidden' },
  { request: 'GET /link.txt', status: 403, note: 'symlink' },
  { request: 'POST /', status: 405, note: 'read only' },
  { request: 'GET /', status: 200, note: '+ headers' },
]
const ROWS = [14, 38, 62, 86]

const COMPARED = ['nginx', 'sws-v3', 'httpd', 'caddy'].flatMap((id) => servers.find((s) => s.id === id) ?? [])
const CHARTS = [
  { title: 'Requests per second, 1 KB page', digits: 0, value: (s: Server) => s.small?.value ?? 0 },
  { title: 'Memory while sending it, MiB', digits: 1, value: (s: Server) => s.memory.value },
].map(({ title, digits, value }) => {
  const max = Math.max(...COMPARED.map(value))
  const format = new Intl.NumberFormat('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
  return {
    title,
    rows: COMPARED.map((s) => ({ id: s.id, name: s.name, share: value(s) / max, text: format.format(value(s)) })),
  }
})

/** Open requests when the server is told to stop, in percent of the drawing */
const STOP = 44
const REQUESTS = [
  { from: 4, to: 30 },
  { from: 14, to: 62 },
  { from: 28, to: 80 },
]

const TARGETS: { text: string; icon: IconName }[] = [
  { text: 'Laptop', icon: 'laptop' },
  { text: 'Container', icon: 'container' },
  { text: 'Server', icon: 'server' },
]

// Without JavaScript the figure rests on the last scene
const step = ref(4)
const number = new Intl.NumberFormat('en-US')

const root = ref<HTMLElement | null>(null)
const canvas = ref<HTMLCanvasElement | null>(null)
const { isDark } = useData()

const COLUMNS = 74
const PITCH = 8
const WIDTH = COLUMNS * PITCH
const HEIGHT = Math.ceil(NGINX_FILES / COLUMNS) * PITCH

// Dots leave in a loose order, the same one every time
const order = Array.from({ length: NGINX_FILES }, (_, i) => Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1)

/** 0: every dot in place, 1: all of them gone */
let progress = 0
let frame = 0

function draw() {
  const el = canvas.value
  const ctx = el?.getContext('2d')
  if (!el || !ctx) return
  const scale = Math.min(window.devicePixelRatio || 1, 2) * (el.clientWidth / WIDTH)
  el.width = Math.round(WIDTH * scale)
  el.height = Math.round(HEIGHT * scale)
  ctx.setTransform(scale, 0, 0, scale, 0, 0)
  ctx.fillStyle = getComputedStyle(el).color
  for (let i = 0; i < NGINX_FILES; i++) {
    const t = Math.min(1, Math.max(0, progress * 2 - order[i]))
    if (t === 1) continue
    ctx.globalAlpha = 0.6 * (1 - t)
    const x = (i % COLUMNS) * PITCH + 2.5
    const y = Math.floor(i / COLUMNS) * PITCH + 2.5
    ctx.fillRect(x, y + t * t * 90, 3, 3)
  }
  // The files of SWS, in the free corner of the last row
  ctx.fillStyle = getComputedStyle(el).getPropertyValue('--sws-accent')
  ctx.globalAlpha = 1 - progress
  for (let i = 1; i <= SWS_FILES; i++) ctx.fillRect(WIDTH - i * 14, HEIGHT - 9, 8, 8)
}

function animateTo(target: number) {
  cancelAnimationFrame(frame)
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
    progress = target
    draw()
    return
  }
  const from = progress
  const start = performance.now()
  const tick = (now: number) => {
    const t = Math.min(1, (now - start) / 1100)
    progress = from + (target - from) * t
    draw()
    if (t < 1) frame = requestAnimationFrame(tick)
  }
  frame = requestAnimationFrame(tick)
}

watch(step, (now, before) => {
  if (now === 0 || before === 0) animateTo(now === 0 ? 0 : 1)
})
watch(isDark, () => requestAnimationFrame(draw))

let steps: IntersectionObserver | undefined
let resize: ResizeObserver | undefined

onMounted(() => {
  const el = root.value
  if (!el || !canvas.value) return
  const items = [...el.querySelectorAll('.sws-why-steps > li')]
  const middle = (item: Element) => item.getBoundingClientRect().top < window.innerHeight * 0.6
  step.value = Math.max(0, items.filter(middle).length - 1)
  progress = step.value === 0 ? 0 : 1

  // The step that crosses the reading line sets the scene
  steps = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (isIntersecting) step.value = items.indexOf(target)
      }
    },
    { rootMargin: '-60% 0px -40% 0px' }
  )
  for (const item of items) steps.observe(item)

  resize = new ResizeObserver(draw)
  resize.observe(canvas.value)
})

onUnmounted(() => {
  cancelAnimationFrame(frame)
  steps?.disconnect()
  resize?.disconnect()
})
</script>

<template>
  <div ref="root" class="sws-why">
    <!-- The steps say everything the drawing shows -->
    <div class="sws-why-figure" :data-step="step" aria-hidden="true">
      <div class="sws-why-stage">
        <canvas ref="canvas" width="592" height="408"></canvas>

        <svg class="sws-why-lines" viewBox="0 0 100 100" preserveAspectRatio="none">
          <g class="at-1">
            <path v-for="y in ROWS" :key="y" :d="`M20 ${y}C38 ${y} 36 50 50 50S62 ${y} 80 ${y}`" />
          </g>
          <g class="at-4">
            <path d="M50 30C50 52 17 44 17 66M50 30V66M50 30C50 52 83 44 83 66" />
          </g>
        </svg>

        <div class="sws-why-server">
          <img src="/assets/sws_white.svg" alt="" width="40" height="40" />
        </div>

        <div class="at-1">
          <template v-for="({ request, status, note }, i) in ANSWERS" :key="request">
            <span class="sws-why-chip" :style="{ left: '16%', top: `${ROWS[i]}%`, '--i': i }">{{ request }}</span>
            <span class="sws-why-chip is-answer" :class="{ 'is-ok': status === 200 }" :style="{ left: '84%', top: `${ROWS[i]}%`, '--i': i + 3 }"><b>{{ status }}</b>{{ note }}</span>
          </template>
        </div>

        <div class="at-2 sws-why-charts">
          <div v-for="{ title, rows } in CHARTS" :key="title">
            <p>{{ title }}</p>
            <p v-for="(r, i) in rows" :key="r.id" :class="{ 'is-sws': r.id === 'sws-v3' }" :style="{ '--share': r.share, '--i': i }">
              <span>{{ r.name }}</span><i><i></i></i><span>{{ r.text }}</span>
            </p>
          </div>
        </div>

        <div class="at-3 sws-why-stop">
          <i class="sws-why-mark" :style="{ left: `${STOP}%` }"></i>
          <span class="sws-why-name" :style="{ left: `${STOP}%`, top: '6%' }">SIGTERM</span>
          <template v-for="({ from, to }, i) in REQUESTS" :key="from">
            <i class="sws-why-bar" :style="{ left: `${from}%`, width: `${to - from}%`, top: `${24 + i * 19}%`, '--i': i }"></i>
            <span class="sws-why-name is-end" :style="{ left: `${to + 2}%`, top: `${24 + i * 19}%`, '--i': i }">done</span>
          </template>
          <span class="sws-why-name is-end" :style="{ left: `${STOP + 4}%`, top: '81%' }">no new requests</span>
          <i class="sws-why-mark is-exit" style="left: 92%"></i>
          <span class="sws-why-name" style="left: 92%; top: 6%">exit 0</span>
        </div>

        <div class="at-4">
          <span
            v-for="({ text, icon }, i) in TARGETS"
            :key="text"
            class="sws-why-target"
            :style="{ left: `${17 + i * 33}%`, top: '78%', '--i': i }"
          ><HomeIcon :name="icon" />{{ text }}</span>
        </div>
      </div>

      <p class="sws-why-caption">
        <template v-if="step === 0">
          <span class="is-key"><b>{{ number.format(NGINX_FILES) }} files</b> nginx:1.30.9</span>
          <span class="is-key is-sws"><b>{{ SWS_FILES }} files</b> static-web-server:3.0.0-beta.7</span>
        </template>
        <template v-else-if="step === 1">Answers from SWS v3 with only the root folder set</template>
        <template v-else-if="step === 2">{{ COMPARED.length }} of {{ servers.length }} servers, on x86_64 Linux</template>
        <template v-else-if="step === 3">Open requests when the server is told to stop</template>
        <template v-else><code>static-web-server --root ./public</code></template>
      </p>
    </div>

    <ol class="sws-why-steps">
      <li v-for="({ title, text, link }, i) in STEPS" :key="title" :class="{ 'is-active': step === i }">
        <h3>{{ title }}</h3>
        <p>
          {{ text }}
          <a v-if="link" class="sws-link" :href="link.href">{{ link.text }}</a>
        </p>
      </li>
    </ol>
  </div>
</template>
