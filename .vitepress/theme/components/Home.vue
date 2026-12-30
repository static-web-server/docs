<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { data as release } from '../release.data'
import BenchmarkChart from './BenchmarkChart.vue'
import ConfigBuilder from './ConfigBuilder.vue'
import CopyButton from './CopyButton.vue'
import HeroCog from './HeroCog.vue'
import HomeIcon, { type IconName } from './HomeIcon.vue'
import RequestExplorer from './RequestExplorer.vue'
import WhyStory from './WhyStory.vue'

// Startup log shown in the hero terminal, one JSON object per line
const LOG = [
  { timestamp: '2026-06-12T11:38:03.543447Z', level: 'INFO', message: 'starting Static Web Server', name: 'static-web-server', version: '2.43.0', target: 'static_web_server::server' },
  { timestamp: '2026-06-12T11:38:03.544833Z', level: 'INFO', message: 'log level', log_level: 'info', target: 'static_web_server::server' },
  { timestamp: '2026-06-12T11:38:03.545077Z', level: 'INFO', message: 'server bound to tcp socket', addr: '[::]:8787', target: 'static_web_server::server::listener' },
]

const PLATFORMS = [
  { name: 'Linux', icon: 'linux' },
  { name: 'macOS', icon: 'macos' },
  { name: 'Windows', icon: 'windows' },
  { name: 'FreeBSD', icon: 'freebsd' },
  { name: 'NetBSD', icon: 'netbsd' },
  { name: 'Android', icon: 'android' },
  { name: 'Docker', icon: 'docker' },
]

const INDEX: { title: string; icon: IconName; items: [name: string, page: string, text: string][] }[] = [
  {
    title: 'Serving',
    icon: 'folder',
    items: [
      ['Directory listing', 'directory-listing', 'HTML or JSON'],
      ['Memory cache', 'memory-cache', 'keeps often requested files in RAM'],
      ['Index files', 'multiple-index-files', 'more than one name to try'],
      ['CORS', 'cors', 'allowed origins and headers'],
      ['Error pages', 'error-pages', 'your own 404 and 50x HTML'],
    ],
  },
  {
    title: 'Routing',
    icon: 'route',
    items: [
      ['Redirects', 'url-redirects', '301 or 302, matched by glob'],
      ['Rewrites', 'url-rewrites', 'same matching, no redirect'],
      ['Virtual hosts', 'virtual-hosting', 'a root folder per host name'],
      ['Trailing slash', 'trailing-slash-redirect', 'redirect for folders'],
      ['HTTP to HTTPS', 'http-https-redirect', 'redirect to the TLS port'],
    ],
  },
  {
    title: 'Security',
    icon: 'lock',
    items: [
      ['TLS', 'tls', 'certificate and key from files'],
      ['FIPS builds', 'tls#fips-validated-cryptography', 'for Linux, amd64 and arm64'],
      ['Basic auth', 'basic-authentication', 'one user, bcrypt password'],
      ['Custom headers', 'custom-http-headers', 'set per path'],
      ['Connection limit', 'max-connections', 'caps open connections'],
    ],
  },
  {
    title: 'Operations',
    icon: 'sliders',
    items: [
      ['Metrics', 'metrics', 'Prometheus format'],
      ['Maintenance mode', 'maintenance-mode', 'one page for every request'],
      ['Graceful shutdown', 'graceful-shutdown', 'finishes open requests first'],
      ['Unix sockets', 'unix-domain-socket', 'for use behind a proxy'],
      ['Windows service', 'windows-service', 'install and uninstall commands'],
    ],
  },
]

const INSTALL = `curl --proto '=https' --tlsv1.2 -sSfL https://get.static-web-server.net | SWS_INSTALL_VERSION=${release.version} sh`
const DOCKER = `docker run --rm -p 8080:8080 -v "$PWD:/public" -w /public \\
  ghcr.io/static-web-server/static-web-server:${release.version}`

const artPaused = ref(false)

const root = ref<HTMLElement | null>(null)
let observer: IntersectionObserver | undefined

// Fade sections in as they arrive. Only what is still below the fold is hidden.
onMounted(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
  observer = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting) continue
      target.setAttribute('data-reveal', 'in')
      observer?.unobserve(target)
    }
  }, { rootMargin: '0px 0px -6% 0px' })
  for (const el of root.value?.querySelectorAll('[data-reveal]') ?? []) {
    if (el.getBoundingClientRect().top < window.innerHeight) continue
    el.setAttribute('data-reveal', 'wait')
    observer.observe(el)
  }
})

onUnmounted(() => observer?.disconnect())
</script>

<template>
  <div ref="root" class="sws-page">
    <main>
      <!-- HERO -->
      <section id="top" class="sws-hero">
        <div class="sws-container sws-hero-grid">
          <div class="sws-hero-text">
            <h1>Static content delivery with speed &amp; reliability</h1>

            <p class="sws-lead">
              Deliver static websites confidently with a modern and Open Source web server designed for
              secure, efficient, and reliable deployments across platforms.
            </p>

            <div class="sws-actions">
              <a class="sws-btn sws-btn-primary" href="#install">Get started</a>
              <a class="sws-btn sws-btn-ghost" href="https://github.com/static-web-server/static-web-server"
                target="_blank" rel="noopener">
                <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="currentColor">
                  <path
                    d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.1.79-.25.79-.56v-2c-3.2.69-3.87-1.54-3.87-1.54-.53-1.34-1.29-1.7-1.29-1.7-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.2 1.77 1.2 1.04 1.78 2.72 1.27 3.38.97.1-.76.4-1.27.73-1.56-2.55-.29-5.24-1.28-5.24-5.7 0-1.26.45-2.29 1.2-3.1-.12-.3-.52-1.48.11-3.09 0 0 .97-.31 3.18 1.18a11 11 0 0 1 5.8 0c2.2-1.49 3.18-1.18 3.18-1.18.63 1.61.23 2.79.11 3.09.75.81 1.2 1.84 1.2 3.1 0 4.43-2.69 5.41-5.25 5.69.41.36.78 1.06.78 2.14v3.18c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z" />
                </svg>
                GitHub
              </a>
            </div>

            <ul class="sws-meta">
              <li>No dependencies</li>
              <li>MIT / Apache-2.0</li>
            </ul>
          </div>

          <div class="sws-hero-art">
            <HeroCog :paused="artPaused" />
            <figure class="sws-window sws-ink">
              <figcaption class="sws-window-bar">~/site — static-web-server</figcaption>
              <pre
                class="sws-code sws-terminal"
                tabindex="0"
                role="region"
                aria-label="Terminal startup log"><span class="sws-t-prompt">$</span> <span class="sws-t-cmd">static-web-server</span> <span class="sws-t-flag">--port=</span><span class="sws-t-num">8080</span> <span class="sws-t-flag">--root=</span><span class="sws-t-str">./public</span> <span class="sws-t-flag">--log=</span><span class="sws-t-str">info</span>
<span v-for="(entry, i) in LOG" :key="i" class="sws-log" :style="{ '--i': i }">{<template v-for="(value, key, n) in entry" :key="key">{{ n ? ',' : '' }}"{{ key }}":<span :class="{ 'sws-t-ok': key === 'level', 'sws-t-strong': key === 'message' }">"{{ value }}"</span></template>}
</span></pre>
            </figure>
            <button
              class="sws-art-toggle"
              type="button"
              :aria-label="artPaused ? 'Play animations' : 'Pause animations'"
              @click="artPaused = !artPaused"
            >
              <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
                <path v-if="artPaused" d="M8 5.5v13l10.5-6.5z" />
                <path v-else d="M9 6v12M15 6v12" />
              </svg>
            </button>
          </div>
        </div>
      </section>

      <!-- WHY -->
      <section id="why" class="sws-section sws-ruled">
        <div class="sws-container">
          <header class="sws-head" data-reveal>
            <h2>Why SWS?</h2>
            <p class="sws-sub">SWS only serves files. It does not run scripts or act as a proxy for your app, and that keeps it small, safe and easy to look after.</p>
          </header>
          <WhyStory />
        </div>
      </section>

      <!-- DEFAULTS -->
      <section id="defaults" class="sws-section sws-ruled">
        <div class="sws-container">
          <header class="sws-head" data-reveal>
            <h2>Safe defaults, no config file</h2>
            <p class="sws-sub">Run it in a folder with no flags and all of this is already on. You can change most of it or turn it off.</p>
          </header>

          <div class="sws-defaults" data-reveal>
            <h3>Security</h3>
            <dl>
              <div>
                <dt><HomeIcon name="hidden" /><a href="/v3/features/include-hidden">Private files</a></dt>
                <dd>Dotfiles such as <code>.env</code> and <code>.git</code> return 404. Symlinks return 403, so nobody gets out of the root folder through one.</dd>
              </div>
              <div>
                <dt><HomeIcon name="shield" /><a href="/v3/features/security-headers">Security headers</a></dt>
                <dd><code>nosniff</code>, <code>X-Frame-Options</code>, <code>Referrer-Policy</code> and <code>frame-ancestors</code> with every file. HSTS too when TLS is on.</dd>
              </div>
              <div>
                <dt><HomeIcon name="folder" /><a href="/v3/features/directory-listing">Folder listing</a></dt>
                <dd>Off. A folder without an index file returns 404, so its content stays private.</dd>
              </div>
              <div>
                <dt><HomeIcon name="clock" /><a href="/v3/features/idle-timeout">Limits</a></dt>
                <dd>Idle connections are closed after 30 seconds, and request headers over 16 KB get a 431.</dd>
              </div>
            </dl>
            <h3>Delivery</h3>
            <dl>
              <div>
                <dt><HomeIcon name="compress" /><a href="/v3/features/compression">Compression</a></dt>
                <dd>Text is sent as zstd, Brotli, gzip or deflate, whichever the client prefers. If <code>app.js.br</code> is already on disk, that file is used.</dd>
              </div>
              <div>
                <dt><HomeIcon name="download" /><a href="/v3/features/cache-control-headers">Caching</a></dt>
                <dd>Scripts, styles, fonts and images can be cached for a year, so give them hashed names. HTML is checked on each visit and gets a 304 if nothing changed.</dd>
              </div>
              <div>
                <dt><HomeIcon name="link" /><a href="/v3/features/trailing-slash-redirect">Page URLs</a></dt>
                <dd><code>/guide/setup</code> finds <code>guide/setup.html</code>. A folder URL without its slash is redirected.</dd>
              </div>
              <div>
                <dt><HomeIcon name="log" /><a href="/v3/features/logging">Logs</a></dt>
                <dd>One JSON object per line, errors only. Client IP addresses are left out unless you ask for them.</dd>
              </div>
            </dl>
          </div>
        </div>
      </section>

      <!-- FEATURES -->
      <section id="features" class="sws-section sws-alt">
        <div class="sws-container">
          <header class="sws-head" data-reveal>
            <h2>Ten requests and what comes back</h2>
            <p class="sws-sub">Pick a request to see how SWS answers it.</p>
          </header>
          <RequestExplorer />
        </div>
      </section>

      <!-- CONFIG -->
      <section id="config" class="sws-section">
        <div class="sws-container">
          <ConfigBuilder>
            <h2>Use a file, flags or environment variables</h2>
            <p class="sws-sub">
              Switch on what you need and copy the result. If you mix the three, the file wins.
              <a class="sws-link" href="/v3/configuration/file">All options</a>
            </p>
          </ConfigBuilder>
        </div>
      </section>

      <!-- BENCHMARKS -->
      <section id="benchmarks" class="sws-section sws-alt">
        <div class="sws-container">
          <header class="sws-head" data-reveal>
            <h2>How fast is it?</h2>
            <p class="sws-sub">
              SWS is in the middle of the field: behind lighttpd and nginx, ahead of Ferron and Caddy when files are
              sent as they are. It needs only a few MB of memory for that.
            </p>
          </header>
          <BenchmarkChart />
        </div>
      </section>

      <!-- MORE FEATURES -->
      <section id="more" class="sws-section">
        <div class="sws-container">
          <header class="sws-head" data-reveal>
            <h2>What else it does</h2>
            <p class="sws-sub">Each one has a docs page with the option name and an example.</p>
          </header>
          <div class="sws-index" data-reveal>
            <section v-for="{ title, icon, items } in INDEX" :key="title">
              <h3><HomeIcon :name="icon" />{{ title }}</h3>
              <ul>
                <li v-for="[name, page, text] in items" :key="page">
                  <a :href="`/v3/features/${page}`">{{ name }}</a>
                  <span>{{ text }}</span>
                </li>
              </ul>
            </section>
          </div>
        </div>
      </section>

      <!-- PLATFORMS -->
      <section class="sws-section sws-ruled">
        <div class="sws-container">
          <header class="sws-head" data-reveal>
            <h2>Where it runs</h2>
            <p class="sws-sub">Every release has ready-made binaries and Docker images.</p>
          </header>

          <ul class="sws-ruled-grid sws-platforms" aria-label="Supported platforms" data-reveal>
            <li v-for="{ name, icon } in PLATFORMS" :key="icon">
              <span class="sws-platform-icon" :style="{ '--icon': `url(/assets/${icon}.svg)` }" aria-hidden="true"></span>
              {{ name }}
            </li>
          </ul>

          <p class="sws-note">
            Binaries for <code>x86</code>, <code>x86_64</code>, <code>ARM</code> and <code>ARM64</code>, plus
            <a class="sws-link" href="/v3/platforms-architectures">a few others</a>.
            Docker images based on <code>scratch</code>, <code>Alpine</code> and <code>Debian</code>.
          </p>
        </div>
      </section>

      <!-- INSTALL -->
      <section id="install" class="sws-section sws-install sws-ink">
        <div class="sws-container">
          <header class="sws-head sws-center" data-reveal>
            <h2>Install v3</h2>
            <p class="sws-sub">
              v3 is still a beta. If you need the stable release, use
              <a class="sws-link" href="/v2/download-install">v2</a>.
            </p>
          </header>

          <p class="sws-install-prompt sws-center"><HomeIcon name="terminal" /><span>On Linux or BSD, into <code>/usr/local/bin</code></span></p>
          <div class="sws-install-line" data-reveal role="group" aria-label="Install script">
            <pre class="sws-code" tabindex="0">{{ INSTALL }}</pre>
            <CopyButton :text="INSTALL" label="Copy install command" />
          </div>

          <p class="sws-install-prompt sws-center"><HomeIcon name="container" />With Docker, from the folder you want to serve</p>
          <div class="sws-install-line" data-reveal role="group" aria-label="Docker">
            <pre class="sws-code" tabindex="0">{{ DOCKER }}</pre>
            <CopyButton :text="DOCKER" label="Copy Docker command" />
          </div>

          <div class="sws-actions sws-center">
            <a class="sws-btn sws-btn-primary" href="/v3/">Read the docs</a>
            <a class="sws-btn sws-btn-ghost" href="/v3/download-install">All downloads</a>
          </div>
        </div>
      </section>
    </main>

    <!-- FOOTER -->
    <footer class="sws-footer">
      <div class="sws-container sws-footer-row">
        <a class="sws-brand" href="#top" aria-label="Static Web Server — home">
          <img class="sws-logo sws-logo-dark" src="/assets/sws_white.svg" alt="" width="24" height="24" />
          <img class="sws-logo sws-logo-light" src="/assets/sws.svg" alt="" width="24" height="24" />
          <span>Static Web Server</span>
        </a>

        <nav class="sws-footer-nav" aria-label="Footer">
          <a href="/v3/">Docs</a>
          <a href="https://github.com/static-web-server/static-web-server" target="_blank" rel="noopener">GitHub</a>
          <a href="/v3/download-install/">Releases</a>
          <a href="https://hub.docker.com/r/joseluisq/static-web-server" target="_blank" rel="noopener">Docker Hub</a>
          <a href="https://crates.io/crates/static-web-server" target="_blank" rel="noopener">Crates.io</a>
          <a href="https://discord.gg/VWvtZeWAA7" target="_blank" rel="noopener">Discord</a>
        </nav>

        <p class="sws-footer-meta">
          Copyright &copy; 2019-2026 <a href="https://static-web-server.net" target="_blank"
            rel="noopener">Static Web Server</a> | Dual-licensed
          <a href="https://github.com/static-web-server/static-web-server/blob/master/LICENSE-MIT" target="_blank"
            rel="noopener">MIT</a> /
          <a href="https://github.com/static-web-server/static-web-server/blob/master/LICENSE-APACHE" target="_blank"
            rel="noopener">Apache-2.0</a>.
        </p>
      </div>
    </footer>

  </div>
</template>
