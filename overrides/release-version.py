#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# release-version.py: Render the stable release in the site header and image examples.
#

"""Keep the site header and Connect apps example on the same stable release."""

import os
import re

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.exceptions import ConfigurationError
from mkdocs.structure.files import Files
from mkdocs.structure.pages import Page

STABLE_TAG = re.compile(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def on_config(config: MkDocsConfig) -> MkDocsConfig:
    """Validate the optional release tag and add it to the site name."""
    tag = os.environ.get("SWATCHARR_DOCS_RELEASE", "")
    if tag:
        if not STABLE_TAG.fullmatch(tag):
            raise ConfigurationError("Set SWATCHARR_DOCS_RELEASE to a stable vX.Y.Z tag.")
        config.site_name = f"{config.site_name} · {tag}"
    config.extra["swatcharr_docs_release"] = tag
    return config


def on_page_markdown(markdown: str, *, page: Page, config: MkDocsConfig, files: Files) -> str:
    """Set the Dockerfile's default image tag for the published integration guide."""
    tag = config.extra["swatcharr_docs_release"]
    if page.file.src_uri != "integrations.md" or not tag:
        return markdown

    build_arg = "\nARG SWATCHARR_VERSION\n"
    if markdown.count(build_arg) != 1:
        raise ConfigurationError("Keep one SWATCHARR_VERSION build argument in integrations.md.")
    return markdown.replace(build_arg, f"\nARG SWATCHARR_VERSION={tag[1:]}\n")
