#
# Copyright 2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# test_swatcharr_export.py: Exercise versioned exports through a stable directory.
#

"""Verify atomic client asset publication without Docker or operator state."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docker.swatcharr.app.server import publish_assets


class SwatcharrExportTests(unittest.TestCase):
    """Exercise the on-disk contract shared with downstream client containers."""

    def setUp(self) -> None:
        """Use separate fixture directories for the image, state, and client mount."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.bundle = root / "bundle"
        self.published = root / "published"
        self.loader = self.bundle / "assets/shared/load-theme.js"
        self.loader.parent.mkdir(parents=True)
        self.loader.write_text("console.log('one');", encoding="utf-8")
        (self.bundle / "LICENSE").write_text("License text", encoding="utf-8")
        (self.bundle / "hooks").mkdir()
        (self.bundle / "hooks/init.sh").write_text("#!/bin/sh", encoding="utf-8")
        self.saved = root / "state/selected.css"
        self.saved.parent.mkdir()
        self.saved.write_text("Existing selection", encoding="utf-8")
        self.manifest = self.published / "revision.txt"

    def test_update_retains_previous_assets_at_the_same_mount(self) -> None:
        """The manifest changes only when published files change."""
        first = publish_assets(self.bundle, self.published)
        self.assertEqual(publish_assets(self.bundle, self.published), first)

        self.loader.write_text("console.log('two');", encoding="utf-8")
        second = publish_assets(self.bundle, self.published)

        first_dir = self.published / "revisions" / first
        second_dir = self.published / "revisions" / second
        self.assertNotEqual(first, second)
        self.assertEqual(self.manifest.read_text().strip(), second)
        self.assertEqual(
            (first_dir / "assets/shared/load-theme.js").read_text(), "console.log('one');"
        )
        self.assertEqual(
            (second_dir / "assets/shared/load-theme.js").read_text(), "console.log('two');"
        )
        self.assertTrue((second_dir / "LICENSE").is_file())
        self.assertFalse((second_dir / "hooks").exists())
        self.assertEqual(self.saved.read_text(), "Existing selection")

    def test_failed_manifest_switch_keeps_previous_revision_active(self) -> None:
        """A failed final rename leaves the complete previous export in service."""
        first = publish_assets(self.bundle, self.published)
        self.loader.write_text("console.log('two');", encoding="utf-8")

        with (
            patch.object(Path, "replace", side_effect=OSError("could not switch manifest")),
            self.assertRaisesRegex(OSError, "could not switch manifest"),
        ):
            publish_assets(self.bundle, self.published)

        self.assertEqual(self.manifest.read_text().strip(), first)
        self.assertEqual(
            {path.name for path in self.published.iterdir()}, {"revision.txt", "revisions"}
        )
        snapshot = self.published / "revisions" / first
        self.assertEqual(
            (snapshot / "assets/shared/load-theme.js").read_text(), "console.log('one');"
        )

    def test_incomplete_bundle_cannot_replace_existing_export(self) -> None:
        """Missing image files are rejected before the published selection changes."""
        first = publish_assets(self.bundle, self.published)
        self.loader.unlink()

        with self.assertRaisesRegex(ValueError, "missing the shared browser loader"):
            publish_assets(self.bundle, self.published)

        self.assertEqual(self.manifest.read_text().strip(), first)
