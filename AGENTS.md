<!--
  Copyright 2025-2026 Scott Gigawatt

  SPDX-License-Identifier: Apache-2.0

  AGENTS.md: Contributor and AI-agent operating instructions for Swatcharr.
  -->

# AGENTS.md

## Purpose and repository map

Swatcharr owns the standalone theme picker, bundled gallery and client integrations. Plundarr owns stack generation, client mounts and migrations. Plundarrpedia owns the integrated deployment walkthroughs. Keep Swatcharr's standalone instructions usable without either companion checkout.

| Path | Responsibility |
| --- | --- |
| `docker/Dockerfile` | Python build stage and minimal Alpine runtime |
| `docker/swatcharr/app/` | Standard-library HTTP server, browser UI, shared catalog and local gallery previews |
| `assets/`, `hooks/`, `integrations/`, `state/` under `docker/swatcharr/` | Published styles, startup hooks, Stash integration and first-run selection seed |
| `docker-compose.yml`, `example.env` | Published-image chart and operator settings |
| `docker-compose.build.yml` | Local source build tagged `swatcharr:local` |
| `test/unit/`, `test/runtime/` | Picker and integration contracts, disposable container smoke test |
| `test/helpers/`, `test/stubs/`, `test/policy/` | Workflow fixtures, deterministic commands and repository checks |
| `.clusterfuzzlite/`, `test/fuzz/`, `test/typing/` | Isolated fuzz builder, saved-selection harness and native engine type declarations |
| `docs/`, `overrides/`, `scripts/docs/`, `zensical.toml` | Operator and contributor guides, gallery staging, and Zensical navigation and API reference |
| `.github/`, `.vscode/` | Validation and publishing workflows, Renovate, community templates and editor settings |

## Scope and working tree

Read this file and any nested instructions covering the files you change. Inspect the branch, index, unstaged diff and comparable project-owned files first. Preserve user edits, including intentional whitespace and staged boundaries. Stage explicit paths and review the complete diff before pushing. Report conflicts between instructions when they affect the task.

Use disposable fixtures for validation. Obtain explicit authorization for live deployments, destructive cleanup, merges, releases, registry publication or changes to repository settings. Keep credentials, local environment values, private logs and operator data out of source, examples and command output.

## Runtime state and downstream contracts

Publish the complete application under `/opt/swatcharr`. Downstream image builds copy the assets, hooks, integrations, default state and licenses using that path. Preserve hook filenames and executable bits, catalog IDs, same-origin stylesheet URLs, gallery attribution and the existing saved selection format. Check affected callers, mounts, tests and documentation when changing an export.

The first-run seed belongs in `docker/swatcharr/state/`. The operator's writable selection is `./state/selected.css` on the host and `/state/selected.css` in the picker. Client containers read the directory through read-only mounts so they see atomic file replacements. Initialize only missing state, preserve existing selections on startup and keep cleanup scoped to temporary files created by the operation. Restrict write access to client startup hooks to trusted operators.

## Code quality and comments

Preserve the file header, explanatory comments, section order, and spacing when editing configuration. In `.editorconfig`, place a plain-English purpose comment immediately above `root = true` and each settings block. Frame it with a bare `#` line above and below, and leave one blank line between blocks. Group matching settings when the comment explains every file type or exception it covers. When consolidating sections, retain the reasons documented in the original comments and compare the result with the pre-change file.

Code comments use concise plain English rather than pirate language. Project-owned scripts, Dockerfiles, Compose files, environment files, and configuration files must begin with the established copyright, `SPDX-License-Identifier: Apache-2.0`, and filename summary block. Preserve the blank lines and comment-only separator lines around each header field.

Put a blank line before a standalone explanatory comment that introduces the next logical code block. Keep a short explanatory sentence on one comment line; split comments only when their structure or length genuinely requires it.

Frame standalone comments that introduce a block in shell, Python, YAML, TOML, and similar formats with a bare comment marker above and below, at the same indentation. Preserve interpreter lines and tool directives. In CSS, give each file the standard copyright, SPDX, and purpose header, retaining upstream ownership and licensing for bundled styles. Use spaces inside single-line comments (`/* History */`) and sentence case for prose. Open multiline explanations with `/**`, indent each subsequent line one space, and prefix the text with an asterisk and a space. Close with `*/` on its own indented line. Separate paragraphs with a bare asterisk line.

Inline Compose comments use two spaces before `#`. Align the `#` characters for logically grouped lines. Every TOML table needs a concise purpose comment; keep multi-line arrays indented two spaces.

VS Code workspace JSON files use JSON with Comments so settings and extension choices can carry the same copyright, license, filename summary, and section comments as other project configuration.

Use UTF-8, LF, a final newline, and the indentation widths in `.editorconfig`. Use two spaces for YAML (including Actions), Markdown, TOML, AWK, jq, JavaScript/TypeScript, CSS, HTML, XML and SVG. Use four spaces for shell, Python, JSON, JSONC, JSON5 and Dockerfile continuations. Make recipes use literal tabs. The generated detect-secrets baseline retains two spaces. Leave widths for unlisted types to the editor. Preserve Markdown hard breaks, nested code fences and syntax-significant whitespace. Keep editor, formatter and CI settings consistent with these rules.

Separate logical blocks with a blank line. Preserve indentation inside multiline shell commands, YAML scalars and workflow expressions. Explain constraints and failure or cleanup behavior immediately above the block they govern. Scope any lint suppression to the affected line or file and explain the specific exception.

## Shell scripts and hooks

Add a usage line in the file header and leave one blank line after the shebang. Host scripts prefer `#!/bin/sh`, POSIX syntax, and four-space indentation. Container-only scripts may use Bash when the image deliberately installs it and the entrypoint expects it. Quote expansions and paths, preserve failure status, and make cleanup explicit. Use direct diagnostic errors even when status messages use the project voice. `.shellcheckrc` supplies source resolution; use targeted ShellCheck suppressions only when a documented runtime constraint prevents a correct code fix.

Document each shell function immediately above its declaration using this exact documentation shape, with one parameter per comment line, one space after `Returns:`, and `Parameters: None.` when appropriate:

```sh
#
# function_name: Describe the function's purpose.
#
# Parameters: $1 - Describe the first parameter.
#             $2 - Describe the second parameter.
#
# Returns: Describe the return value or exit behavior.
#
```

Keep each short explanatory sentence on one comment line. Test shell helpers with isolated fixtures and stubs; do not turn a helper test into a real deployment mutation.

## Python and tests

Python modules and tests start with the copyright, `SPDX-License-Identifier: Apache-2.0`, and filename summary block, followed by a useful module docstring. Prefer small functions, explicit types at application boundaries, standard-library facilities, validated dynamic input, narrowed optional values, and explicit collection and callback contracts. Avoid blanket `Any` annotations or broad exceptions that conceal errors.

`ruff.toml` owns lint and formatting rules, including import order, four-space indentation, and Unix line endings. Editors, pre-commit, and PR validation must use this same `ruff.toml` for both Ruff lint and format checks. Run both Ruff lint and format checks through `make lint`; that target also runs strict Pyright and ShellCheck. `pyrightconfig.json` covers all project-owned Python modules and tests under `docker/swatcharr/app/`, `scripts/docs/`, and `test/`. `make test-types` runs the pinned containerized checker; `make test`, pre-commit, and PR/main/release validation must enforce strict Python checking. Document any targeted diagnostic exception beside the intentional test.

Public modules, classes, methods, and functions use concise Google-style docstrings when useful. Explain contracts and intent without duplicating the implementation. Describe meaning, side effects, invariants, and failure behavior; type annotations remain the source of truth for types. Use `Args`, `Returns`, `Raises`, `Attributes`, and `Note` sections only when applicable. Do not add empty sections, restate a parameter name as its description, or repeat a type already expressed by the signature. Give every non-obvious private helper a concise docstring stating its transformation or safety rule, even though mkdocstrings filters names beginning with `_`. Add inline comments at decision points where the reason cannot be inferred from the code. Do not duplicate generated API reference by hand.

Explain the scenario and intent of Python tests with concise docstrings and comments around controlled fixtures, injected failures, cleanup, and meaningful assertion groups. Use blank lines to separate setup, actions, and verification where it improves readability. Explain why a boundary matters rather than narrating obvious assignments or adding repetitive step labels. Keep test tools out of published production images.

Run `make spellcheck` across project-owned files. Correct misspellings; genuine project vocabulary belongs in `.vscode/settings.json` under `cSpell.words`. Never add secrets or arbitrary whole strings to silence spelling diagnostics.

## Browser assets and XML

Use the locked Prettier, ESLint, Stylelint and HTML Validate configurations for project-owned browser code. Keep the browser and Python reader compatible with the same catalog in `app/catalog.js`. Retain quoted JSON keys and the payload syntax accepted by the server. Exercise both the server-backed picker and local preview when changing shared UI behavior.

Format maintained XML and SVG with `make format-xml` and check syntax with `make lint-xml`. Preserve text nodes, namespaces, accessible titles and artwork semantics. The docs build owns the generated sitemap. VS Code uses the workspace Prettier XML plugin for formatting and Red Hat XML for diagnostics. Keep pinned development packages out of the runtime image; preserve third-party licenses and attribution when updating bundled assets.

## Make and operational safety

Use `make help` and read the actual recipes before selecting a target. Keep reusable target names, service names, Docker Compose options, Docker Buildx options, reusable commands, and generated paths centralized near the top of the Makefile. Declare operational targets phony, preserve literal recipe tabs, quote path and value arguments, use `$$` for shell variables, and propagate failures rather than masking them. Test dependency ordering and cleanup with isolated helper fixtures.

Document targets and dependencies in the established form:

```make
#
# $(TARGET): Short target description.
#
# Dependencies:
#   $(OTHER_TARGET) - Why this dependency is needed.
#
```

Keep the default target safe. Operator commands use the project’s local settings. Validation and example builds use the public example. Read recipes before using dry-run mode because Make can expand shell commands during evaluation.

## Docker, Compose and environment files

Keep a digest-pinned Python builder and Alpine final image. Explain every build stage and non-obvious package or instruction group. Keep the runtime architecture-neutral, non-root and free of test tools. Validate linux/amd64, linux/arm64 and linux/arm/v7. Preserve OCI labels, index annotations, provenance and the software bill of materials.

Keep the published chart self-contained with a read-only root, all capabilities dropped and privilege escalation disabled. The build overlay follows the base chart and selects a distinct local tag. Configure the registry and release independently with `SWATCHARR_IMAGE` and `SWATCHARR_TAG`. Keep deployment defaults in `example.env` and base-image pins in the Dockerfile.

Match the established section order, framed service headings, short setting-group comments and blank lines. Within each logical Compose group align inline comments in one column with at least two spaces before `#`. Explain behavior, units, accepted values and dependencies beside the Compose key. Reserve inline environment comments for values operators commonly edit, such as the host port, proxy hostname and state owner. Preserve actual operator assignment values when updating an existing environment file.

## Documentation standards

Follow the [documentation style guide](docs/documentation-style.md), GitHub Docs writing conventions and the reader outcomes of ISO 24495-1. Identify the reader's task, prerequisites, first observable success and recovery path. Keep one descriptive H1, sentence-case headings, one physical line per ordinary paragraph, language-labelled fences and numbered procedures. Preserve exact paths, variable names, commands, expected output, permissions and backup boundaries. Use the project voice sparingly in public prose. Keep diagnostics and commands literal.

Keep the project title and purpose above the README's centered badge and community blocks. Retain working links, complete HTML wrappers and accurate badge descriptions. Keep the shared Compose quickstart inside the README snippet markers consumed by Pages. The integration guide owns the export contract; mkdocstrings generates the server reference from source. Preserve page routes and anchor links. Check Markdown, spelling, the strict site build and actual GitHub and Material rendering, including narrow layouts and both themes.

## Dependencies and GitHub Actions

Renovate owns dependency updates. Keep image digests, exact package versions, lock files and hash-verified Python requirements synchronized. Pin external Actions to full commit SHAs with readable version comments. Start jobs with read-only permissions and grant writes only to the job that needs them. Keep untrusted pull request code separate from publishing credentials. Use concise, descriptive names for GitHub Actions workflows and steps. Preserve required check contexts when editing display labels. Preserve validation, CodeQL, Scorecard, Trivy scanning, provenance and SBOM generation.

Main publishes `edge` and commit tags. Release tags and titles use `vX.Y.Z`; image tags omit the leading `v`. Keep exact, minor and latest stable aliases on one digest, plus the major alias starting at version 1. Keep prereleases on exact and commit tags. Mirror each GHCR index to Docker Hub and verify the digest before updating the overview. Treat an already-published stable digest as a downstream dependency when choosing how to retry failed jobs.

## Validation and handoff

Read the recipes before running them. A first run can download pinned tools or images. Tests must use isolated state; a syntax check or stubbed workflow cannot establish that a deployed service or registry works.

| Change | Checks and evidence |
| --- | --- |
| Compose or example settings | `make config` renders the published chart and local overlay with the public example. Check operator overrides using a disposable environment. |
| Picker or integration | `make test` covers chart syntax, unit tests, strict Python types, lint, workflow fixtures and spelling. |
| Packaging or exported files | `make test-image` builds and exercises the picker in a read-only, network-isolated container. `make build-platforms` checks all published architectures. |
| Web, editor or repository configuration | Install the locked Node dependencies and run `make test-precommit`. Use `git diff --check` to inspect whitespace. |
| Documentation or API docstrings | `make docs` builds Zensical in strict mode and parses the sitemap. Verify links, anchors, navigation and the changed reader task. |
| Workflow helpers | `make test-workflows` uses fixtures for tag handling, notifications and mirror verification. |

Use the [contributor guide](docs/CONTRIBUTING.md#validate-a-change) for prerequisites. In the handoff, name the branch, head SHA, PR, changed behavior and exact checks run. Record skips and their reasons. Distinguish fixture results, container checks, live verification and any remaining review or publishing steps.
