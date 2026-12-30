<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vitepress'

const props = defineProps<{
  /** Render as rows of the mobile menu instead of nav bar links */
  screen?: boolean
}>()

const ITEMS = [
  { id: 'why', text: 'Benefits' },
  { id: 'features', text: 'Features' },
  { id: 'config', text: 'Configure' },
  { id: 'benchmarks', text: 'Benchmarks' },
  { id: 'install', text: 'Install' },
]

const route = useRoute()
const current = ref('')
let observer: IntersectionObserver | undefined

// These links stay on the same page, so VitePress does not close the menu itself
function closeScreen() {
  if (props.screen) {
    document.querySelector<HTMLButtonElement>('.VPNavBarHamburger')?.click()
  }
}

// Mark the section that crosses the middle of the viewport
onMounted(() => {
  if (props.screen) return
  observer = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (isIntersecting) current.value = target.id
        else if (current.value === target.id) current.value = ''
      }
    },
    { rootMargin: '-45% 0px -55% 0px' }
  )
  for (const { id } of ITEMS) {
    const section = document.getElementById(id)
    if (section) observer.observe(section)
  }
})

onUnmounted(() => observer?.disconnect())
</script>

<template>
  <nav
    v-if="route.path === '/'"
    :class="screen ? 'home-screen-items' : 'home-nav-items'"
    aria-label="Home page sections"
  >
    <a
      v-for="{ id, text } in ITEMS"
      :key="id"
      :href="`/#${id}`"
      :aria-current="current === id ? 'location' : undefined"
      @click="closeScreen"
    >{{ text }}</a>
  </nav>
</template>
