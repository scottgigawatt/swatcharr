# Troubleshoot the picker

## The picker cannot save my selection

Check that the user and group in `SWATCHARR_UID` and `SWATCHARR_GID` can write to the host directory mounted at `/state`. If you use a reverse proxy, check that `SWATCHARR_ALLOWED_HOST` matches the hostname you opened and that the proxy forwards the original Host header. Apply a palette and reload the picker to confirm that it saved.

## An app still uses its original colors

First reload the picker. If it remembers your choice, [check the integration for the affected app](integrations.md#choose-the-client-integration). Verify that it can read the shared state directory and its styles. After changing container mounts, recreate the affected container and reload its web interface.

## Ask for help or report a problem

For setup questions, use [Swatcharr Discussions](https://github.com/scottgigawatt/swatcharr/discussions). To [report a reproducible defect](https://github.com/scottgigawatt/swatcharr/issues/new?template=bug-report.md), include the picker version, affected web app and browser, and whether the preference survives a reload. Remove hostnames, credentials and private configuration. For suspected vulnerabilities, follow the [security policy](SECURITY.md).
