# Swatcharr 🎨

Preview eighteen original Swatcharr themes and eleven theme.park palettes. Share one selection across the web apps in your media stack. Swatcharr serves its gallery and styles locally. Each connected app reads the same saved selection.

## Run Swatcharr

Follow the [standalone Compose quickstart](https://scottgigawatt.github.io/swatcharr/quickstart/) to prepare a writable state directory, start the published image and verify a saved palette. Anyone who can reach Swatcharr can change that selection. Use a trusted network or an authenticated reverse proxy.

```sh
docker pull scottgigawatt/swatcharr:latest
```

Docker selects the image for `linux/amd64`, `linux/arm64` or `linux/arm/v7`. Use an exact [release tag](https://github.com/scottgigawatt/swatcharr/releases) to pin a deployment. The matching tag on GHCR has the same multi-platform digest.

## Connect other applications

Use the [integration guide](https://scottgigawatt.github.io/swatcharr/integrations/) to connect media apps or copy files from `/opt/swatcharr` in another Dockerfile. Keep Swatcharr and its client bundle on the same release. Preserve the selection in `/state/selected.css` across updates.
