#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# palette-gallery.py: Publish the picker screenshots in the documentation.
#

"""Build the Radarr gallery from the same catalog and screenshots as the picker."""

import json
from pathlib import Path

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import File, Files

APP = Path(__file__).resolve().parents[1] / "docker/swatcharr/app"
COLLECTIONS = {
    "default": "App default",
    "studio": "Swatcharr Studio",
    "original": "Swatcharr Originals",
    "gradient": "Swatcharr Gradients",
    "holiday": "Holidays & observances",
    "gallery": "theme.park",
}


def on_files(files: Files, config: MkDocsConfig) -> Files:
    """Expose one local Radarr screenshot per picker palette in catalog order."""
    source = (APP / "catalog.js").read_text(encoding="utf-8")
    catalog = json.loads(
        source.split("globalThis.swatcharrCatalog = ", 1)[1].strip().removesuffix(";")
    )
    sections: dict[str, list[str]] = {name: [] for name in COLLECTIONS}
    for palette in catalog["themes"]:
        palette_id = palette["id"]
        image = f"{palette_id}-radarr.webp"
        image_uri = f"assets/palettes/{image}"
        files.append(File.generated(config, image_uri, abs_src_path=str(APP / "previews" / image)))
        collection = "default" if palette_id == "default" else palette.get("collection", "gallery")
        name = palette["name"]
        sections[collection].append(
            f"- **{name}**\n\n    [![Radarr movie library with {name}]({image_uri}){{ loading=lazy }}]({image_uri})"
        )

    page = [
        "# Palette gallery",
        "Compare every Swatcharr palette on the same Radarr movie library. "
        "Select a screenshot to view it at full size.",
        "[Poster sources and artwork credits](https://github.com/scottgigawatt/swatcharr"
        "/tree/main/docker/swatcharr/app/previews#radarr-gallery).",
    ]
    for collection, heading in COLLECTIONS.items():
        page.extend(
            (
                f"## {heading}",
                '<div class="grid cards" markdown>',
                "\n\n".join(sections[collection]),
                "</div>",
            )
        )
    files.append(File.generated(config, "palette-gallery.md", content="\n\n".join(page) + "\n"))
    return files
