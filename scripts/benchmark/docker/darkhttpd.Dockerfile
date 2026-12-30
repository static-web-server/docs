FROM alpine:3.25.1
RUN apk add --no-cache darkhttpd=1.17-r0
ENTRYPOINT ["darkhttpd"]
