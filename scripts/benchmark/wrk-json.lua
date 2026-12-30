-- Prints the wrk result as one JSON line.
function done(summary, latency, requests)
  io.write(string.format(
    'JSON{"requests":%d,"durationUs":%d,"bytes":%d,"p50Us":%d,"p99Us":%d,"maxUs":%d,' ..
    '"errConnect":%d,"errRead":%d,"errWrite":%d,"errTimeout":%d,"errStatus":%d}\n',
    summary.requests, summary.duration, summary.bytes,
    latency:percentile(50), latency:percentile(99), latency.max,
    summary.errors.connect, summary.errors.read, summary.errors.write,
    summary.errors.timeout, summary.errors.status))
end
