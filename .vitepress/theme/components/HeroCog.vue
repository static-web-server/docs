<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'

/**
 * The logo's gear as a line drawing behind the hero terminal. Decorative, moves
 * with CSS only, and stands still while off screen or when `paused` is set.
 */
defineProps<{ paused: boolean }>()

const TAU = Math.PI * 2

function polar(radius: number, angle: number) {
  return `${(Math.cos(angle) * radius).toFixed(2)} ${(Math.sin(angle) * radius).toFixed(2)}`
}

/** Gear outline with teeth of a fixed proportion */
function gearPath(teeth: number, root: number, tip: number, flank = 0.14, top = 0.28) {
  const step = TAU / teeth
  const half = flank + top / 2
  const points: string[] = []
  for (let i = 0; i < teeth; i++) {
    const center = i * step
    points.push(
      polar(root, center - step * half),
      polar(tip, center - (step * top) / 2),
      polar(tip, center + (step * top) / 2),
      polar(root, center + step * half)
    )
  }
  return `M${points.join('L')}Z`
}

// The logo's gear
const COG = gearPath(36, 186, 198)

const el = ref<HTMLElement | null>(null)
const visible = ref(true)
let observer: IntersectionObserver | undefined

onMounted(() => {
  if (!el.value) return
  observer = new IntersectionObserver((entries) => {
    visible.value = entries[entries.length - 1].isIntersecting
  })
  observer.observe(el.value)
})

onUnmounted(() => observer?.disconnect())
</script>

<template>
  <div ref="el" class="sws-cog" :class="{ 'is-paused': paused || !visible }" aria-hidden="true">
    <div class="sws-cog-scroll">
      <svg class="sws-cog-wheel" viewBox="-200 -200 400 400">
        <path :d="COG" />
        <circle r="152" />
      </svg>
      <svg class="sws-cog-ticks" viewBox="-200 -200 400 400">
        <circle r="144" pathLength="720" />
      </svg>
    </div>
  </div>
</template>
