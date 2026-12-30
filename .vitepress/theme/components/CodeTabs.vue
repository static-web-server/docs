<script setup lang="ts">
import { useTabs } from '../composables/tabs'
import { highlight, type Language } from '../highlight'
import CopyButton from './CopyButton.vue'

export interface CodeTab {
  name: string
  code: string
  language: Language
  /** Shown below the code */
  note: string
}

const props = defineProps<{ id: string; label: string; tabs: CodeTab[] }>()

const { active, onKeydown } = useTabs(props.tabs.length)
</script>

<template>
  <div class="sws-window sws-ink sws-tabs">
    <div class="sws-window-bar" role="tablist" :aria-label="label" @keydown="onKeydown">
      <button
        v-for="(tab, i) in tabs"
        :id="`${id}-tab-${i}`"
        :key="tab.name"
        type="button"
        role="tab"
        :aria-selected="active === i"
        :aria-controls="`${id}-panel-${i}`"
        :tabindex="active === i ? 0 : -1"
        @click="active = i"
      >{{ tab.name }}</button>
    </div>
    <div class="sws-tabs-panels">
      <div
        v-for="(tab, i) in tabs"
        :id="`${id}-panel-${i}`"
        :key="tab.name"
        class="sws-tabs-panel"
        :class="{ 'is-active': active === i }"
        role="tabpanel"
        :aria-labelledby="`${id}-tab-${i}`"
      >
        <pre class="sws-code" tabindex="0"><span v-for="([text, style], t) in highlight(tab.code, tab.language)" :key="t" :class="style">{{ text }}</span></pre>
        <div class="sws-tabs-foot">
          <p>{{ tab.note }}</p>
          <CopyButton :text="tab.code" :label="`Copy: ${tab.name}`" />
        </div>
      </div>
    </div>
  </div>
</template>
