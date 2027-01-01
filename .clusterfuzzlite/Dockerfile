#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# Dockerfile: Build Swatcharr's Python fuzz targets with ClusterFuzzLite.
#

#
# Stage 1 of 1: Build Swatcharr's Python fuzz targets with the official
# ClusterFuzzLite builder. The digest keeps the toolchain deterministic while
# Renovate tracks future updates.
#
FROM gcr.io/oss-fuzz-base/base-builder-python:v1@sha256:305dcef4d002898941a92580ab0014cacecf6a6ea368abc9a9707cbf979e1c9d

#
# Package only the picker and its palette test. Operator state and local tools
# stay outside this development image.
#
WORKDIR ${SRC}/swatcharr
COPY docker/swatcharr/app/server.py docker/swatcharr/app/catalog.js ./docker/swatcharr/app/
COPY test/fuzz/ ./test/fuzz/
COPY .clusterfuzzlite/build.sh ${SRC}/build.sh
