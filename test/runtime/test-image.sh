#!/bin/sh

#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# test-image.sh: Verify the real HTTP entrypoint and downstream integration payload.
#
# Usage: sh test/runtime/test-image.sh <image> [release-tag]
#

set -eu
image=${1:?Provide a Swatcharr image reference.}
release_tag=${2:-}

#
# The temporary filesystem is discarded with this container. Publish no host ports.
#
container=$(docker run -d --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
    --tmpfs /state:uid=1000,gid=1000,mode=0700 \
    --tmpfs /published:uid=1000,gid=1000,mode=0755 "$image" --publish-dir /published)
trap 'docker rm -f "$container" >/dev/null' EXIT
version=$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.version"}}' "$image")
docker exec "$container" python3 -B -c '
import json
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

for attempt in range(30):
    try:
        with urlopen("http://127.0.0.1:8080/api/catalog", timeout=2) as response:
            catalog = json.load(response)
            assert catalog["themes"]
            assert catalog["version"] == sys.argv[1]
            assert catalog["release_tag"] == sys.argv[2]
        break
    except URLError:
        if attempt == 29:
            raise
        time.sleep(0.2)

bundle = Path("/opt/swatcharr")
assert (bundle / "hooks/90-swatcharr.sh").stat().st_mode & 0o111
assert (bundle / "assets/shared/dracula.css").is_file()
assert (bundle / "assets/qbittorrent/base.css").is_file()
assert (bundle / "integrations/qbittorrent/prepare.py").is_file()
manifest = (bundle / "integrations/stash/swatcharr.yml").read_text()
assert sys.argv[1] and f"version: {json.dumps(sys.argv[1])}" in manifest.split("\n")
assert Path("/state/selected.css").is_file()
assert (bundle / "integrations/.publish-dir-v1").read_text().strip() == sys.argv[1]

published = Path("/published")
revision = (published / "revision.txt").read_text().strip()
assert len(revision) == 64 and all(character in "0123456789abcdef" for character in revision)
snapshot = published / "revisions" / revision
assert (snapshot / "assets/shared/dracula.css").is_file()
assert (snapshot / "LICENSE").is_file()
assert not (snapshot / "hooks").exists()
assert not (snapshot / "integrations").exists()
assert (published / "selection/radarr/selected.css").is_file()
assert (published / "selection/sonarr/selected-v5.css").is_file()
' "$version" "$release_tag"

#
# Docker should capture the startup message from the entrypoint.
#
logs=$(docker logs "$container" 2>&1)
printf '%s\n' "$logs" | grep -F 'INFO swatcharr: Swatcharr listening on 0.0.0.0:8080.'
