---
outline: deep
---

# Compression

**`SWS`** provides [`Gzip`](https://datatracker.ietf.org/doc/html/rfc1952), [`Deflate`](https://datatracker.ietf.org/doc/html/rfc1950), [`Brotli`](https://www.ietf.org/rfc/rfc7932.txt) and [`Zstandard` (zstd)](https://datatracker.ietf.org/doc/html/rfc8878) compression of HTTP responses on the fly (dynamically).

This feature is enabled by default and can be controlled by the boolean `-x, --compression` option or the equivalent [SERVER_COMPRESSION](../configuration/env#server-compression) env.

> [!TIP] Independent from static compression
>
> Dynamic (on-the-fly) compression operates **independently** from [pre-compressed files serving](compression-static.md). Both features can be enabled individually or combined: static compression is tried first (zero CPU cost), and if no pre-compressed variant is found, dynamic compression kicks in automatically.

```sh
static-web-server --port 8080 --root ./my-public-dir --compression
```

## Choice of compression algorithm

The compression algorithm is determined by the [`Accept-Encoding`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Accept-Encoding) header and the compression support built into SWS. By default SWS builds with support for `Gzip`, `Deflate`, `Brotli` and `Zstandard` algorithms.

SWS honors the qualities specified by the client to choose the algorithm, and never uses one marked with `q=0`. In case of equal quality for several algorithms (or no qualities at all), the internal priority will be selected according to this list:

1. `Zstandard`
2. `Brotli`
3. `Gzip`
4. `Deflate`

## When responses are not compressed

SWS sends a response uncompressed when:

- its MIME type is not in the [list below](#mime-types-compressed),
- it is smaller than `200` bytes, where compression saves little,
- it is partial content (`206` or a `Content-Range` header), so byte ranges stay valid,
- it has no content (`1xx`, `204`, `304` or an empty body),
- its `Content-Length` is above the [size limit](#size-limit), when one is set,
- all [encoder slots](#concurrency-limit) are busy, when a limit is set.

A `HEAD` response gets the same `Content-Encoding` and `Vary` headers as the matching `GET`.

## MIME types compressed

Compression is only applied to files with the MIME types listed below, indicating text and similarly well compressing formats.

- `text/*`
- Application types that are essentially text/structured data.
  - `application/csv`
  - `application/graphql`
  - `application/javascript`
  - `application/json`
  - `application/rtf`
  - `application/sql`
  - `application/x-yaml`
  - `application/xml`
  - `application/yaml`
- Binary types that are not text but considered compressible.
  - `application/wasm`
  - `application/font-sfnt`
  - `application/vnd.ms-fontobject`
  - `image/x-icon`
  - `image/vnd.microsoft.icon`

## Compression level

SWS allows selecting the compression level via `--compression-level` command line option or the equivalent [SERVER_COMPRESSION_LEVEL](../configuration/env#server-compression-level) env. The available values are `fastest`, `best` and `default`. `fastest` will result in the lowest CPU load but also the worst compression factor. `best` will attempt to compress the data as much as possible (not recommended with `Brotli` or `Zstandard` compression, will be very slow). `default` tries to strike a balance, choosing a compression level where compression factor is already fairly good but the CPU load is still low.

## Memory use

Each compressed response keeps its own encoder in memory until the response is sent. `Brotli` and `Zstandard` size their window to the response `Content-Length`, so a small file needs far less memory than a large one. The `Zstandard` window never exceeds `8 MiB`, the most an HTTP client has to accept ([RFC 9659](https://datatracker.ietf.org/doc/html/rfc9659)).

Approximate memory of one encoder, by file size:

| Algorithm     | Level     | 64 KiB    | 1 MiB      | 16 MiB or more |
| ------------- | --------- | --------- | ---------- | -------------- |
| Gzip, Deflate | any       | `0.3 MiB` | `0.3 MiB`  | `0.3 MiB`      |
| Brotli        | `fastest` | `0.3 MiB` | `0.3 MiB`  | `0.3 MiB`      |
| Brotli        | `default` | `1.8 MiB` | `12 MiB`   | `31 MiB`       |
| Brotli        | `best`    | `6 MiB`   | `42 MiB`   | `77 MiB`       |
| Zstandard     | `fastest` | `0.5 MiB` | `1.3 MiB`  | `1.3 MiB`      |
| Zstandard     | `default` | `1.2 MiB` | `2.5 MiB`  | `3.5 MiB`      |
| Zstandard     | `best`    | `1.9 MiB` | `18.5 MiB` | `138 MiB`      |

The values were measured on text files and vary with the content. The limits below bound this cost.

## Size limit

The `--compression-max-size` option or the equivalent [SERVER_COMPRESSION_MAX_SIZE](../configuration/env#server-compression-max-size) env sets the largest response, in bytes, that SWS compresses on the fly. Larger responses are sent uncompressed. The default is `0`, which means no limit.

Here is an example that compresses responses of up to `1 MiB`.

```sh
static-web-server -d ./public/ --compression-max-size 1048576
```

Or in the [configuration file](../configuration/file.md):

```toml
[general]
compression-max-size = 1048576
```

The limit is checked against the `Content-Length` of the response, for `GET` and `HEAD` alike. To still send large files compressed, store them [pre-compressed](compression-static.md): pre-compressed files are served as they are and are not affected by this limit.

## Concurrency limit

The `--compression-max-concurrent` option or the equivalent [SERVER_COMPRESSION_MAX_CONCURRENT](../configuration/env#server-compression-max-concurrent) env sets how many responses SWS compresses on the fly at the same time. The default is `0`, which means no limit.

Here is an example that runs at most `16` encoders at the same time.

```sh
static-web-server -d ./public/ --compression-max-concurrent 16
```

Or in the [configuration file](../configuration/file.md):

```toml
[general]
compression-max-concurrent = 16
```

- Each compressed response takes a slot until it is fully sent or its connection closes. A client that downloads slowly holds its slot for as long as the download lasts.
- When all slots are taken, new responses are sent uncompressed instead of waiting, and SWS logs it at `debug` level. A cache in front of SWS may keep such an uncompressed copy and serve it until it expires.
- A `HEAD` request takes no slot. While all slots are taken, it gets the headers of the uncompressed response, as a `GET` would at that moment.
- [Pre-compressed files](compression-static.md) and responses that are not compressed anyway take no slot.

> [!TIP] Choosing a value
>
> The size limit caps the memory of each encoder and the concurrency limit caps how many there are, so together they cap the memory of on-the-fly compression. For example, at the `default` level with `--compression-max-size 1048576`, one encoder takes at most about `12 MiB` (see [Memory use](#memory-use)), so `--compression-max-concurrent 16` keeps it under about `200 MiB`.
