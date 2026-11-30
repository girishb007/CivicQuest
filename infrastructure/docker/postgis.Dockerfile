FROM golang:1.25.13-bookworm AS gosu-build
RUN CGO_ENABLED=0 go install github.com/tianon/gosu@1.19

FROM postgres:16-bookworm
COPY --from=gosu-build /go/bin/gosu /usr/local/bin/gosu
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-16-postgis-3 postgresql-16-postgis-3-scripts && rm -rf /var/lib/apt/lists/*
RUN gosu --version && gosu nobody true
