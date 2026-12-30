---
title: Introduction
pageClass: sws-docs-intro
outline: deep
---

<script setup>
import DocsIntro from '@theme/components/DocsIntro.vue'
import { data as release } from '@theme/release.data'

const links = [
  { text: 'Quick Start', href: '/v3/quick-start', icon: 'play' },
  { text: 'Download', href: '/v3/download-install', icon: 'download' },
  { text: 'Docker', href: '/v3/features/docker', icon: 'container' },
]
</script>

<img src="/assets/sws.svg" alt="" width="136" height="136" />

# Static Web Server

A web server for static files, written in Rust. These are the docs of v3, which is still in beta.

<DocsIntro :links="links" :image="release.version" />

**Static Web Server (SWS)** is a fast and efficient, open-source web server for serving static files and web assets. Built with [Rust](https://www.rust-lang.org/), it combines high performance with memory safety. No garbage collector, no runtime overhead, just a single binary that runs everywhere.

SWS is designed to be **simple by default, powerful when needed**. You can point it at a folder and go with zero configuration, or tune every aspect through CLI flags, environment variables, or a TOML config file.

> [!INFO] Coming from v2?
>
> The [migration guide](./migration-guide.md) lists every breaking change and what to do about it.

## Features

### Protocols

| Feature                                                      | Description                                                    |
| ------------------------------------------------------------ | -------------------------------------------------------------- |
| [**HTTP/1**](./features/http1)                               | Full HTTP/1.1 protocol support with keep-alive and pipelining. |
| [**HTTP/2**](./features/http2)                               | Multiplexed, low-latency HTTP/2 serving for modern clients.    |
| [**TLS**](./features/tls)                                    | HTTPS via TLS 1.2/1.3 with custom certificate and key paths.   |
| [**HTTP to HTTPS Redirect**](./features/http-https-redirect) | Automatically redirect all HTTP traffic to HTTPS.              |
| [**HTTP Methods**](./features/http-methods)                  | Verify HTTP verbs supported (GET, POST, HEAD, etc.).           |

### Files and Routing

| Feature                                                           | Description                                                                                               |
| ----------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| [**Directory Listing**](./features/directory-listing)             | Optional file listing with sorting, JSON output, and directory downloads.                                 |
| [**Multiple Index Files**](./features/multiple-index-files)       | Fallback chain of index documents (`index.html`, `index.htm`, etc.).                                      |
| [**Error Pages**](./features/error-pages)                         | Replace the default 404/5xx pages with your own HTML files.                                               |
| [**URL Rewrites**](./features/url-rewrites)                       | Rewrite request paths with glob patterns, useful for clean URLs or SPA routing.                           |
| [**URL Redirects**](./features/url-redirects)                     | Redirect matching paths to new destinations with configurable status codes.                               |
| [**Trailing Slash Redirect**](./features/trailing-slash-redirect) | Enforce or remove trailing slashes on directory URLs.                                                     |
| [**Virtual Hosting**](./features/virtual-hosting)                 | Serve multiple domains from a single SWS instance by host header routing.                                 |
| [**Custom HTTP Headers**](./features/custom-http-headers)         | Inject arbitrary headers into every response.                                                             |
| [**Relative Root**](./features/use-relative-root)                 | Resolve the root on every request, so you can switch a symlinked root to a new release without a restart. |

### Compression and Caching

| Feature                                                       | Description                                                                                          |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| [**Compression**](./features/compression)                     | On-the-fly `gzip`, `deflate`, `brotli`, and `zstd` compression to shrink payloads.                   |
| [**Pre-compressed Files**](./features/compression-static)     | Serve `.gz`, `.br`, `.zst` files straight from disk.                                                 |
| [**Cache-Control Headers**](./features/cache-control-headers) | Customize browser caching policies per content type.                                                 |
| [**ETag**](./features/etag)                                   | Conditional requests with ETag headers for efficient revalidation.                                   |
| [**In-Memory Cache**](./features/memory-cache)                | Cache frequently accessed files in RAM with configurable TTL and capacity for even faster responses. |

### Content Types

| Feature                                                                     | Description                                                                                       |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| [**Image Format Negotiation**](./features/image-negotiation)                | Serve AVIF or WebP versions of JPEG, PNG and GIF images to clients that ask for them in `Accept`. |
| [**Markdown Content Negotiation**](./features/markdown-content-negotiation) | Serve Markdown sources to clients that ask for `text/markdown` in the `Accept` header.            |
| [**Default Charset for Text Responses**](./features/text-charset)           | Set a fallback charset (e.g. `utf-8`) for text-based content types.                               |

### Security and Access

| Feature                                                     | Description                                                                    |
| ----------------------------------------------------------- | ------------------------------------------------------------------------------ |
| [**Security Headers**](./features/security-headers)         | Hardened defaults for X-Content-Type-Options, CSP, HSTS, and more.             |
| [**Basic Authentication**](./features/basic-authentication) | Password-protect any directory with a single config line.                      |
| [**CORS**](./features/cors)                                 | Cross-Origin Resource Sharing with configurable origins, methods, and headers. |
| [**Include Hidden Files**](./features/include-hidden)       | Control whether dotfiles like `.htaccess` or `.env` are accessible.            |
| [**Follow Symlinks**](./features/follow-symlinks)           | Resolve symbolic links when serving files from the root directory.             |

### Connections and Threads

| Feature                                                                         | Description                                                            |
| ------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| [**Idle Connection Timeout**](./features/idle-timeout)                          | Close idle or stalled connections after a configurable timeout.        |
| [**Maximum Connections**](./features/max-connections)                           | Limit the number of connections served at the same time.               |
| [**Maximum Request Header Size**](./features/max-header-size)                   | Reject requests whose headers are larger than a configurable limit.    |
| [**IPv6-Only Host**](./features/ipv6-only)                                      | Keep the default `::` host IPv6-only and leave the port free for IPv4. |
| [**Unix Domain Socket**](./features/unix-domain-socket)                         | Listen on a UDS path for secure, low-latency local proxying.           |
| [**File Descriptor Socket Passing**](./features/file-descriptor-socket-passing) | Pass a pre-opened socket via FD for seamless hot-reload setups.        |
| [**Worker Threads**](./features/worker-threads)                                 | Tune the thread pool to balance latency and throughput.                |
| [**Blocking Threads**](./features/blocking-threads)                             | Reserve threads for blocking I/O to keep the event loop responsive.    |

### Operations

| Feature                                                               | Description                                                                             |
| --------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| [**Logging**](./features/logging)                                     | Structured JSON or human-readable text combined logs to stdout or a file.               |
| [**Health Endpoint**](./features/health-endpoint)                     | The `/livez` and `/readyz` routes for load balancer and orchestrator checks.            |
| [**Metrics**](./features/metrics)                                     | Prometheus-compatible metrics endpoint for monitoring and alerting.                     |
| [**Graceful Shutdown**](./features/graceful-shutdown)                 | Drain in-flight connections before stopping, zero dropped requests.                     |
| [**Maintenance Mode**](./features/maintenance-mode)                   | Display a custom maintenance page while you deploy updates.                             |
| [**Docker**](./features/docker)                                       | Official images on `scratch`, `Alpine`, and `Debian` for several architectures.         |
| [**Windows Service**](./features/windows-service)                     | Install SWS as a native Windows Service with `sc` or the installer.                     |
| [**Open in Browser**](./features/open-browser)                        | Open the server URL in the default web browser on startup.                              |
| [**Man Pages & Shell Completions**](./features/man-pages-completions) | Built-in `--help`, man page, and shell completions for Bash, Zsh, Fish, and PowerShell. |
