#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# Dockerfile: Build and verify the picker before packaging its Alpine runtime.
#

ARG PYTHON_TAG=3.15-alpine@sha256:f45f653bdb4fe612ace86462b88f185fbcd54d2a000bff80be87fc09e1605732
ARG ALPINE_TAG=3.25@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
ARG IMAGE_VERSION=local

#
# Stage 1 validates the architecture-independent Python source and theme catalog on the builder.
#
FROM --platform=$BUILDPLATFORM python:${PYTHON_TAG} AS bundle
ARG IMAGE_VERSION
WORKDIR /opt/swatcharr
COPY swatcharr/ ./
RUN python -B app/server.py --help >/tmp/swatcharr-help && \
    grep -F -- --publish-dir /tmp/swatcharr-help >/dev/null && \
    test -x hooks/90-swatcharr.sh && test -x hooks/91-swatcharr.sh

#
# Record the bundle version for Stash and for generators that use the publication interface.
#
RUN python -B -c 'import json, os; from pathlib import Path; \
    path = Path("integrations/stash/swatcharr.yml"); \
    version = json.dumps(os.environ["IMAGE_VERSION"]); \
    path.write_text(path.read_text().replace("version: \"local\"\n", f"version: {version}\n", 1)); \
    Path("integrations/.publish-dir-v1").write_text(os.environ["IMAGE_VERSION"] + "\n")'

#
# Stage 2 ships Alpine's Python runtime and the verified bundle without pip or the build toolchain.
#
FROM alpine:${ALPINE_TAG}
ARG IMAGE_VERSION
ARG IMAGE_REVISION=unknown
LABEL org.opencontainers.image.title="Swatcharr" \
    org.opencontainers.image.description="Local theme picker and integration files for self-hosted web apps" \
    org.opencontainers.image.source="https://github.com/scottgigawatt/swatcharr" \
    org.opencontainers.image.licenses="Apache-2.0 AND MIT" \
    org.opencontainers.image.version="${IMAGE_VERSION}" \
    org.opencontainers.image.revision="${IMAGE_REVISION}"

#
# Python reads source with -B. Omit Alpine’s optional precompiled standard library.
# Create the writable selection directory. An asset export uses a separate mount.
#
RUN apk upgrade --no-cache && \
    apk add --no-cache python3 '!python3-pyc' && \
    install -d -o 1000 -g 1000 /state
COPY --from=bundle /opt/swatcharr /opt/swatcharr
ARG RELEASE_TAG
ENV SWATCHARR_BUILD_VERSION="${IMAGE_VERSION}" SWATCHARR_RELEASE_TAG="${RELEASE_TAG}"
USER 1000:1000
EXPOSE 8080
ENTRYPOINT ["python3", "-B", "/opt/swatcharr/app/server.py"]
