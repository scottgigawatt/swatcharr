# Troubleshoot Swatcharr

## Read the container logs

From the directory containing your Swatcharr Compose file, follow the container logs. Press Ctrl+C to stop following them.

```sh
docker compose logs --follow swatcharr
```

Look for `Swatcharr listening` after startup and `Saved theme` after applying a palette. File and state errors appear in the same output. The standalone chart keeps up to three Docker log files of 50 MB each by default. Set `LOG_MAX_SIZE` and `LOG_MAX_FILE` in `.env` and recreate the container to apply new limits.

## Swatcharr cannot save my selection

Check that the user and group in `SWATCHARR_UID` and `SWATCHARR_GID` can write to the host directory mounted at `/state`. If you use a reverse proxy, check that `SWATCHARR_ALLOWED_HOST` matches the hostname you opened and that the proxy forwards the original Host header. Apply a palette and reload Swatcharr to confirm that it saved.

## An app still uses its original colors

First reload Swatcharr. If it remembers your choice, [check the integration for the affected app](integrations.md#choose-the-client-integration). Verify that it can read the shared state directory and its styles. After changing container mounts, recreate the affected container and reload its web interface.

## Check Swatcharr's local files

Open **Apps & diagnostics** from the top navigation. **Saved palette** shows whether Swatcharr can read the shared stylesheet and write to its directory. **Integration files** shows whether expected files are present in the Swatcharr container and identifies the version. Use the steps under **Apps in this stack** to check each client after reloading it.

Use **Download report** to save the result, or run this command from the standalone Compose project:

```sh
docker compose run --rm --no-deps swatcharr --doctor
```

The report contains the Swatcharr version, local file status, and configured app IDs. It excludes server addresses, paths, credentials, and saved theme contents. The check reads local files without creating or changing the saved selection.

## Ask for help or report a problem

For setup questions, use [Swatcharr Discussions](https://github.com/scottgigawatt/swatcharr/discussions). To [report a reproducible defect](https://github.com/scottgigawatt/swatcharr/issues/new?template=bug-report.md), include the Swatcharr version, affected web app and browser, and whether the preference survives a reload. Remove hostnames, credentials and private configuration. For suspected vulnerabilities, follow the [security policy](SECURITY.md).
