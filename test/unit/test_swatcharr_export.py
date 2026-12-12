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

from docker.swatcharr.app.server import (
    CLIENT_LAYOUTS,
    ClientAssets,
    Selection,
    publish_assets,
    read_selection,
)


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
        (self.bundle / "integrations").mkdir()
        (self.bundle / "integrations/.publish-dir-v1").write_text("1.0.0\n", encoding="utf-8")
        for name in [*CLIENT_LAYOUTS.values(), "shared/dracula.css"]:
            asset = self.bundle / "assets" / name
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_text("/* Fixture stylesheet */\n", encoding="utf-8")

        self.saved = root / "state/selected.css"
        self.saved.parent.mkdir()
        self.saved.write_text("Existing selection", encoding="utf-8")
        self.manifest = self.published / "revision.txt"

    def test_update_retains_previous_assets_at_the_same_mount(self) -> None:
        """The manifest changes only when published files change."""
        first = publish_assets(self.bundle, self.published, Selection("default"))
        self.assertEqual(publish_assets(self.bundle, self.published, Selection("default")), first)

        self.loader.write_text("console.log('two');", encoding="utf-8")
        second = publish_assets(self.bundle, self.published, Selection("default"))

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
        self.assertFalse((second_dir / "integrations").exists())
        self.assertEqual(self.saved.read_text(), "Existing selection")

    def test_failed_manifest_switch_keeps_previous_revision_active(self) -> None:
        """A failed final rename restores client styles and leaves the prior revision active."""
        first = publish_assets(self.bundle, self.published, Selection("dracula"))
        client = self.published / "selection/radarr/selected.css"
        previous = client.read_bytes()
        self.loader.write_text("console.log('two');", encoding="utf-8")
        replace_file = Path.replace

        def fail_manifest(path: Path, target: Path) -> Path:
            """Allow client sheets to switch before simulating a failed activation."""
            if target == self.manifest:
                raise OSError("could not switch manifest")
            return replace_file(path, target)

        with (
            patch.object(Path, "replace", autospec=True, side_effect=fail_manifest),
            self.assertRaisesRegex(OSError, "could not switch manifest"),
        ):
            publish_assets(self.bundle, self.published, Selection("dracula"))

        self.assertEqual(self.manifest.read_text().strip(), first)
        self.assertEqual(client.read_bytes(), previous)
        self.assertEqual(
            {path.name for path in self.published.iterdir()},
            {"revision.txt", "revisions", "selection"},
        )
        snapshot = self.published / "revisions" / first
        self.assertEqual(
            (snapshot / "assets/shared/load-theme.js").read_text(), "console.log('one');"
        )

    def test_incomplete_bundle_cannot_replace_existing_export(self) -> None:
        """Missing image files are rejected before the published selection changes."""
        first = publish_assets(self.bundle, self.published, Selection("default"))
        self.loader.unlink()

        with self.assertRaisesRegex(ValueError, "missing the shared browser loader"):
            publish_assets(self.bundle, self.published, Selection("default"))

        self.assertEqual(self.manifest.read_text().strip(), first)

    def test_missing_active_palette_keeps_current_revision(self) -> None:
        """An incomplete palette cannot replace the exported client styles or manifest."""
        first = publish_assets(self.bundle, self.published, Selection("dracula"))
        (self.bundle / "assets/shared/dracula.css").unlink()
        client = self.published / "selection/radarr/selected.css"
        original = client.read_bytes()

        with self.assertRaisesRegex(FileNotFoundError, "missing asset shared/dracula.css"):
            publish_assets(self.bundle, self.published, Selection("dracula"))

        self.assertEqual(self.manifest.read_text().strip(), first)
        self.assertEqual(client.read_bytes(), original)

    def test_client_imports_reference_the_active_revision_and_sonarr_layout(self) -> None:
        """Client URLs follow the image revision while retaining the selected palette."""
        first = publish_assets(self.bundle, self.published, Selection("default"))
        ClientAssets(self.published, first).apply(Selection("dracula"), selection=self.saved)
        sonarr = self.published / "selection/sonarr"
        self.assertIn("sonarr/sonarr-base.css", (sonarr / "selected.css").read_text())
        self.assertIn("sonarr/sonarr-v5-base.css", (sonarr / "selected-v5.css").read_text())
        client = self.published / "selection/radarr/selected.css"
        self.assertIn(f"/{first}/assets/shared/dracula.css", client.read_text())
        qbittorrent = self.published / "selection/qbittorrent/selected.css"
        self.assertIn(f"/{first}/assets/qbittorrent/base.css", qbittorrent.read_text())

        self.loader.write_text("console.log('updated');", encoding="utf-8")
        second = publish_assets(self.bundle, self.published, read_selection(self.saved))

        self.assertIn(f"/{second}/assets/shared/dracula.css", client.read_text())
        self.assertNotIn(first, client.read_text())
        self.assertIn(f"/{second}/assets/qbittorrent/base.css", qbittorrent.read_text())
        self.assertEqual(read_selection(self.saved), Selection("dracula"))

    def test_failed_commit_restores_changed_clients_and_canonical_selection(self) -> None:
        """A preference save with a failed rename can be retried without losing the old choice."""
        revision = publish_assets(self.bundle, self.published, Selection("default"))
        assets = ClientAssets(self.published, revision)
        assets.apply(Selection("dracula"), selection=self.saved)
        root = self.published / "selection"
        (root / "bazarr/selected.css").write_bytes(b"\xff")
        original = {path: path.read_bytes() for path in root.rglob("*.css")}
        replace_file = Path.replace

        def fail_jellyfin(path: Path, target: Path) -> Path:
            """Fail after the earlier clients have already switched."""
            if target == root / "jellyfin/selected.css":
                raise OSError("client export denied")
            return replace_file(path, target)

        with (
            patch.object(Path, "replace", autospec=True, side_effect=fail_jellyfin),
            self.assertRaisesRegex(OSError, "client export denied"),
        ):
            assets.apply(Selection("default"), selection=self.saved)

        self.assertEqual(read_selection(self.saved), Selection("dracula"))
        self.assertEqual({path: path.read_bytes() for path in root.rglob("*.css")}, original)
        assets.apply(Selection("default"), selection=self.saved)
        self.assertEqual(read_selection(self.saved), Selection("default"))
        self.assertNotIn("@import", (root / "radarr/selected.css").read_text())
