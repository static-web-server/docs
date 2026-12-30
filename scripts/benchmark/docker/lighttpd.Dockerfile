FROM alpine:3.25.1
RUN apk add --no-cache lighttpd=1.4.85-r0
CMD ["lighttpd", "-D", "-f", "/etc/lighttpd/lighttpd.conf"]
