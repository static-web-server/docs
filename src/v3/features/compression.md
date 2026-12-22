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
- the [concurrency limit](#concurrency-limit) is reached, when one is set.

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

Each compressed response keeps its own encoder in memory until the response is sent. SWS sizes the `Brotli` and `Zstandard` encoders to the response `Content-Length`, so a small file needs far less memory than a large one. Their window, the part of the file searched for repeated content, is at most:

- `Brotli`: `2 MiB` at `default` and `4 MiB` at `best`.
- `Zstandard`: `2 MiB` at `default` and `8 MiB` at `best`, the largest window an HTTP client has to support ([RFC 9659](https://datatracker.ietf.org/doc/html/rfc9659)).

Approximate memory of one encoder, by file size:

| Algorithm     | Level     | 64 KiB    | 1 MiB      | 8 MiB or more |
| ------------- | --------- | --------- | ---------- | ------------- |
| Gzip, Deflate | any       | `0.3 MiB` | `0.3 MiB`  | `0.3 MiB`     |
| Brotli        | `fastest` | `0.3 MiB` | `0.3 MiB`  | `0.3 MiB`     |
| Brotli        | `default` | `1.8 MiB` | `12 MiB`   | `23 MiB`      |
| Brotli        | `best`    | `6 MiB`   | `42 MiB`   | `81 MiB`      |
| Zstandard     | `fastest` | `0.5 MiB` | `1.3 MiB`  | `1.3 MiB`     |
| Zstandard     | `default` | `1.2 MiB` | `2.5 MiB`  | `3.5 MiB`     |
| Zstandard     | `best`    | `1.9 MiB` | `18.5 MiB` | `138 MiB`     |

The values were measured on source code files and vary with the content.

> [!WARNING] Large files at `best`
>
> By default, nothing limits the size or the number of responses compressed at the same time. With `--compression-level best`, ten clients downloading files of `8 MiB` can take more than `1 GiB` of memory. Set the limits below, or serve large files [pre-compressed](compression-static.md).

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

The `--compression-max-concurrent` option or the equivalent [SERVER_COMPRESSION_MAX_CONCURRENT](../configuration/env#server-compression-max-concurrent) env sets how many responses SWS compresses on the fly at the same time, across all connections. The default is `0`, which means no limit.

Here is an example that compresses at most `16` responses at the same time.

```sh
static-web-server -d ./public/ --compression-max-concurrent 16
```

Or in the [configuration file](../configuration/file.md):

```toml
[general]
compression-max-concurrent = 16
```

- A compressed response counts toward the limit until it is sent or its connection closes, so a slow download of a large file counts for as long as it lasts.
- Once the limit is reached, new responses don't wait: they are sent uncompressed, and SWS logs it at `debug` level. A low limit saves memory and CPU but uses more bandwidth under load.
- A cache in front of SWS can store such an uncompressed response and keep serving it until it expires.
- `HEAD` requests don't count. While the limit is reached, they get the headers of the uncompressed response, as a `GET` would at that moment.
- [Pre-compressed files](compression-static.md) and other responses that SWS doesn't compress on the fly don't count.

> [!TIP] Choosing values
>
> Used together, the limits cap the memory of on-the-fly compression: multiply the [memory of one encoder](#memory-use) at the size limit by the concurrency limit. For example, with `--compression-max-size 1048576` and `--compression-max-concurrent 16` at the `default` level, that is `16` times `12 MiB`, or about `200 MiB`.
