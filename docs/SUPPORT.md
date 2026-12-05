# Get support

For setup questions use [Swatcharr Discussions](https://github.com/scottgigawatt/swatcharr/discussions). For a reproducible defect, [open a bug report](https://github.com/scottgigawatt/swatcharr/issues/new?template=bug-report.md) with the picker version, affected web app and browser, and whether the preference survives a reload. Keep hostnames, credentials and private configuration out of reports.

If saving fails, check that the configured UID and GID can write to the mounted state directory. If saving succeeds but a client looks unchanged, verify its mounts and CSS import, then reload the client. For suspected vulnerabilities, follow the [security policy](SECURITY.md).
