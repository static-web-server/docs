<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'

/**
 * Pencil drawing of a gear train around the hero terminal. The wheel is larger
 * than the terminal, so its rim turns above and below it. Decorative. The teeth
 * have the real (involute) shape and every gear is placed by its tooth count,
 * so they stay in mesh at any moment.
 */
const props = defineProps<{ paused: boolean }>()

const TAU = Math.PI * 2
const RAD = Math.PI / 180

/** Time to move on by one tooth, the same for all gears */
const TOOTH = 1000
/** Scrolling turns the gears too, by this many milliseconds per pixel */
const SCROLL = 8

// Units of the sheet, with the wheel in the middle
const SHEET = { width: 1000, height: 800 }
/** Pitch diameter per tooth: gears only mesh when they share it */
const MODULE = 10
const PRESSURE_ANGLE = 20 * RAD

interface Gear {
  teeth: number
  x: number
  y: number
  /** Rotation of the still picture, in degrees */
  start: number
  /** 1 turns clockwise, -1 the other way */
  turn: number
}

const pitch = (gear: Gear) => (gear.teeth * MODULE) / 2
const tip = (gear: Gear) => pitch(gear) + MODULE

/** A gear that meshes with another one, in this direction from it */
function meshed(other: Gear, teeth: number, direction: number): Gear {
  const distance = pitch(other) + (teeth * MODULE) / 2
  // A gap has to be where the other gear has a tooth
  const phase = ((other.start - direction) * other.teeth) / 360
  return {
    teeth,
    x: other.x + Math.cos(direction * RAD) * distance,
    y: other.y + Math.sin(direction * RAD) * distance,
    start: direction + 180 + (360 / teeth) * (0.5 - phase),
    turn: -other.turn,
  }
}

const WHEEL: Gear = { teeth: 60, x: 0, y: 0, start: 0, turn: 1 }
const PINION = meshed(WHEEL, 18, 148)
const IDLER = meshed(WHEEL, 20, -25)
const GEARS = [WHEEL, PINION, IDLER, meshed(IDLER, 14, 80), meshed(WHEEL, 14, -141)]

function polar(radius: number, angle: number) {
  return `${(Math.cos(angle) * radius).toFixed(1)} ${(Math.sin(angle) * radius).toFixed(1)}`
}

/** Outline of the teeth */
function teethPath(gear: Gear) {
  const base = pitch(gear) * Math.cos(PRESSURE_ANGLE)
  const involute = (angle: number) => Math.tan(angle) - angle
  /** Half of the angle a tooth takes up at a radius, with a little play */
  const half = (radius: number) =>
    (TAU / 4 / gear.teeth) * 0.95 +
    involute(PRESSURE_ANGLE) -
    involute(Math.acos(Math.min(1, base / radius)))
  const flank = [pitch(gear) - MODULE * 1.25, pitch(gear), tip(gear)].map((r) => [r, half(r)])

  const points: string[] = []
  for (let i = 0; i < gear.teeth; i++) {
    const center = (i * TAU) / gear.teeth
    for (const [r, a] of flank) points.push(polar(r, center - a))
    for (const [r, a] of [...flank].reverse()) points.push(polar(r, center + a))
  }
  return `M${points.join('L')}Z`
}

/** Openings between straight spokes, with round corners */
function windowsPath(count: number, spoke: number, inner: number, outer: number, corner: number) {
  const half = (radius: number) => Math.PI / count - Math.asin(spoke / 2 / radius)
  let path = ''
  for (let i = 0; i < count; i++) {
    const at = (radius: number, side: number, inset = 0) =>
      polar(radius, ((i + 0.5) * TAU) / count + side * (half(radius) - inset / radius))
    path +=
      `M${at(inner, -1, corner)}A${inner} ${inner} 0 0 1 ${at(inner, 1, corner)}` +
      `Q${at(inner, 1)} ${at(inner + corner, 1)}L${at(outer - corner, 1)}` +
      `Q${at(outer, 1)} ${at(outer, 1, corner)}A${outer} ${outer} 0 0 0 ${at(outer, -1, corner)}` +
      `Q${at(outer, -1)} ${at(outer - corner, -1)}L${at(inner + corner, -1)}` +
      `Q${at(inner, -1)} ${at(inner, -1, corner)}Z`
  }
  return path
}

/** Hole for the shaft, with its keyway */
function borePath(radius: number) {
  const key = radius * 0.28
  const y = -Math.sqrt(radius ** 2 - key ** 2)
  return `M${key} ${y.toFixed(1)}A${radius} ${radius} 0 1 1 ${-key} ${y.toFixed(1)}V${-radius * 1.25}H${key}Z`
}

/** Leader line of the note on the wheel */
const NOTE = { x: Math.cos(52 * RAD) * tip(WHEEL), y: Math.sin(52 * RAD) * tip(WHEEL) }

/** Side of the square a gear is drawn in */
const size = (gear: Gear) => 2 * tip(gear) + 4

const gearStyle = (gear: Gear) => ({
  left: `${(50 + (gear.x / SHEET.width) * 100).toFixed(3)}%`,
  top: `${(50 + (gear.y / SHEET.height) * 100).toFixed(3)}%`,
  width: `${((size(gear) / SHEET.width) * 100).toFixed(3)}%`,
  transform: `rotate(${gear.start.toFixed(3)}deg)`,
})

const root = ref<HTMLElement | null>(null)
const visible = ref(true)
let animations: Animation[] = []
let observer: IntersectionObserver | undefined
let scrolled = 0

/** Puts all gears at the same moment, in case they were paused in between */
function setTime(time: number) {
  for (const a of animations) a.currentTime = time
}

function onScroll() {
  const moved = window.scrollY - scrolled
  scrolled = window.scrollY
  if (visible.value && !props.paused && animations.length) {
    setTime(Number(animations[0].currentTime) + moved * SCROLL)
  }
}

watch([() => props.paused, visible], ([paused, seen]) => {
  if (!animations.length) return
  if (paused || !seen) {
    for (const a of animations) a.pause()
  } else {
    setTime(Number(animations[0].currentTime))
    for (const a of animations) a.play()
  }
})

onMounted(() => {
  const el = root.value
  if (!el || matchMedia('(prefers-reduced-motion: reduce)').matches) return

  animations = [...el.querySelectorAll('.sws-engine-gear')].map((node, i) => {
    const { start, turn, teeth } = GEARS[i]
    return node.animate(
      { transform: [`rotate(${start}deg)`, `rotate(${start + turn * 360}deg)`] },
      { duration: teeth * TOOTH, iterations: Infinity }
    )
  })
  // Far from the beginning, so scrolling up can turn them backwards. After 1260
  // teeth every gear is back where the still picture has it.
  setTime(1260 * TOOTH * 30)

  scrolled = window.scrollY
  window.addEventListener('scroll', onScroll, { passive: true })
  observer = new IntersectionObserver((entries) => {
    visible.value = entries[entries.length - 1].isIntersecting
  })
  observer.observe(el)
})

onUnmounted(() => {
  observer?.disconnect()
  window.removeEventListener('scroll', onScroll)
  for (const a of animations) a.cancel()
})
</script>

<template>
  <div ref="root" class="sws-engine" aria-hidden="true">
    <svg
      class="sws-engine-sheet"
      :viewBox="`${-SHEET.width / 2} ${-SHEET.height / 2} ${SHEET.width} ${SHEET.height}`"
    >
      <!-- Centre lines and pitch circles -->
      <g v-for="(gear, i) in GEARS" :key="i" class="is-axis" :transform="`translate(${gear.x} ${gear.y})`">
        <path :d="`M${-tip(gear) - 14} 0H${tip(gear) + 14}M0 ${-tip(gear) - 14}V${tip(gear) + 14}`" />
        <circle :r="pitch(gear)" />
      </g>

      <!-- Note: teeth and module -->
      <g class="is-note">
        <path class="is-thin" :d="`M${NOTE.x} ${NOTE.y}l24 34h84`" />
        <circle class="is-dot" r="2.5" :cx="NOTE.x" :cy="NOTE.y" />
        <text :x="NOTE.x + 68" :y="NOTE.y + 28">z {{ WHEEL.teeth }}, m {{ MODULE }}</text>
      </g>
    </svg>

    <svg
      v-for="(gear, i) in GEARS"
      :key="i"
      class="sws-engine-gear"
      :style="gearStyle(gear)"
      :viewBox="`${-size(gear) / 2} ${-size(gear) / 2} ${size(gear)} ${size(gear)}`"
    >
      <path :d="teethPath(gear)" />
      <template v-if="gear === WHEEL">
        <circle r="272" />
        <path :d="windowsPath(6, 40, 118, 256, 16)" />
        <path class="is-thin" :d="windowsPath(6, 54, 125, 249, 11)" />
        <circle r="98" />
        <circle v-for="n in 6" :key="n" r="7" :transform="`rotate(${n * 60})translate(78)`" />
        <circle r="56" />
        <path :d="borePath(32)" />
      </template>
      <template v-else-if="gear === IDLER">
        <circle r="78" />
        <circle v-for="n in 6" :key="n" r="13" :transform="`rotate(${n * 60})translate(54)`" />
        <circle r="30" />
        <path :d="borePath(15)" />
      </template>
      <template v-else>
        <circle :r="pitch(gear) - 23" />
        <circle :r="pitch(gear) * 0.38" />
        <path :d="borePath(pitch(gear) * 0.19)" />
      </template>
    </svg>
  </div>
</template>
