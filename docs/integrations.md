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

## Choose the client integration

The [Plundarr service charts](https://github.com/scottgigawatt/plundarr/tree/main/docker/services) contain the host and container paths for each supported application. Radarr, Sonarr, Sonarr Anime, Lidarr, Prowlarr, Whisparr, Whisparr Alt, Bazarr and NZBGet load their bundled assets at startup.

- [Homepage](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/homepage/config/README.md#follow-the-stack-palette) uses a CSS import. A Swatcharr palette replaces the configured wallpaper on screen. Choose **App default** to restore the wallpaper. Keep the existing settings and custom CSS.
- [Jellyfin Web](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/jellyfin/config/web/README.md#follow-the-stack-palette) uses **Branding** → **Custom CSS**. Native Jellyfin apps use their own settings.
- [Stash](https://github.com/scottgigawatt/plundarr/blob/main/docker/services/stash/config/README.md#follow-the-stack-palette) discovers the bundled plugin when the container starts.
- [qBittorrent](#connect-qbittorrent) uses a version-matched copy of its stock browser interface.

Use a new versioned asset path when upgrading Servarr clients to invalidate cached styles. Keep the selection directory in place. Recreate affected containers when mounts change, then reload their web interfaces.

## Connect qBittorrent

You need a working qBittorrent Web UI, Python 3.11 or later on the machine that prepares the files, the extracted Swatcharr integration bundle, and the official qBittorrent source release that matches your running image. The integration was tested with LinuxServer qBittorrent 5.2.4 and 5.3.1. qBittorrent accepts one [alternate Web UI](https://github.com/qbittorrent/wiki/blob/master/Alternate-WebUI-usage.md) at a time. Keep the setup you already use if you want to continue using VueTorrent or another alternate interface.

1. Back up qBittorrent's configuration and record your current custom HTTP headers. With the built-in Web UI open, use your browser's Network panel to record the main page's `Content-Security-Policy`, `Cross-Origin-Opener-Policy`, and `Referrer-Policy` response headers. The alternate interface needs these as custom response headers to preserve the built-in policy.
2. Download and extract the [matching qBittorrent source release](https://github.com/qbittorrent/qBittorrent/releases). Run the preparation command from the directory containing `bundle/` and that source tree. Use the actual version shown in qBittorrent. For a non-English Web UI, supply `--lrelease /path/to/lrelease` to compile its Qt translation catalogs. Without compiled catalogs, the interface uses English.

    ```sh
    python3 bundle/integrations/qbittorrent/prepare.py --version 5.3.1 qBittorrent-release-5.3.1 qbittorrent-webui-5.3.1
    ```

3. Add these mounts under your existing qBittorrent service. Set the second source path to the same state directory Swatcharr writes. Recreate only the qBittorrent container to apply the mounts.

    ```yaml
    services:
      qbittorrent:
        volumes:
          - ./qbittorrent-webui-5.3.1:/swatcharr-qbittorrent:ro
          - ./state:/swatcharr-qbittorrent/private/swatcharr/state:ro
    ```

4. In qBittorrent **Tools → Options → Web UI**, enable **Add custom HTTP headers** and enter the three recorded headers in `Name: value` form, one per line. Preserve existing custom headers and keep authentication, CSRF protection, host validation, and clickjacking protection enabled. Enable **Use alternative Web UI**, set the files location to `/swatcharr-qbittorrent`, and save.
5. Apply a palette in Swatcharr and reload qBittorrent. Choose **App default** to restore its original appearance. If your picker sets `SWATCHARR_SERVICES`, add `qbittorrent` to show it in the app list.

### Upgrade or restore the built-in Web UI

Before upgrading the qBittorrent image, turn off **Use alternative Web UI** and restore your original custom header settings. Prepare a new directory from the new image's matching source release, update the read-only bundle mount, and recreate the container. Then repeat the Web UI setup with the new version's built-in response headers. Keep the shared Swatcharr state mount in place so the saved palette carries over.

To remove the integration, disable **Use alternative Web UI** and restore your original custom headers. If the alternate page cannot load, stop qBittorrent, set `WebUI\AlternativeUIEnabled=false` in `qBittorrent.conf`, restore the original custom-header settings, and start it again. After confirming that the built-in interface opens, remove the two Swatcharr mounts and recreate qBittorrent. Leave the shared state directory in place for your other apps.

## Choose optional add-ons

Open **Add-ons** in the Swatcharr header to see examples and the apps each option changes. Select a preview to enlarge it in place. Theme screenshot galleries support the arrow keys, and Escape closes the preview. You can switch between **Themes** and **Add-ons** before applying your choices.

Swatcharr lists the apps in your stack that each add-on supports. **4K logo badges** change the logos in Sonarr, Sonarr Anime, Radarr, Bazarr, Whisparr, and Whisparr Alt. **Darker panels** also supports Lidarr and Prowlarr and keeps the selected palette's accent colors. Apply a palette with your add-ons selected, then reload the affected apps. Choose **App default** to clear the palette and add-ons together.

**Sonarr Anime logo** takes precedence over the 4K logo and header wordmark in the dedicated anime instance. Plundarr sets the instance hostname to `sonarr-anime`. If you use a custom hostname, set `SWATCHARR_INSTANCE=sonarr-anime` on that Sonarr container and include `sonarr-anime` in Swatcharr's `SWATCHARR_SERVICES`.
