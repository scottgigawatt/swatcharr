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
FROM gcr.io/oss-fuzz-base/base-builder-python:v1@sha256:4b1ece46fb65c8cf16b8bcb5231bdc7b07f81f842efe9cc3fa9f451501b8e5d6

#
# Package only the picker and its palette test. Operator state and local tools
# stay outside this development image.
#
WORKDIR ${SRC}/swatcharr
COPY docker/swatcharr/app/server.py docker/swatcharr/app/catalog.js ./docker/swatcharr/app/
COPY test/fuzz/ ./test/fuzz/
COPY .clusterfuzzlite/build.sh ${SRC}/build.sh
