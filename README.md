# Swatcharr

Swatcharr gives the web apps in a self-hosted media stack one shared palette. Preview eleven theme.park palettes and optional calendar and wordmark styles, apply one, and reload a participating app. Each app serves the styles from its own address. Choose **App default** to restore its original appearance.

[![Image build](https://github.com/scottgigawatt/swatcharr/actions/workflows/build-and-push.yml/badge.svg)](https://github.com/scottgigawatt/swatcharr/actions/workflows/build-and-push.yml) [![Image](https://img.shields.io/badge/GHCR-Swatcharr-blue)](https://github.com/scottgigawatt/swatcharr/pkgs/container/swatcharr)

## Quickstart

For an integrated media stack, select **Swatcharr** in [Plundarr](https://github.com/scottgigawatt/plundarr). To run the picker separately, use Docker Compose and a trusted network. Anyone who can reach the picker can change its palette. An authenticated reverse proxy can restrict access.

1. Clone this repository and change into its directory. Create the environment and persistent state directory as the account that will own the files.

   ```sh
   cp example.env .env
   mkdir -p state
   id -u
   id -g
   ```

2. Set `SWATCHARR_UID` and `SWATCHARR_GID` in `.env` to those IDs. For a private reverse proxy, set `SWATCHARR_ALLOWED_HOST` to its hostname and forward the original Host header.
3. Start the picker with the published image.

   ```sh
   docker compose config --quiet
   docker compose up -d
   ```

4. Open the host at port 8784, choose a swatch and select **Apply theme**. Reload the picker to verify the saved choice. Connect the other apps using the [integration guide](docs/integrations.md).

The standalone chart follows the stable `latest` image. Set `SWATCHARR_TAG` in `.env` to an exact release to pin it. To pull the same image from [Docker Hub](https://hub.docker.com/r/scottgigawatt/swatcharr), set `SWATCHARR_IMAGE=docker.io/scottgigawatt/swatcharr`. Back up `state/selected.css`. Each deployment can keep its own state. To preview the gallery offline, open [the local picker](docker/swatcharr/app/index.html) from a checkout.

## Develop and contribute

Start with the [contributor guide](docs/CONTRIBUTING.md). The image includes the standalone server and all downstream files under `/opt/swatcharr`. Its original source and integration history are in [Plundarr](https://github.com/scottgigawatt/plundarr/tree/25bf419/docker/services/swatcharr).

Swatcharr code and original artwork use the [Apache License 2.0](LICENSE). Bundled [styles](docker/swatcharr/assets/README.md) and [gallery artwork](docker/swatcharr/app/previews/README.md) retain their upstream MIT notices.
