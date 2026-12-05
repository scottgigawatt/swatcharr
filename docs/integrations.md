# Connect applications to Swatcharr

Run one picker per shared preference. Set `SWATCHARR_PRESET` to the display name and `SWATCHARR_SERVICES` to the comma-separated service IDs that participate. The standalone default displays all supported clients. These settings control the picker display. Each client also needs its files mounted in its web root.

## Extract the integration files

The image supplies a stable directory layout for downstream builds. Use the same release for the picker and its integration files. For example, in a downstream Dockerfile:

```dockerfile
FROM ghcr.io/scottgigawatt/swatcharr:0.1.1 AS swatcharr
FROM alpine:3.25
COPY --from=swatcharr /opt/swatcharr/assets /bundle/assets
COPY --from=swatcharr /opt/swatcharr/hooks /bundle/hooks
COPY --from=swatcharr /opt/swatcharr/integrations /bundle/integrations
COPY --from=swatcharr /opt/swatcharr/state /bundle/state
COPY --from=swatcharr /opt/swatcharr/LICENSE /bundle/LICENSE
```

Copy these files to an operator-owned location before starting participating containers. Preserve executable bits on hooks. Keep integration files writable only by trusted operators. Give the picker write access to its own state directory. Mount that directory read-only in each participating client so an atomic replacement of `selected.css` is visible on reload. Seed the default stylesheet only for a new deployment.

## Choose the client integration

The [Plundarr service charts](https://github.com/scottgigawatt/plundarr/tree/main/docker/services) contain the host and container paths for each supported application. Radarr, Sonarr, Sonarr Anime, Lidarr, Prowlarr, Whisparr, Whisparr Alt, Bazarr and NZBGet load their bundled assets at startup. Homepage uses a CSS import, Jellyfin Web uses Branding → Custom CSS, and Stash discovers the bundled plugin. Native Jellyfin apps use their own settings.

Use a new versioned asset path when upgrading Servarr clients to invalidate cached styles. Leave custom Homepage CSS intact and the selection directory in place. Recreate affected containers when mounts change, then reload their web interfaces.
