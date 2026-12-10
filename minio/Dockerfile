FROM golang:1.24-alpine AS build

ARG MINIO_RELEASE=RELEASE.2025-10-15T17-29-55Z

RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    version="$(printf '%s' "$MINIO_RELEASE" | sed 's/^RELEASE\.//; s/T\([0-9][0-9]\)-\([0-9][0-9]\)-/T\1:\2:/')" && \
    CGO_ENABLED=0 GOBIN=/out go install -trimpath \
      -ldflags "-s -w -X github.com/minio/minio/cmd.ReleaseTag=$MINIO_RELEASE -X github.com/minio/minio/cmd.Version=$version" \
      "github.com/minio/minio@$MINIO_RELEASE"

FROM alpine:3.22

COPY --from=build /out/minio /usr/local/bin/minio

EXPOSE 9000
ENTRYPOINT ["minio"]
CMD ["server", "/data"]
