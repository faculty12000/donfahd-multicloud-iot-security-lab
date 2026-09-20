FROM ghcr.io/opentofu/opentofu:1.12.0-minimal AS tofu
FROM alpine:3.23
RUN apk add --no-cache ca-certificates git
COPY --from=tofu /usr/local/bin/tofu /usr/local/bin/tofu
WORKDIR /workspace
ENTRYPOINT ["tofu"]
