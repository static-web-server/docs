<script setup lang="ts">
import HomeIcon, { type IconName } from './HomeIcon.vue'
import { data as release } from '../release.data'
import { useTabs } from '../composables/tabs'

interface Recording {
  name: string
  icon: IconName
  /** curl arguments after `curl -i` */
  args: [flag: string, value: string][]
  path: string
  status: string
  headers: [name: string, value: string][]
  /** Size of the requested file and of the body that was sent, in bytes */
  size?: { from: string; disk: number; sent: number }
  note: string
  option?: string
  /** Rule in sws.toml that this answer needs */
  rule?: { table: string; keys: [key: string, value: string][] }
  link?: string
}

/*
 * Recorded with curl against the joseluisq/static-web-server:3.0.0-beta.7 image.
 * `headers` keeps the ones that matter for each case, values untouched; every
 * response also had the security headers, Vary, Last-Modified and Date.
 */
const RECORDED_WITH = '3.0.0-beta.7'
const RECORDINGS: Recording[] = [
  {
    name: 'A script, compressed',
    icon: 'code',
    args: [['-H', 'Accept-Encoding: gzip, deflate, br, zstd']],
    path: '/app.js',
    status: '200 OK',
    headers: [
      ['content-type', 'text/javascript'],
      ['content-encoding', 'br'],
      ['content-length', '53493'],
      ['cache-control', 'max-age=31536000'],
    ],
    size: { from: 'app.js', disk: 164475, sent: 53493 },
    note: 'There was an app.js.br next to app.js, so SWS sent that. Without one, it compresses the response on the fly.',
    link: '/v3/features/compression-static',
  },
  {
    name: 'A photo, as AVIF',
    icon: 'image',
    args: [['-H', 'Accept: image/avif,image/webp,*/*']],
    path: '/photo.jpg',
    status: '200 OK',
    headers: [
      ['content-type', 'image/avif'],
      ['content-length', '26259'],
      ['cache-control', 'max-age=31536000'],
      ['vary', 'accept, accept-encoding'],
    ],
    size: { from: 'photo.jpg', disk: 264857, sent: 26259 },
    note: 'The client accepts AVIF and photo.jpg.avif exists, so it gets the smaller file from the same URL. The HTML keeps a plain img tag.',
    option: '--image-negotiation',
    link: '/v3/features/image-negotiation',
  },
  {
    name: 'A page, as Markdown',
    icon: 'markdown',
    args: [['-H', 'Accept: text/markdown']],
    path: '/guide/compression',
    status: '200 OK',
    headers: [
      ['content-type', 'text/markdown; charset=utf-8'],
      ['content-length', '7590'],
      ['cache-control', 'no-cache'],
      ['vary', 'accept, accept-encoding'],
    ],
    size: { from: 'compression.html', disk: 63457, sent: 7590 },
    note: 'Browsers get the HTML. Scripts and LLM agents that ask for Markdown get the source file stored beside it.',
    option: '--accept-markdown',
    link: '/v3/features/markdown-content-negotiation',
  },
  {
    name: 'A page that has not changed',
    icon: 'check',
    args: [['-H', 'If-None-Match: W/"18f6116bfcc38ebb-f7e1"']],
    path: '/guide/compression',
    status: '304 Not Modified',
    headers: [
      ['etag', 'W/"18f6116bfcc38ebb-f7e1"'],
      ['cache-control', 'no-cache'],
    ],
    size: { from: 'compression.html', disk: 63457, sent: 0 },
    note: 'The client already has this version, so only headers go back. The ETag comes from the file size and modification time, so nothing is hashed.',
    link: '/v3/features/etag',
  },
  {
    name: 'A client-side route',
    icon: 'route',
    args: [['-H', 'Accept: text/html']],
    path: '/settings/profile',
    status: '200 OK',
    headers: [
      ['content-type', 'text/html; charset=utf-8'],
      ['cache-control', 'no-cache'],
    ],
    note: 'No file exists at that path, so SWS returns index.html and the app router takes over. A missing script or image still gets a 404.',
    option: '--page-fallback ./public/index.html',
    link: '/v3/features/error-pages',
  },
  {
    name: 'A rewritten path',
    icon: 'rewrite',
    args: [],
    path: '/docs/latest/setup',
    status: '200 OK',
    headers: [
      ['content-type', 'text/html; charset=utf-8'],
      ['content-length', '50'],
      ['cache-control', 'no-cache'],
    ],
    rule: { table: 'advanced.rewrites', keys: [['source', '/docs/latest/{**}'], ['destination', '/docs/v3/$1']] },
    note: 'SWS sends /docs/v3/setup.html, and the client keeps the URL it asked for. For the next version you change one line.',
    link: '/v3/features/url-rewrites',
  },
  {
    name: 'An old link, redirected',
    icon: 'redirect',
    args: [],
    path: '/blog/hello.php',
    status: '301 Moved Permanently',
    headers: [
      ['location', '/posts/hello'],
      ['content-length', '0'],
    ],
    rule: { table: 'advanced.redirects', keys: [['source', '/blog/{*}.php'], ['destination', '/posts/$1'], ['kind', '301']] },
    note: 'One rule covers all the old posts. A query string is carried over to the new address.',
    link: '/v3/features/url-redirects',
  },
  {
    name: 'A second site, by host name',
    icon: 'server',
    args: [['-H', 'Host: blog.example.com']],
    path: '/',
    status: '200 OK',
    headers: [
      ['content-type', 'text/html; charset=utf-8'],
      ['content-length', '48'],
      ['cache-control', 'no-cache'],
    ],
    rule: { table: 'advanced.virtual-hosts', keys: [['host', 'blog.example.com'], ['root', '/blogsite']] },
    note: 'Same server and port, other folder. Any other host name gets the main root.',
    link: '/v3/features/virtual-hosting',
  },
  {
    name: 'A part of a video',
    icon: 'play',
    args: [['-H', 'Range: bytes=0-1023']],
    path: '/video.mp4',
    status: '206 Partial Content',
    headers: [
      ['content-range', 'bytes 0-1023/5000000'],
      ['content-length', '1024'],
      ['content-type', 'video/mp4'],
      ['cache-control', 'max-age=31536000'],
    ],
    size: { from: 'video.mp4', disk: 5000000, sent: 1024 },
    note: 'Players ask for the part they need, so jumping to the middle of a video or resuming a download works.',
  },
  {
    name: 'A file that is not public',
    icon: 'lock',
    args: [],
    path: '/.env',
    status: '404 Not Found',
    headers: [
      ['content-type', 'text/html; charset=utf-8'],
      ['cache-control', 'no-cache'],
    ],
    note: 'The file is there, but SWS does not serve hidden files unless you turn that on. Symlinks are refused too.',
    link: '/v3/features/include-hidden',
  },
]

const { active, onKeydown } = useTabs(RECORDINGS.length)

const number = new Intl.NumberFormat('en-US')
</script>

<template>
  <div class="sws-explorer" data-reveal>
    <div class="sws-explorer-list" role="tablist" aria-label="Recorded requests" @keydown="onKeydown">
      <button
        v-for="(r, i) in RECORDINGS"
        :id="`request-tab-${i}`"
        :key="r.name"
        type="button"
        role="tab"
        :aria-selected="active === i"
        :aria-controls="`request-panel-${i}`"
        :tabindex="active === i ? 0 : -1"
        @click="active = i"
      ><HomeIcon :name="r.icon" />{{ r.name }}</button>
    </div>

    <!-- All panels share one grid cell, so switching never changes the height -->
    <div class="sws-explorer-panels sws-window sws-ink">
      <div
        v-for="(r, i) in RECORDINGS"
        :id="`request-panel-${i}`"
        :key="r.name"
        class="sws-explorer-panel"
        :class="{ 'is-active': active === i }"
        role="tabpanel"
        :aria-labelledby="`request-tab-${i}`"
      >
        <pre class="sws-code sws-terminal"><span class="sws-t-prompt">$</span> <span class="sws-t-cmd">curl</span> <span class="sws-t-flag">-i</span> <template v-for="[flag, value] in r.args" :key="value"><span class="sws-t-flag">{{ flag }}</span> <span class="sws-t-str">'{{ value }}'</span> </template>localhost:8080{{ r.path }}
<span class="sws-line is-status" style="--i: 0">HTTP/1.1 <span :class="r.status.startsWith('4') ? 'sws-t-num' : 'sws-t-ok'">{{ r.status }}</span>
</span><span v-for="([name, value], n) in r.headers" :key="name" class="sws-line" :style="{ '--i': n + 1 }"><span class="sws-t-key">{{ name }}</span>: {{ value }}
</span></pre>

        <div v-if="r.size" class="sws-bytes">
          <p><span>{{ r.size.from }} on disk</span> <span>{{ number.format(r.size.disk) }} bytes</span></p>
          <div class="sws-bytes-bar" aria-hidden="true"></div>
          <p><span>Body sent</span> <span>{{ number.format(r.size.sent) }} bytes</span></p>
          <div class="sws-bytes-bar is-sent" :style="{ '--share': r.size.sent / r.size.disk }" aria-hidden="true"></div>
        </div>

        <pre v-if="r.rule" class="sws-code sws-explorer-rule"><span class="sws-t-num">[[{{ r.rule.table }}]]</span><template v-for="[key, value] in r.rule.keys" :key="key">
<span class="sws-t-key">{{ key }}</span> = <span :class="isNaN(+value) ? 'sws-t-str' : 'sws-t-num'">{{ isNaN(+value) ? `"${value}"` : value }}</span></template></pre>

        <div class="sws-explorer-note">
          <p>{{ r.note }}</p>
          <p>
            <template v-if="r.option">Turn it on with <code>{{ r.option }}</code></template>
            <template v-else-if="r.rule">Needs this rule in <code>sws.toml</code></template>
            <template v-else>On by default</template>
            <a v-if="r.link" class="sws-link" :href="r.link" :aria-label="`Docs: ${r.name}`">Docs</a>
          </p>
        </div>
      </div>
    </div>
  </div>
  <p class="sws-caption">
    Recorded with curl against SWS {{ RECORDED_WITH }}<template v-if="release.version === RECORDED_WITH">, the current v3 release</template>.
    Headers are trimmed to the ones that matter for each case.
  </p>
</template>
