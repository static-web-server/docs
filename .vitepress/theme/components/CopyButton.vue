<script setup lang="ts">
import { useClipboard } from '../composables/clipboard'

defineProps<{ text: string; label: string }>()

const { copied, copy } = useClipboard()
</script>

<template>
  <button class="sws-copy-btn" :class="{ ok: copied }" type="button" :aria-label="label" @click="copy(text)">
    <svg class="sws-i-copy" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
      <rect x="8" y="8" width="12" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="1.8" />
      <rect x="4" y="4" width="12" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="1.8" />
    </svg>
    <svg class="sws-i-check" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
      <path d="M5 12l5 5 9-11" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
    <span>{{ copied ? 'Copied' : 'Copy' }}</span>
    <span class="sws-sr-only" role="status">{{ copied ? 'Copied to clipboard' : '' }}</span>
  </button>
</template>
