# Blocking Threads Customization

**SWS** allows limiting the number of blocking threads powered by the [Tokio](https://tokio.rs/) runtime.

This feature can be controlled by the numeric `-b, --max-blocking-threads` option or the equivalent [SERVER_MAX_BLOCKING_THREADS](./../configuration/env.md#server-max-blocking-threads) env.

The value must be greater than `0`. SWS keeps one thread in the pool on top of this value, so a blocking task waits for a free thread instead of stopping the server when the OS refuses to start a new one (for example, at a cgroup `pids.max` limit).

Files on slow storage, such as NFS or FUSE, are also read on these threads, so the value limits how many of those reads run at once.

> [!INFO] WebAssembly
>
> We use `20` in [Wasm](https://webassembly.org/) by default and `512` in native environments (Tokio's default). See [Tokio ` max_blocking_threads` API](https://docs.rs/tokio/latest/tokio/runtime/struct.Builder.html#method.max_blocking_threads) for more details.

Below is an example.

```sh
static-web-server \
    --port 8080 \
    --root ./my-public-dir \
    --max-blocking-threads 20
```
