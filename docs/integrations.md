# Connect applications to Swatcharr

Run one Swatcharr instance for each group of apps that shares a palette. The standalone gallery lists all supported clients.

## Use Swatcharr with Plundarr

The [Plundarr service charts](https://github.com/scottgigawatt/plundarr/tree/main/docker/services) configure Swatcharr and the client mounts. Swatcharr publishes browser assets from its image when it starts. Recreate the Swatcharr container with your selected image, then reload the client web interface to see the theme.

## Configure a custom Compose chart

Set these environment values to show only the apps you use.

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

Keep extracted integration files in an operator-owned location and preserve the executable bits on hooks. Give Swatcharr write access to its `/state` mount, where it saves the selected palette.

## Publish browser assets at startup

Mount a directory at `/published` with write access for Swatcharr and set `SWATCHARR_PUBLISH_DIR=/published`. At startup Swatcharr publishes the browser assets and license notices under `revisions/<sha256>/`. The `revision.txt` file identifies the active revision. The publisher keeps earlier asset revisions available for rollback.

Mount the export read-only at a client path named `published`. Mount `/published/selection/<app>/` from the publisher as a sibling directory named `state` in the client's HTTP root. Each client's `state/selected.css` imports its layout, palette, and add-ons from the current asset revision. Sonarr v5 uses `state/selected-v5.css`. Keep the picker's `/state` and executable startup hooks separate from this export.

## Choose the client integration

Radarr, Sonarr, Sonarr Anime, Lidarr, Prowlarr, Whisparr, Whisparr Alt, Bazarr and NZBGet load their client integration at startup.

- [Homepage](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/homepage/config/README.md#follow-the-stack-palette) uses a CSS import. A Swatcharr palette replaces the configured wallpaper on screen. Choose **App default** to restore the wallpaper. Keep the existing settings and custom CSS.
- [Jellyfin Web](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/jellyfin/config/web/README.md#follow-the-stack-palette) uses **Branding** → **Custom CSS**. Native Jellyfin apps use their own settings.
- [Stash](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/stash/config/README.md#follow-the-stack-palette) discovers the bundled plugin when the container starts.

## Choose optional add-ons

Open **Add-ons** in the Swatcharr header to see examples and the apps each option changes. Select a preview to enlarge it in place. Theme screenshot galleries support the arrow keys, and Escape closes the preview. You can switch between **Themes** and **Add-ons** before applying your choices.

Swatcharr lists the apps in your stack that each add-on supports. **4K logo badges** change the logos in Sonarr, Sonarr Anime, Radarr, Bazarr, Whisparr, and Whisparr Alt. **Darker panels** also supports Lidarr and Prowlarr and keeps the selected palette's accent colors. Apply a palette with your add-ons selected, then reload the affected apps. Choose **App default** to clear the palette and add-ons together.

**Sonarr Anime logo** takes precedence over the 4K logo and header wordmark in the dedicated anime instance. Plundarr sets the instance hostname to `sonarr-anime`. If you use a custom hostname, set `SWATCHARR_INSTANCE=sonarr-anime` on that Sonarr container and include `sonarr-anime` in Swatcharr's `SWATCHARR_SERVICES`.
