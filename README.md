# Swatcharr

Swatcharr gives the web apps in a self-hosted media stack one shared palette. Preview eleven theme.park palettes and optional calendar and wordmark styles, apply one, and reload a participating app. Each app serves the styles from its own address. Choose **App default** to restore its original appearance.

[![Image build](https://github.com/scottgigawatt/swatcharr/actions/workflows/build-and-push.yml/badge.svg)](https://github.com/scottgigawatt/swatcharr/actions/workflows/build-and-push.yml) [![Image](https://img.shields.io/badge/GHCR-Swatcharr-blue)](https://github.com/scottgigawatt/swatcharr/pkgs/container/swatcharr)

## Quickstart

<!-- --8<-- [start:standalone] -->

You need Git, Docker with Compose, and a trusted network. Anyone who can reach the picker can change the shared palette. Use an authenticated reverse proxy if you need to restrict access.

1. Download the Compose files and create the settings file and state directory. Run these commands as the account that will own the saved selection.

    ```sh
    git clone https://github.com/scottgigawatt/swatcharr.git
    cd swatcharr
    cp example.env .env
    mkdir -p state
    id -u
    id -g
    ```

2. In `.env`, set `SWATCHARR_UID` and `SWATCHARR_GID` to the two IDs. If port 8784 is already in use, set `SWATCHARR_WEBUI_PORT` to an available port. If you use a reverse proxy, set `SWATCHARR_ALLOWED_HOST` to its hostname and forward the original Host header.
3. Validate the chart and start the published image.

    ```sh
    docker compose config --quiet
    docker compose up -d
    ```

4. Open `http://localhost:8784` on the Docker host. From another device, use the host's LAN address and the port you configured. Choose a palette, select **Apply theme**, and reload the picker. The same swatch should still be selected.

The picker saves the selection in `state/selected.css`. Back up that file to preserve the choice. To restore an app's original appearance, choose **App default**, select **Apply theme**, and reload the app.

<!-- --8<-- [end:standalone] -->

[Connect your apps](docs/integrations.md) to use the saved palette. For a generated stack, follow the [Plundarr service guide](https://github.com/scottgigawatt/plundarr/tree/main/docker/services/swatcharr#enable-the-picker).

The standalone chart follows the stable `latest` image. Set `SWATCHARR_TAG` in `.env` to pin an exact release. To use [Docker Hub](https://hub.docker.com/r/scottgigawatt/swatcharr), set `SWATCHARR_IMAGE=docker.io/scottgigawatt/swatcharr`. To preview the gallery offline, open [the local picker](docker/swatcharr/app/index.html) from a checkout.

## Develop and contribute

Start with the [contributor guide](docs/CONTRIBUTING.md). The image includes the standalone server and all downstream files under `/opt/swatcharr`. Its original source and integration history are in [Plundarr](https://github.com/scottgigawatt/plundarr/tree/25bf419/docker/services/swatcharr).

Swatcharr code and original artwork use the [Apache License 2.0](LICENSE). Bundled [styles](docker/swatcharr/assets/README.md) and [gallery artwork](docker/swatcharr/app/previews/README.md) retain their upstream MIT notices.
