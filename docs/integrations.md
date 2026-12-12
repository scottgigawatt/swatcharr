# Connect applications to Swatcharr

Run one Swatcharr instance for each group of apps that shares a palette. The standalone gallery lists all supported clients. In a custom Compose chart, you can set the following container environment values to show only the apps you use. Each client also needs the integration files mounted in its own web root.

```yaml
services:
  swatcharr:
    environment:
      SWATCHARR_PRESET: Media
      SWATCHARR_SERVICES: sonarr,radarr
```

## Extract the integration files

The image supplies a stable directory layout for downstream builds. Use the same release for Swatcharr and its integration files. If your picker runs a different release, pass its image tag without the leading `v` as the `SWATCHARR_VERSION` build argument.

```dockerfile
--8<-- "image-version.txt"
FROM ghcr.io/scottgigawatt/swatcharr:${SWATCHARR_VERSION} AS swatcharr
FROM alpine:3.25
COPY --from=swatcharr /opt/swatcharr/assets /bundle/assets
COPY --from=swatcharr /opt/swatcharr/hooks /bundle/hooks
COPY --from=swatcharr /opt/swatcharr/integrations /bundle/integrations
COPY --from=swatcharr /opt/swatcharr/state /bundle/state
COPY --from=swatcharr /opt/swatcharr/LICENSE /bundle/LICENSE
```

Copy these files to an operator-owned location before starting participating containers. Preserve executable bits on hooks. Keep integration files writable only by trusted operators. Give Swatcharr write access to its own state directory. Mount that directory read-only in each participating client so an atomic replacement of `selected.css` is visible on reload. Seed the default stylesheet only for a new deployment.

## Publish browser assets at startup

Integration developers can set `SWATCHARR_PUBLISH_DIR=/published` or pass `--publish-dir /published` to the Swatcharr container and mount a writable directory at `/published`. At startup Swatcharr publishes its browser assets and license notices from the same image as the picker. The export uses `revisions/<sha256>/assets/` and `revisions/<sha256>/LICENSE`. The `revision.txt` file contains the active hash and changes only after the complete revision is available. Earlier revisions stay available for rollback. Keep the export writable only by Swatcharr's configured user and trusted operators.

Mount the export read-only at a client path named `published`. Mount `/published/selection/<app>/` from the publisher as a sibling directory named `state` in the client's HTTP root. Each client's `state/selected.css` imports its layout, palette, and add-ons from the current asset revision. Sonarr v5 uses `state/selected-v5.css`. Keep the picker's `/state` and executable startup hooks separate from this export.

Install both mounts once. Recreate the picker with a new compatible image and reload participating apps to see refreshed themes at their original same-origin URLs. A pull by itself leaves the running container on the old image. To keep using an older pinned Swatcharr image, keep the extract-and-mount setup above.

## Choose the client integration

The [Plundarr service charts](https://github.com/scottgigawatt/plundarr/tree/main/docker/services) contain the host and container paths for each supported application. Radarr, Sonarr, Sonarr Anime, Lidarr, Prowlarr, Whisparr, Whisparr Alt, Bazarr and NZBGet load their bundled assets at startup.

- [Homepage](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/homepage/config/README.md#follow-the-stack-palette) uses a CSS import. A Swatcharr palette replaces the configured wallpaper on screen. Choose **App default** to restore the wallpaper. Keep the existing settings and custom CSS.
- [Jellyfin Web](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/jellyfin/config/web/README.md#follow-the-stack-palette) uses **Branding** → **Custom CSS**. Native Jellyfin apps use their own settings.
- [Stash](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/stash/config/README.md#follow-the-stack-palette) discovers the bundled plugin when the container starts.

Use a new versioned asset path when upgrading Servarr clients to invalidate cached styles. Keep the selection directory in place. Recreate affected containers when mounts change, then reload their web interfaces.

## Choose optional add-ons

Open **Add-ons** in the Swatcharr header to see examples and the apps each option changes. Select a preview to enlarge it in place. Theme screenshot galleries support the arrow keys, and Escape closes the preview. You can switch between **Themes** and **Add-ons** before applying your choices.

Swatcharr lists the apps in your stack that each add-on supports. **4K logo badges** change the logos in Sonarr, Sonarr Anime, Radarr, Bazarr, Whisparr, and Whisparr Alt. **Darker panels** also supports Lidarr and Prowlarr and keeps the selected palette's accent colors. Apply a palette with your add-ons selected, then reload the affected apps. Choose **App default** to clear the palette and add-ons together.

**Sonarr Anime logo** takes precedence over the 4K logo and header wordmark in the dedicated anime instance. Plundarr sets the instance hostname to `sonarr-anime`. If you use a custom hostname, set `SWATCHARR_INSTANCE=sonarr-anime` on that Sonarr container and include `sonarr-anime` in Swatcharr's `SWATCHARR_SERVICES`.
