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

const number = new Intl.NumberFormat('en-US')

const STEPS: Step[] = [
  {
    title: 'Lower attack surface',
    text: `Other web servers images could have hundreds of files. SWS's image has two: the server and a sample page. No shell, no packages to patch, and no unsafe Rust in the SWS code.`,
  },
  {
    title: 'Secure by default',
    text: 'Hidden files, symlinks and folder listings are off. No request can change a file, and every page comes with security headers.',
    link: { text: 'All defaults', href: '/v3/defaults' },
  },
  {
    title: 'Fast on little memory',
    text: 'SWS answers more small requests than Apache and Caddy, and fewer than nginx. Memory stayed under 20 MB in every test.',
    link: { text: 'All results', href: '#benchmarks' },
  },
  {
    title: 'Reliable when you deploy',
    text: 'SWS finishes open downloads before it stops. A mistake in the config shows up at startup, not later on a live site.',
    link: { text: 'Graceful shutdown', href: '/v3/features/graceful-shutdown' },
  },
  {
    title: 'Easy to run',
    text: 'One program, the same on a laptop, in a container and on a server. Start it in your site folder and go.',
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

/**
 * Height in the window where one step takes over from the other: the middle of
 * the drawing beside them, or of the space below it when there is one column.
 * There the leaving and the coming text are equally far away.
 */
function readingLine(figure: HTMLElement) {
  const top = parseFloat(getComputedStyle(figure).top)
  return matchMedia('(min-width: 960px)').matches
    ? top + figure.offsetHeight / 2
    : (top + figure.offsetHeight + window.innerHeight) / 2
}

/** The step on the reading line sets the scene */
function observeSteps() {
  const el = root.value
  if (!el) return
  const items = [...el.querySelectorAll('.sws-why-steps > li')]
  const line = readingLine(el.querySelector<HTMLElement>('.sws-why-figure')!)
  step.value = Math.max(0, items.filter((item) => item.getBoundingClientRect().top <= line).length - 1)

  steps?.disconnect()
  steps = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (isIntersecting) step.value = items.indexOf(target)
      }
    },
    { rootMargin: `${-Math.floor(line)}px 0px ${Math.floor(line) - window.innerHeight}px 0px` }
  )
  for (const item of items) steps.observe(item)
}

onMounted(() => {
  if (!canvas.value) return
  observeSteps()
  progress = step.value === 0 ? 0 : 1
  window.addEventListener('resize', observeSteps)

  resize = new ResizeObserver(draw)
  resize.observe(canvas.value)
})

onUnmounted(() => {
  cancelAnimationFrame(frame)
  window.removeEventListener('resize', observeSteps)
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
          {{ text }}<br>
          <a v-if="link" class="sws-link" :href="link.href">{{ link.text }}</a>
        </p>
      </li>
    </ol>
  </div>
</template>
