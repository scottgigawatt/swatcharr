#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# prepare.py: Build an alternate qBittorrent Web UI from matching upstream source.
#

"""Add Swatcharr to a local copy of qBittorrent's versioned Web UI."""

import argparse
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

BUNDLE = Path(__file__).resolve().parents[2]
LOADER = (
    '<script defer data-swatcharr-app="qbittorrent" src="swatcharr/shared/load-theme.js"></script>'
)


def _check_version(source: Path, expected: str) -> None:
    """Match the requested image version against qBittorrent's stable version macros."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", expected):
        raise ValueError("Use the stable qBittorrent version in X.Y.Z form.")

    #
    # The 5.2 release tree stores the same macros in the CMake header template.
    #
    version_header = source / "src/base/version.h"
    if not version_header.is_file():
        version_header = version_header.with_suffix(".h.in")
    header = version_header.read_text(encoding="utf-8")
    for field, value in zip(("MAJOR", "MINOR", "BUGFIX"), expected.split("."), strict=True):
        if not re.search(rf"^#define QBT_VERSION_{field}\s+{value}\b", header, re.MULTILINE):
            raise ValueError(f"The source does not match qBittorrent {expected}.")
    if not (
        re.search(r"^#define QBT_VERSION_BUILD\s+0\b", header, re.MULTILINE)
        and re.search(r'^#define QBT_VERSION_STATUS\s+""', header, re.MULTILINE)
    ):
        raise ValueError("Use a stable qBittorrent source release.")


def _web_path(root: Path, value: str) -> Path:
    """Keep resource files inside the expected public and private directories."""
    path = Path(value)
    if not path.parts or path.parts[0] not in {"public", "private"}:
        raise ValueError(f"Unexpected Web UI resource path: {value!r}.")
    resolved = (root / path).resolve()
    if ".." in path.parts or not resolved.is_relative_to(root / path.parts[0]):
        raise ValueError(f"Unexpected Web UI resource path: {value!r}.")
    return resolved


def _copy_web_ui(source: Path, target: Path) -> None:
    """Copy qBittorrent's declared resources and attach the loader to the signed-in UI."""
    manifest = ElementTree.parse(source / "webui.qrc")
    resources = manifest.findall("./qresource[@prefix='/www']/file")
    for item in resources:
        name = (item.text or "").strip()
        origin = _web_path(source, name)
        destination = _web_path(target, item.get("alias", name))
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, destination)

    for entry in ("public/index.html", "private/index.html"):
        if not (target / entry).is_file():
            raise ValueError(f"The Web UI manifest is missing {entry}.")

    #
    # Private top-level dialog documents load in iframes with their own styles.
    # Fetchable fragments under views/ inherit the signed-in page's styles.
    #
    for entry in (target / "private").glob("*.html"):
        page = entry.read_text(encoding="utf-8")
        if entry.name == "index.html" or page.lstrip().lower().startswith("<!doctype html>"):
            if page.count("</body>") != 1 or "data-swatcharr-app" in page:
                raise ValueError(f"Unexpected qBittorrent Web UI document: {entry.name}.")
            entry.write_text(page.replace("</body>", f"{LOADER}\n</body>"), encoding="utf-8")


def prepare(source: Path, destination: Path, version: str, lrelease: str | None = None) -> None:
    """Prepare a new directory without overwriting an existing alternate interface.

    Args:
        source: Root of a trusted, extracted qBittorrent source release.
        destination: New directory beneath an existing parent directory.
        version: Stable version reported by the target qBittorrent instance.
        lrelease: Optional Qt tool for compiling Web UI translation catalogs.
    """
    source = source.resolve()
    _check_version(source, version)
    web_source = source / "src/webui/www"
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)

    #
    # Publish only a complete bundle, and keep any earlier version available for rollback.
    #
    with TemporaryDirectory(dir=destination.parent) as temporary:
        ready = Path(temporary).resolve() / "webui"
        _copy_web_ui(web_source, ready)
        for license_file in source.glob("COPYING*"):
            if license_file.is_file():
                shutil.copyfile(license_file, ready / license_file.name)
        #
        # Keep the loader with the UI and reserve separate mounts for published styles.
        #
        integration = ready / "private/swatcharr"
        loader = integration / "shared/load-theme.js"
        loader.parent.mkdir(parents=True)
        shutil.copyfile(BUNDLE / "assets/shared/load-theme.js", loader)
        (integration / "state").mkdir()
        (integration / "published").mkdir()

        if lrelease:
            translations = ready / "translations"
            translations.mkdir()
            for catalog in sorted((web_source / "translations").glob("webui_*.ts")):
                compiled = translations / catalog.with_suffix(".qm").name
                subprocess.run([lrelease, str(catalog), "-qm", str(compiled)], check=True)

        destination.mkdir()
        try:
            ready.rename(destination)
        except OSError:
            destination.rmdir()
            raise


def main() -> None:
    """Assemble a version-matched alternate Web UI before enabling it in qBittorrent."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Version reported by qBittorrent.")
    parser.add_argument("--lrelease", help="Qt lrelease executable for non-English Web UI locales.")
    parser.add_argument("source", type=Path, help="Extracted qBittorrent source root.")
    parser.add_argument("destination", type=Path, help="New version-specific Web UI directory.")
    args = parser.parse_args()
    try:
        prepare(args.source, args.destination, args.version, args.lrelease)
    except FileExistsError:
        parser.exit(1, f"Destination already exists. Choose a new directory: {args.destination}\n")
    except (OSError, ValueError, subprocess.CalledProcessError, ElementTree.ParseError) as error:
        parser.exit(1, f"Could not prepare the qBittorrent Web UI: {error}\n")


if __name__ == "__main__":
    main()
