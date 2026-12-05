---
outline: deep
---

# Image Format Negotiation

**`SWS`** can serve a smaller [AVIF](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Image_types#avif_image) or [WebP](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Image_types#webp_image) version of a JPEG, PNG or GIF image to clients that support it, from the same URL. No `<picture>` markup or rewrite rules are needed.

The HTTP methods supported are `GET` and `HEAD`.

This feature is disabled by default and can be controlled by the boolean `--image-negotiation` option or the equivalent [SERVER_IMAGE_NEGOTIATION](../configuration/env#server-image-negotiation) env.

## How it works

Store each variant next to its original, named after it with the format extension appended:

```
public/
├── photo.jpg
├── photo.jpg.avif
├── photo.jpg.webp
├── logo.png
└── logo.png.webp
```

For a request to a `.jpg`, `.jpeg`, `.png` or `.gif` file, SWS checks the [`Accept`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept) header and serves the first variant found on disk:

1. `photo.jpg.avif` when the client accepts `image/avif`
2. `photo.jpg.webp` when the client accepts `image/webp`
3. `photo.jpg` otherwise

The response carries the variant's `Content-Type` (`image/avif` or `image/webp`) and `ETag`, and byte ranges apply to the variant. The URL stays the same, so there is no redirect.

**Important**: Only a format the client names counts. `image/*` and `*/*` are also sent by clients that can't decode AVIF or WebP, so they don't trigger the negotiation.

### Rules

- **Weights:** `q` weights are honored. `image/avif;q=0` excludes AVIF, and a format the client weights lower than the original (e.g. `image/png, image/webp;q=0.5` for a PNG) is skipped. On equal weights AVIF wins, then WebP.
- **The original must exist:** a variant whose original is missing is never served, and the request returns `404` as usual.
- **Fallback:** a variant that can't be served (for example a symlink while [`--follow-symlinks`](follow-symlinks.md) is off) falls back to the original.
- **Naming:** only appended names are supported (`photo.jpg.webp`, not `photo.webp`), like the [pre-compressed](compression-static.md) `.br`/`.gz`/`.zst` files. This keeps `photo.jpg` and `photo.png` from both claiming `photo.webp`.

### Caching

Since the same URL can return different formats, every `GET` and `HEAD` response for a `.jpg`, `.jpeg`, `.png` or `.gif` path carries `Vary: Accept` while the feature is enabled, whether a variant exists or not. Shared caches and CDNs then store each format separately.

[Cache-Control](cache-control-headers.md) headers follow the requested URL (`.jpg`). [Custom headers](custom-http-headers.md) match both the requested URL and the variant served, so a `**/*.jpg` entry and a `**/*.avif` entry both apply to `photo.jpg` served as AVIF.

## Usage examples

### Basic usage

Start the server with image negotiation enabled:

```sh
static-web-server --root ./public --image-negotiation
```

Request the same image with different `Accept` headers:

```sh
# Chrome, Edge and Firefox send image/avif
curl -I -H "Accept: image/avif,image/webp,image/*,*/*;q=0.8" http://localhost:8080/photo.jpg
# HTTP/1.1 200 OK
# content-type: image/avif
# vary: accept, accept-encoding

# A client that only names WebP
curl -I -H "Accept: image/webp,*/*" http://localhost:8080/photo.jpg
# content-type: image/webp

# Any other client
curl -I http://localhost:8080/photo.jpg
# content-type: image/jpeg
```

### With environment variable

```sh
export SERVER_IMAGE_NEGOTIATION=true
static-web-server --root ./public
```

### Configuration file

```toml
[general]
root = "./public"
image-negotiation = true
```

## Creating the variants

Any encoder works as long as the output is named `<original>.avif` or `<original>.webp`. For example, with [`avifenc`](https://github.com/AOMediaCodec/libavif) and [`cwebp`](https://developers.google.com/speed/webp/docs/cwebp):

```sh
avifenc photo.jpg photo.jpg.avif
cwebp photo.jpg -o photo.jpg.webp
```

Or for a whole directory tree:

```sh
find ./public -type f \( -name '*.jpg' -o -name '*.jpeg' -o -name '*.png' \) | while read -r img; do
  avifenc "$img" "$img.avif"
  cwebp -quiet "$img" -o "$img.webp"
done
```

Providing only one of the two formats is fine: SWS serves whichever variant exists and the client accepts.

> [!TIP] Animated GIFs
>
> For an animated GIF, create the WebP variant with [`gif2webp`](https://developers.google.com/speed/webp/docs/gif2webp) (`gif2webp anim.gif -o anim.gif.webp`), which keeps the animation.
