# Contribute to Swatcharr

Use Docker Compose, Buildx and Git. Run `make help` to see the supported checks. The app and its integration files live together under `docker/swatcharr/`. Keep upstream provenance and license texts with the original assets.

## Validate a change

Install xmllint (libxml2-utils on Ubuntu), then run `make test` to check XML and SVG syntax, chart configuration, unit tests, strict Python types, Ruff, ShellCheck, actionlint, spelling and Markdown. The pinned Buccaneerr tools image runs the development checks. Run `make test-image` to exercise a disposable network-isolated picker with a read-only root filesystem. Use `make build-platforms` with a multi-platform Buildx builder for packaging changes.

Install pre-commit and a Node.js version supported by `package.json`. Run `npm ci --ignore-scripts`, then `make test-precommit` to check formatting of XML, SVG and web assets and lint the picker markup, styles and browser scripts. Use `make format-xml` to apply the locked formatter. In VS Code, install the recommended Red Hat XML and Prettier extensions for live diagnostics and the same formatter. Use Python 3.15.2 for `make docs`. Inspect the generated pages in `site/` after changing a reader's instructions.

## Release an image

A successful main build publishes edge and commit tags. An annotated semantic-version tag on main publishes the exact version. Stable releases also publish minor and latest tags, plus a major tag starting with version 1. Prereleases publish the exact version and commit tag. Release builds publish multi-platform OCI images with SBOM and provenance. Match the GitHub release title to the Git tag.

## Docker Hub and community publishing

Every successful publication mirrors the GHCR index to Docker Hub. Configure the Actions secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` for the Swatcharr repository on Docker Hub. The workflow compares the registry digests before updating the overview.

To enable build notices, set `DISCORD_NOTIFICATIONS` to `true` and configure the intended destinations in Actions secrets. `DISCORD_WEBHOOK_URL` receives private image and documentation notices. `DISCORD_HADES_HOOK_URL` receives the public image notices. Missing webhooks skip their destinations.
