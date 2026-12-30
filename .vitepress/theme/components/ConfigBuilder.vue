<script setup lang="ts">
import { computed, reactive } from 'vue'
import CopyButton from './CopyButton.vue'
import HomeIcon, { type IconName } from './HomeIcon.vue'
import { useTabs } from '../composables/tabs'

type Value = string | true

interface Option {
  id: string
  icon: IconName
  label: string
  hint: string
  settings: { key: string; env: string; value: Value }[]
}

/** Rules that have no flag or environment variable */
interface Rule {
  id: string
  icon: IconName
  label: string
  hint: string
  table: string
  keys: [key: string, value: string][]
}

const ROOT = { key: 'root', env: 'SERVER_ROOT', value: './public' }

const OPTIONS: Option[] = [
  {
    id: 'fallback',
    icon: 'window',
    label: 'Single-page app',
    hint: 'Unknown pages get index.html',
    settings: [{ key: 'page-fallback', env: 'SERVER_FALLBACK_PAGE', value: './public/index.html' }],
  },
  {
    id: 'tls',
    icon: 'lock',
    label: 'HTTPS and HTTP/2',
    hint: 'Bring your own certificate and key',
    settings: [
      { key: 'tls', env: 'SERVER_TLS', value: true },
      { key: 'tls-cert', env: 'SERVER_TLS_CERT', value: './cert.pem' },
      { key: 'tls-key', env: 'SERVER_TLS_KEY', value: './key.pem' },
      { key: 'http2', env: 'SERVER_HTTP2', value: true },
    ],
  },
  {
    id: 'images',
    icon: 'image',
    label: 'AVIF and WebP images',
    hint: 'Served when the client accepts them',
    settings: [{ key: 'image-negotiation', env: 'SERVER_IMAGE_NEGOTIATION', value: true }],
  },
  {
    id: 'health',
    icon: 'pulse',
    label: 'Health checks',
    hint: '/livez and /readyz',
    settings: [{ key: 'health', env: 'SERVER_HEALTH', value: true }],
  },
  {
    id: 'metrics',
    icon: 'chart',
    label: 'Prometheus metrics',
    hint: '/metrics',
    settings: [{ key: 'metrics', env: 'SERVER_METRICS', value: true }],
  },
  {
    id: 'listing',
    icon: 'folder',
    label: 'Directory listing',
    hint: 'For folders without an index file',
    settings: [{ key: 'directory-listing', env: 'SERVER_DIRECTORY_LISTING', value: true }],
  },
]

const RULES: Rule[] = [
  {
    id: 'rewrites',
    icon: 'rewrite',
    label: 'Rewrites',
    hint: 'Another file, same URL',
    table: 'advanced.rewrites',
    keys: [['source', '"/docs/latest/{**}"'], ['destination', '"/docs/v3/$1"']],
  },
  {
    id: 'redirects',
    icon: 'redirect',
    label: 'Redirects',
    hint: 'Keep old links working',
    table: 'advanced.redirects',
    keys: [['source', '"/blog/{*}.php"'], ['destination', '"/posts/$1"'], ['kind', '301']],
  },
  {
    id: 'headers',
    icon: 'log',
    label: 'Custom headers',
    hint: 'For the paths you choose',
    table: 'advanced.headers',
    keys: [['source', '"/fonts/**"'], ['headers', '{ Access-Control-Allow-Origin = "*" }']],
  },
  {
    id: 'hosts',
    icon: 'server',
    label: 'Virtual hosts',
    hint: 'More than one site',
    table: 'advanced.virtual-hosts',
    keys: [['host', '"blog.example.com"'], ['root', '"./blog"']],
  },
]

const FORMATS = ['sws.toml', 'Flags', 'Environment']

const enabled = reactive<Record<string, boolean>>({ fallback: true, images: true, health: true, metrics: true, rewrites: true })
const { active, onKeydown } = useTabs(FORMATS.length)

const settings = computed(() => [ROOT, ...OPTIONS.filter((o) => enabled[o.id]).flatMap((o) => o.settings)])

interface Line {
  id: string
  key: string
  sep: string
  value: string
  end?: string
  /** Table header or comment, in place of a key and value */
  note?: string
}

const ruleLines = computed<Line[]>(() => {
  const rules = RULES.filter((r) => enabled[r.id])
  if (active.value > 0) {
    const names = rules.map((r) => r.label.toLowerCase())
    return names.length ? [{ id: 'note', key: '', sep: '', value: '', note: `\n# only in sws.toml: ${names.join(', ')}` }] : []
  }
  return rules.flatMap(({ id, table, keys }) => [
    { id, key: '', sep: '', value: '', note: `\n[[${table}]]` },
    ...keys.map(([key, value]) => ({ id: `${id}-${key}`, key, sep: ' = ', value })),
  ])
})

/** Lines of the selected format; the key is what each one is animated by */
const lines = computed<Line[]>(() => [
  ...settings.value.map(({ key, env, value }, i, all) => {
    if (active.value === 0) return { id: key, key, sep: ' = ', value: value === true ? 'true' : `"${value}"` }
    if (active.value === 1) {
      const end = i < all.length - 1 ? ' \\' : ''
      return { id: key, key: `  --${key}`, sep: value === true ? '' : ' ', value: value === true ? '' : value, end }
    }
    return { id: key, key: env, sep: '=', value: String(value) }
  }),
  ...ruleLines.value,
])

const text = computed(() => {
  const body = lines.value.map((l) => (l.note ?? '') + l.key + l.sep + l.value + (l.end ?? '')).join('\n')
  return [`[general]\n${body}`, `static-web-server \\\n${body}`, body][active.value]
})
</script>

<template>
  <div class="sws-builder">
    <div data-reveal>
      <slot />
      <fieldset class="sws-options">
        <legend>In the file, as flags or as variables</legend>
        <label v-for="o in OPTIONS" :key="o.id">
          <input v-model="enabled[o.id]" type="checkbox" />
          <HomeIcon :name="o.icon" />
          <span>{{ o.label }} <small>{{ o.hint }}</small></span>
          <span class="sws-switch" aria-hidden="true"></span>
        </label>
      </fieldset>
      <fieldset class="sws-options">
        <legend>Only in the file</legend>
        <label v-for="r in RULES" :key="r.id">
          <input v-model="enabled[r.id]" type="checkbox" />
          <HomeIcon :name="r.icon" />
          <span>{{ r.label }} <small>{{ r.hint }}</small></span>
          <span class="sws-switch" aria-hidden="true"></span>
        </label>
      </fieldset>
    </div>

    <div class="sws-window sws-ink sws-builder-output" data-reveal>
      <div class="sws-window-bar">
        <div role="tablist" aria-label="Configuration format" @keydown="onKeydown">
          <button
            v-for="(name, i) in FORMATS"
            :id="`format-tab-${i}`"
            :key="name"
            type="button"
            role="tab"
            :aria-selected="active === i"
            aria-controls="format-panel"
            :tabindex="active === i ? 0 : -1"
            @click="active = i"
          >{{ name }}</button>
        </div>
        <CopyButton :text="text" label="Copy configuration" />
      </div>
      <pre id="format-panel" class="sws-code" role="tabpanel" tabindex="0" :aria-labelledby="`format-tab-${active}`"><span v-if="active === 0" class="sws-t-num">[general]
</span><span v-else-if="active === 1"><span class="sws-t-cmd">static-web-server</span> \
</span><TransitionGroup name="sws-line"><span v-for="l in lines" :key="`${active}-${l.id}`" class="sws-config-line"><span v-if="l.note" :class="active ? 'sws-t-dim' : 'sws-t-num'">{{ l.note }}</span><span class="sws-t-key">{{ l.key }}</span>{{ l.sep }}<span :class="l.value === 'true' ? 'sws-t-bool' : 'sws-t-str'">{{ l.value }}</span>{{ l.end }}
</span></TransitionGroup></pre>
    </div>
  </div>
</template>
