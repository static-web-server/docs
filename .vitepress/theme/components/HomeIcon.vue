<script lang="ts">
/** Line icons on a 24px grid, drawn as one path each */
const ICONS = {
  arrow: 'M5 12h14M13 6l6 6-6 6',
  book: 'M12 6.5C10 5 7 4.5 4 4.8v13.4c3-.3 6 .2 8 1.7 2-1.5 5-2 8-1.7V4.8c-3-.3-6 .2-8 1.7zM12 6.5v13.4',
  check: 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM8.5 12.2l2.4 2.4 4.6-5',
  chart: 'M4 4v16h16M8.5 16v-4M12.5 16V8M16.5 16v-6',
  clock: 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM12 7.5V12l3 2',
  code: 'M8.5 7 4 12l4.5 5M15.5 7 20 12l-4.5 5M13.3 5l-2.6 14',
  compress: 'M12 3v6M9 6.5 12 9l3-2.5M12 21v-6M9 17.5l3-2.5 3 2.5M4 12h16',
  container: 'M12 3 4 7.2v9.6L12 21l8-4.2V7.2zM4 7.2l8 4.3 8-4.3M12 11.5V21',
  cpu: 'M7 7h10v10H7zM10 10h4v4h-4zM10 7V3.5M14 7V3.5M10 20.5V17M14 20.5V17M7 10H3.5M7 14H3.5M20.5 10H17M20.5 14H17',
  download: 'M12 4v11M7.5 10.5 12 15l4.5-4.5M4.5 19.5h15',
  folder: 'M3.5 6.5a1 1 0 0 1 1-1H9L11 8h8.5a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1z',
  hidden:
    'M4 4l16 16M9.9 5.8a9 9 0 0 1 2.1-.3c5 0 8 4.5 9 6.5a15 15 0 0 1-2.9 3.8M6.5 7.6A15 15 0 0 0 3 12c1 2 4 6.5 9 6.5 1.6 0 3-.4 4.3-1.1M10 10.2a2.7 2.7 0 0 0 3.8 3.8',
  image: 'M4 5h16v14H4zM4 16.5l4.5-4.5 4 4 2.5-2.5 5 5M15.5 7.8a1.4 1.4 0 1 0 0 2.8 1.4 1.4 0 0 0 0-2.8z',
  laptop: 'M5 5.5h14v10H5zM2.5 18.5h19',
  link: 'M10 14a4 4 0 0 0 5.7 0l3-3A4 4 0 0 0 13 5.3l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  lock: 'M5.5 10.5h13V20h-13zM8 10.5V8a4 4 0 0 1 8 0v2.5M12 14v2.5',
  log: 'M5 4.5h14v15H5zM8.5 9h7M8.5 12h7M8.5 15h4',
  markdown: 'M3 6h18v12H3zM6.5 15V9.5l2.5 3 2.5-3V15M16.5 9v5.5M14.3 12.5l2.2 2.2 2.2-2.2',
  memory: 'M3.5 7.5h17v8h-17zM7 10.5v2M10.5 10.5v2M14 10.5v2M17.5 10.5v2M5.5 15.5v2.5M9 15.5v2.5M15 15.5v2.5M18.5 15.5v2.5',
  play: 'M3.5 5h17v14h-17zM10 9v6l5-3z',
  pulse: 'M3 12h4l2.5-6L14 18l2.5-6H21',
  redirect: 'M5 19v-6a4 4 0 0 1 4-4h10M15 5l4 4-4 4',
  rewrite: 'M4 8h13M14 5l3 3-3 3M20 16H7M10 13l-3 3 3 3',
  route: 'M6 3.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM18 15.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM8.5 6H14a3.5 3.5 0 0 1 0 7h-4a2.5 2.5 0 0 0 0 5h5.5',
  server: 'M4 4.5h16v6H4zM4 13.5h16v6H4zM7.5 7.5h.01M7.5 16.5h.01M11 7.5h5.5M11 16.5h5.5',
  shield: 'M12 3 5 5.8V11c0 4.6 2.9 8.2 7 9.8 4.1-1.6 7-5.2 7-9.8V5.8zM9 11.8l2.2 2.2 4-4.2',
  sliders:
    'M4 7h9M18 7h2M15.5 4.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM4 17h2M11 17h9M8.5 14.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z',
  terminal: 'M3.5 5h17v14h-17zM7 9.5l3 2.5-3 2.5M12.5 15H17',
  upload: 'M12 15V4M7.5 8.5 12 4l4.5 4.5M4.5 19.5h15',
  window: 'M3.5 5h17v14h-17zM3.5 9h17M6.5 7h.01M9 7h.01',
}

export type IconName = keyof typeof ICONS
</script>

<script setup lang="ts">
defineProps<{ name: IconName }>()
</script>

<template>
  <svg class="sws-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="ICONS[name]" /></svg>
</template>
