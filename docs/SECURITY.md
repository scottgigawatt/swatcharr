# Report a security issue 🛡️

Report a suspected vulnerability privately through [GitHub security advisories](https://github.com/scottgigawatt/swatcharr/security/advisories/new). Use the [support guide](SUPPORT.md) for setup problems and ordinary defects.

## What to include

Give the affected image tag or commit, the component involved, what you observed and the impact on the picker or its clients. Share the smallest example that demonstrates the issue using disposable state. Remove tokens, private hostnames, real environment files and details about other people’s systems.

If GitHub’s private form is unavailable, open an issue requesting a private contact channel. Keep vulnerability details in the private report.

## Coordinated disclosure

The maintainer reviews the report, confirms affected versions and coordinates a fix and disclosure through the private advisory. Include any disclosure deadline in your report. Use the private thread to agree on a timeline and attribution before public disclosure. Security fixes are developed on `main` for the next applicable release. Use the [release history](https://github.com/scottgigawatt/swatcharr/releases) and [published advisories](https://github.com/scottgigawatt/swatcharr/security/advisories) to identify available updates.

## Protect the picker and its clients

Anyone who can reach the picker can change the shared preference. Use a trusted network or put authentication at the reverse proxy. The picker needs write access to the selection directory. Give participating clients read-only access to that directory. Only trusted operators should be able to modify the integration bundle because client containers execute its hooks at startup.
