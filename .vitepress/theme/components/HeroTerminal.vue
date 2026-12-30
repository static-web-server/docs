<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useTabs } from '../composables/tabs'
import { shellTokens, type Token } from '../highlight'

/**
 * The hero terminal: a few ways to run SWS, shown one after another. The mark
 * of the current example fills up while it is on, and the next one follows when
 * it is full. It holds while the pointer or keyboard focus is in the window.
 */
const props = defineProps<{ paused: boolean }>()

type Kind = 'command' | 'note' | 'log' | 'json' | 'status' | 'header' | 'metric'

// Recorded with SWS 3.0.0-beta.7, with some of the headers and metrics left out
const EXAMPLES: { name: string; lines: [kind: Kind, text: string][] }[] = [
  {
    name: 'Serve a folder',
    lines: [
      ['command', 'static-web-server --root ./public --log-level info'],
      ['log', '{"timestamp":"2026-12-30T16:59:27.787898Z","level":"INFO","message":"starting Static Web Server","name":"static-web-server","version":"3.0.0-beta.7","target":"static_web_server::server"}'],
      ['log', '{"timestamp":"2026-12-30T16:59:27.787986Z","level":"INFO","message":"log level","log_level":"info","target":"static_web_server::server"}'],
      ['log', '{"timestamp":"2026-12-30T16:59:27.788364Z","level":"INFO","message":"server bound to tcp socket","addr":"[::]:8080","ipv6_only":false,"target":"static_web_server::server::listener"}'],
    ],
  },
  {
    name: 'Single-page app',
    lines: [
      ['command', 'static-web-server --root ./public --page-fallback ./public/index.html &'],
      ['note', '# A route of your app gets index.html'],
      ['command', 'curl -i localhost:8080/users/42'],
      ['status', 'HTTP/1.1 200 OK'],
      ['header', 'cache-control: no-cache'],
      ['note', '# A missing file is still a 404'],
      ['command', 'curl -i localhost:8080/old.js'],
      ['status', 'HTTP/1.1 404 Not Found'],
    ],
  },
  {
    name: 'HTTPS and HTTP/2',
    lines: [
      ['command', 'static-web-server --root ./public --port 8443 --tls --http2 --tls-cert cert.pem --tls-key key.pem &'],
      ['command', 'curl -I https://localhost:8443'],
      ['status', 'HTTP/2 200'],
      ['header', 'cache-control: no-cache'],
      ['header', 'strict-transport-security: max-age=63072000; includeSubDomains'],
      ['header', 'x-frame-options: DENY'],
      ['header', 'x-content-type-options: nosniff'],
    ],
  },
  {
    name: 'JSON file list',
    lines: [
      ['command', 'static-web-server --root ./public --directory-listing --directory-listing-format json &'],
      ['command', "curl -s localhost:8080/releases/ | jq -c '.[] | {name, size}'"],
      ['json', '{"name":"app-1.4.0.tar.gz","size":4183022}'],
      ['json', '{"name":"app-1.5.0.tar.gz","size":4210934}'],
    ],
  },
  {
    name: 'Metrics',
    lines: [
      ['command', 'static-web-server --root ./public --metrics &'],
      ['command', 'curl localhost:8080/metrics'],
      ['metric', 'sws_http_connections_active 1'],
      ['metric', 'sws_http_requests_inflight 1'],
      ['metric', 'sws_http_requests_total{host="other",method="GET",status="2xx"} 3'],
      ['metric', 'sws_http_requests_total{host="other",method="GET",status="4xx"} 1'],
    ],
  },
]

function tokens(kind: Kind, text: string): Token[] {
  switch (kind) {
    case 'command':
      return shellTokens(text)
    case 'note':
      return [[text, 'sws-t-comment']]
    case 'log':
      // Highlights level and message, the rest stays quiet
      return text.split(/("(?:level|message)":"[^"]*")/).flatMap((part): Token[] => {
        const pair = /^("(level|message)":)(".*")$/.exec(part)
        return pair ? [[pair[1]], [pair[3], pair[2] === 'level' ? 'sws-t-ok' : 'sws-t-strong']] : [[part]]
      })
    case 'json':
      return text.split(/("\w+")(?=:)/).map((part, i): Token => (i % 2 ? [part, 'sws-t-key'] : [part]))
    case 'status': {
      const at = text.indexOf(' ')
      return [[text.slice(0, at)], [text.slice(at), text[at + 1] === '4' ? 'sws-t-num' : 'sws-t-ok']]
    }
    case 'header': {
      const at = text.indexOf(':')
      return [[text.slice(0, at), 'sws-t-key'], [text.slice(at)]]
    }
    case 'metric': {
      const [, name, labels, value] = /^(\w+)(\{.*\})?( .+)$/.exec(text)!
      return [[name, 'sws-t-key'], [labels ?? ''], [value, 'sws-t-num']]
    }
  }
}

const SCREENS = EXAMPLES.map(({ name, lines }) => ({
  name,
  lines: lines.map(([kind, text]) => ({ kind, tokens: tokens(kind, text) })),
}))

const { active, onKeydown } = useTabs(SCREENS.length)

const root = ref<HTMLElement | null>(null)
const ready = ref(false)
const visible = ref(true)
const hovered = ref(false)
const focused = ref(false)
const held = computed(() => props.paused || !visible.value || hovered.value || focused.value)

let observer: IntersectionObserver | undefined

function next() {
  active.value = (active.value + 1) % SCREENS.length
}

function onFocusIn(event: FocusEvent) {
  // A click leaves the focus behind, and must not hold the window forever
  focused.value = (event.target as HTMLElement).matches(':focus-visible')
}

onMounted(() => {
  ready.value = true
  observer = new IntersectionObserver((entries) => {
    visible.value = entries[entries.length - 1].isIntersecting
  })
  if (root.value) observer.observe(root.value)
})

onUnmounted(() => observer?.disconnect())
</script>

<template>
  <figure
    ref="root"
    class="sws-window sws-ink sws-hero-terminal"
    :class="{ 'is-ready': ready, 'is-held': held }"
    @pointerenter="hovered = $event.pointerType === 'mouse'"
    @pointerleave="hovered = false"
    @focusin="onFocusIn"
    @focusout="focused = false"
  >
    <figcaption class="sws-window-bar">
      <span>{{ SCREENS[active].name }}</span>
      <span class="sws-hero-marks" role="tablist" aria-label="Examples" @keydown="onKeydown">
        <button
          v-for="(screen, i) in SCREENS"
          :id="`hero-tab-${i}`"
          :key="screen.name"
          type="button"
          role="tab"
          :aria-label="screen.name"
          :aria-selected="active === i"
          :aria-controls="`hero-panel-${i}`"
          :tabindex="active === i ? 0 : -1"
          @click="active = i"
        ><span @animationend="next"></span></button>
      </span>
    </figcaption>

    <!-- All examples share one grid cell, so switching never changes the height -->
    <div class="sws-hero-screens">
      <pre
        v-for="(screen, i) in SCREENS"
        :id="`hero-panel-${i}`"
        :key="screen.name"
        class="sws-code sws-terminal"
        :class="{ 'is-active': active === i }"
        role="tabpanel"
        tabindex="0"
        :aria-labelledby="`hero-tab-${i}`"
      ><span
        v-for="(line, n) in screen.lines"
        :key="n"
        :class="[`is-${line.kind}`, { 'sws-log': line.kind === 'log' }]"
        :style="{ '--i': n }"
      ><span v-if="line.kind === 'command'" class="sws-t-prompt">$ </span><span v-for="([text, style], t) in line.tokens" :key="t" :class="style">{{ text }}</span>
</span></pre>
    </div>
  </figure>
</template>
