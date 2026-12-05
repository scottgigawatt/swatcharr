#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# selection_fuzzer.py: Check saved palette round trips against the bundled catalog.
#

"""Exercise palette persistence using disposable selection files."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

#
# The native engine is installed only in the fuzzing image. The repository
# supplies types for the three functions used here.
#
import atheris  # pyright: ignore[reportMissingModuleSource]

with atheris.instrument_imports():
    from docker.swatcharr.app.server import (
        ADDON_RULES,
        STYLESHEETS,
        Selection,
        read_selection,
        save_theme,
    )


def check_selection(data: bytes, path: Path) -> None:
    """Verify a palette round trip and check which edited stylesheets are accepted."""
    if not data:
        return

    themes = tuple(STYLESHEETS)
    theme = themes[data[0] % len(themes)]
    flags = data[1] if len(data) > 1 else 0
    addons = tuple(
        name
        for index, name in enumerate(ADDON_RULES)
        if theme != "default" and flags & (1 << index)
    )
    save_theme(path, theme, addons)
    if read_selection(path) != Selection(theme, addons):
        raise AssertionError("The saved selection changed on reload.")

    #
    # Start from a real selection so edits explore both recognized and rejected
    # stylesheets. Accepted text must describe exactly the canonical imports.
    #
    if len(data) < 3:
        return

    original = path.read_bytes()
    start = data[2] % (len(original) + 1)
    edited = original[:start] + data[3:259] + original[start:]
    path.write_bytes(edited)
    try:
        selected = read_selection(path)
    except ValueError:
        return

    expected = STYLESHEETS[selected.theme] + "".join(ADDON_RULES[key] for key in selected.addons)
    if expected != path.read_text(encoding="utf-8"):
        raise AssertionError("The reader accepted a noncanonical selection.")


def main() -> None:
    """Keep the test state private to this process for the full fuzz run."""
    with TemporaryDirectory() as directory:
        path = Path(directory) / "selected.css"
        atheris.Setup(sys.argv, lambda data: check_selection(data, path))
        atheris.Fuzz()


if __name__ == "__main__":
    main()
