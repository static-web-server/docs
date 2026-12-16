---
outline: deep
---

# Error Pages

**`SWS`** provides custom HTML error pages for the HTTP `404` and `50x` status errors.

This feature is enabled by default and can be controlled either by the string `--page404` ([SERVER_ERROR_PAGE_404](./../configuration/env.md#server-error-page-404)) or the `--page50x` ([SERVER_ERROR_PAGE_50X](./../configuration/env.md#server-error-page-50x)) arguments.

> [!INFO] Tip
>
> Either `--page404` and `--page50x` have defaults (optional values) so they can be specified or omitted as required.

Below is an example of how to customize those HTML pages.

```sh
static-web-server \
    --port 8080 \
    --root ./public \
    --page404 ./my-page-404.html \
    --page50x ./my-page-50x.html
```

## Default `.html` suffixes

If a page does not exist at the specified path, **SWS** will attempt to serve a page with the same path but with an `.html` suffix. For example, if `--page404` is set to `./my-page-404` and that file does not exist, **SWS** will look for `./my-page-404.html` and serve it if found. This allows for convenient configuration without needing to specify the `.html` extension if your error pages are named with that suffix.

## Fallback Page for use with Client Routers

It is possible to provide a HTML file to be used as fallback page when `GET` request paths dont exist.
The fallback page will be served with a `200` status code, useful when using client routers like `React Router` or similar.
If the path is not specified or simply doesn't exist then this feature will not be activated.

> [!INFO] The fallback page path is not relative to the root
>
> The fallback page is an independent path, so provide a valid relative or absolute path. It must resolve inside the root directory, after following `..` and symlinks, or SWS fails at startup.

It can be set with the `SERVER_FALLBACK_PAGE` environment variable or with the CLI argument `--page-fallback`.

```sh
static-web-server \
    --port 8080 \
    --root ./public \
    --page-fallback ./public/index.html
```

### Missing assets keep their 404

The fallback page replaces a `404` only for page navigations, so missing assets like `/favicon.ico` or `/assets/app.js` still respond `404`. A request counts as an asset when:

- its `Sec-Fetch-Dest` header is present and is not `document`, `iframe` or `frame`, or
- without that header, its path has a known non-HTML file extension and its `Accept` header does not list `text/html` or `application/xhtml+xml` (a `*/*` wildcard does not count).

Browsers are unaffected, since navigations send `Sec-Fetch-Dest: document` or `Accept: text/html`. Other clients requesting a client route with a dotted last segment, like `/search/example.com` with `Accept: */*`, get a `404`.
