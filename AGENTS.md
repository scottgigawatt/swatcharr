# Swatcharr contributor instructions

Swatcharr owns the picker, integration hooks, styles and gallery. Plundarr owns generated Compose wiring and migrations. Keep application files under `docker/swatcharr/`, tests under `test/`, and runnable examples in the top-level Compose charts. Preserve the image export path, executable permissions, licenses, same-origin asset URLs, and the writable state contract.

Follow the checked-in EditorConfig, strict Pyright and Ruff settings. Keep explanatory comments and grouped configuration intact. Run `make test`, `make test-image`, `make docs` and `make test-precommit` for changes affecting those paths. Follow the [contributor guide](docs/CONTRIBUTING.md) for release channels. Keep test dependencies out of the final Alpine stage. Use disposable state for tests. Obtain explicit authorization for releases, deployments and production access.
