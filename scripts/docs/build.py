#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# build.py: Stage the Swatcharr gallery and build the versioned documentation.
#

"""Build Zensical from tracked guides and the picker catalog without changing either."""

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from textwrap import indent
from typing import NotRequired, TypedDict, cast

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "docker/swatcharr/app"
COLLECTIONS = {
    "default": "App default",
    "studio": "Swatcharr Studio",
    "original": "Swatcharr Originals",
    "gradient": "Swatcharr Gradients",
    "holiday": "Holidays & observances",
    "gallery": "theme.park",
}
STABLE_TAG = re.compile(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


class Palette(TypedDict):
    """Catalog fields used when publishing a picker screenshot."""

    id: str
    name: str
    appearance: list[str]
    collection: NotRequired[str]


def _render_cards(cards: list[str]) -> str:
    """Render a Markdown card grid without losing the inline image attributes."""
    items = "\n\n".join(cards)
    return f'<div class="grid cards" markdown>\n\n{items}\n\n</div>'


def _stage_gallery(stage: Path, assets: Path) -> None:
    """Stage one image per palette and group cards by the picker’s appearance metadata."""
    payload = (APP / "catalog.js").read_text(encoding="utf-8")
    catalog = cast(
        dict[str, list[Palette]],
        json.loads(payload.split("globalThis.swatcharrCatalog = ", 1)[1].strip().removesuffix(";")),
    )
    sections: dict[str, dict[str, list[str]]] = {name: {} for name in COLLECTIONS}

    for palette in catalog["themes"]:
        palette_id = palette["id"]
        if not re.fullmatch(r"[a-z0-9-]+", palette_id):
            raise ValueError(f"Invalid palette ID: {palette_id}")

        image = f"{palette_id}-radarr.webp"
        source = APP / "previews" / image
        if not source.is_file():
            raise FileNotFoundError(f"Missing gallery screenshot: {source}")

        shutil.copyfile(source, assets / image)
        collection = palette.get("collection", "gallery")
        appearance = "light" if "light" in palette["appearance"] else "dark"
        if palette_id == "default":
            collection = appearance = "default"

        label = palette["name"]
        card = (
            f"- **{label}**\n\n"
            f"    ![Radarr movie library with {label}](assets/palettes/{image})"
            f'{{ .on-glb loading=lazy data-gallery="{collection}-{appearance}" }}'
        )
        sections[collection].setdefault(appearance, []).append(card)

    parts: list[str] = []
    for collection, heading in COLLECTIONS.items():
        groups = sections[collection]
        if not groups:
            continue

        parts.append(f"## {heading}")
        for appearance in ("default", "light", "dark"):
            if cards := groups.get(appearance):
                grid = _render_cards(cards)
                if len(groups) > 1:
                    parts.append(f'=== "{appearance.title()} palettes"\n\n{indent(grid, "    ")}')
                else:
                    if appearance != "default":
                        parts.append(f"**{appearance.title()} palettes**")
                    parts.append(grid)

    (stage / "palette-sections.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def _build_config(stage: Path, tag: str) -> str:
    """Point Zensical at the staging tree and retain the published release in the title."""
    text = (ROOT / "zensical.toml").read_text(encoding="utf-8")
    relative = stage.relative_to(ROOT).as_posix()
    text = text.replace('base_path = ["."]', f'base_path = [".", "{relative}"]', 1)
    if tag:
        title: object = tomllib.loads(text)["project"]["site_name"]
        if not isinstance(title, str):
            raise ValueError("Zensical site_name must be a string.")
        text = text.replace(
            f"site_name = {json.dumps(title)}",
            f"site_name = {json.dumps(f'{title} · {tag}', ensure_ascii=False)}",
            1,
        )

    return text


def main() -> None:
    """Build a strict static site from a disposable staging tree."""
    tag = os.environ.get("SWATCHARR_DOCS_RELEASE", "")
    if tag and not STABLE_TAG.fullmatch(tag):
        raise SystemExit("Set SWATCHARR_DOCS_RELEASE to a stable vX.Y.Z tag.")

    #
    # Place both temporary paths in the project so Zensical resolves links and
    # Python imports as it does for the checked-in configuration.
    #
    with (
        TemporaryDirectory(prefix=".docs-build-", dir=ROOT) as temporary,
        NamedTemporaryFile(
            prefix=".zensical-", suffix=".toml", dir=ROOT, mode="w", encoding="utf-8"
        ) as config,
    ):
        stage = Path(temporary)
        version = f"={tag[1:]}" if tag else ""
        (stage / "image-version.txt").write_text(
            f"ARG SWATCHARR_VERSION{version}\n", encoding="utf-8"
        )
        config.write(_build_config(stage, tag))
        config.flush()
        #
        # Write only gallery assets to a directory this build owns. Keep the
        # tracked documentation paths in place for Git history.
        #
        assets = ROOT / "docs/assets/palettes"
        try:
            assets.mkdir()
        except FileExistsError:
            raise SystemExit(
                "The generated docs/assets/palettes path already exists. "
                "Finish the other docs build or inspect the leftover path."
            ) from None

        try:
            _stage_gallery(stage, assets)
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "zensical",
                    "build",
                    "--strict",
                    "--clean",
                    "-f",
                    config.name,
                ],
                cwd=ROOT,
                check=True,
            )
        finally:
            shutil.rmtree(assets)


if __name__ == "__main__":
    main()
