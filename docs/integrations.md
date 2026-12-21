# Connect applications to Swatcharr

Run one Swatcharr instance for each group of apps that shares a palette. The standalone gallery lists all supported clients.

## Use Swatcharr with Plundarr

Follow the [Plundarr Swatcharr setup](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/swatcharr/README.md) for generated deployments, including apps that need a one-time connection. Maraudarr prepares the client mounts and Swatcharr publishes browser assets from its image when it starts. Recreate the Swatcharr container with your selected image, then reload the client web interface to see the theme. The remaining instructions cover custom deployments.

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
- [qBittorrent](#connect-qbittorrent) uses an alternate Web UI prepared from its matching source release.

## Connect qBittorrent

You need a working qBittorrent Web UI, Python 3.11 or later, the extracted Swatcharr integration bundle, and the [qBittorrent source release](https://github.com/qbittorrent/qBittorrent/releases) that matches your running image. qBittorrent supports one [alternate Web UI](https://github.com/qbittorrent/wiki/blob/master/Alternate-WebUI-usage.md) at a time.

1. Back up qBittorrent's configuration and record your current custom HTTP headers. With the built-in Web UI open, use your browser's Network panel to record the main page's `Content-Security-Policy`, `Cross-Origin-Opener-Policy`, and `Referrer-Policy` response headers.
2. From the directory containing `bundle/` and the extracted qBittorrent source, prepare a Web UI for the version your image runs. For a localized Web UI, supply `--lrelease /path/to/lrelease` to compile the Qt translation catalogs.

    ```sh
    python3 bundle/integrations/qbittorrent/prepare.py --version 5.3.1 qBittorrent-release-5.3.1 qbittorrent-webui-5.3.1
    ```

3. Start Swatcharr with [browser asset publication enabled](#publish-browser-assets-at-startup) and check that `published/selection/qbittorrent/selected.css` exists. Mount that export and the prepared Web UI in qBittorrent. Set both `./published` source paths to Swatcharr's actual export directory, then recreate qBittorrent.

    ```yaml
    services:
      qbittorrent:
        volumes:
          - ./qbittorrent-webui-5.3.1:/swatcharr-qbittorrent:ro
          - ./published:/swatcharr-qbittorrent/private/swatcharr/published:ro
          - ./published/selection/qbittorrent:/swatcharr-qbittorrent/private/swatcharr/state:ro
    ```

4. Open **Tools** → **Options** → **Web UI**. Under **Add custom HTTP headers**, enter the recorded headers as one header per line and keep your existing headers. Keep authentication, CSRF protection, host validation, and clickjacking protection enabled. Enable **Use alternative Web UI**, enter `/swatcharr-qbittorrent`, and save.
5. Select a palette in Swatcharr and reload qBittorrent. If your picker uses `SWATCHARR_SERVICES`, include `qbittorrent` in the list. Swatcharr publishes updated theme files when its container starts.

### Maintain the alternate Web UI

Prepare a matching Web UI directory when you change the qBittorrent version. Use the built-in interface to check the new version's response headers before enabling the newly prepared UI.

To restore the built-in interface, disable **Use alternative Web UI** and restore your original custom headers. If the page is unavailable, stop qBittorrent, set `WebUI\AlternativeUIEnabled=false` in `qBittorrent.conf`, restore the original header settings, and start qBittorrent. Confirm that the built-in interface opens before removing the mounts.

## Choose optional add-ons

Open **Add-ons** in the Swatcharr header to see examples and the apps each option changes. Select a preview to enlarge it in place. Theme screenshot galleries support the arrow keys, and Escape closes the preview. You can switch between **Themes** and **Add-ons** before applying your choices.

Swatcharr lists the apps in your stack that each add-on supports. **4K logo badges** change the logos in Sonarr, Sonarr Anime, Radarr, Bazarr, Whisparr, and Whisparr Alt. **Darker panels** also supports Lidarr and Prowlarr and keeps the selected palette's accent colors. Apply a palette with your add-ons selected, then reload the affected apps. Choose **App default** to clear the palette and add-ons together.

**Sonarr Anime logo** takes precedence over the 4K logo and header wordmark in the dedicated anime instance. Plundarr sets the instance hostname to `sonarr-anime`. If you use a custom hostname, set `SWATCHARR_INSTANCE=sonarr-anime` on that Sonarr container and include `sonarr-anime` in Swatcharr's `SWATCHARR_SERVICES`.
