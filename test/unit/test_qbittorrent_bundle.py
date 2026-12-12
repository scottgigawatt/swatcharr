#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# test_qbittorrent_bundle.py: Verify local Web UI preparation and failure handling.
#

"""Exercise qBittorrent bundle preparation with a minimal upstream resource tree."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from docker.swatcharr.integrations.qbittorrent.prepare import prepare


class QBittorrentBundleTests(unittest.TestCase):
    """Check the copied resources, HTML changes, and ownership of generated files."""

    def setUp(self) -> None:
        """Create the version and resource manifests without downloading qBittorrent."""
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.web = self.source / "src/webui/www"
        self.output = self.root / "prepared"
        self.html = "<!DOCTYPE html>\n<html><body>Page</body></html>\n"
        version = self.source / "src/base/version.h"
        version.parent.mkdir(parents=True)
        version.write_text(
            "#define QBT_VERSION_MAJOR 5\n#define QBT_VERSION_MINOR 3\n"
            "#define QBT_VERSION_BUGFIX 1\n#define QBT_VERSION_BUILD 0\n"
            '#define QBT_VERSION_STATUS ""\n',
            encoding="utf-8",
        )
        for path in ("public/index.html", "private/index.html", "private/download.html"):
            page = self.web / path
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(self.html, encoding="utf-8")
        (self.web / "private/views").mkdir()
        (self.web / "private/views/preferences.html").write_text("<div>Settings</div>\n")
        (self.web / "private/unused.html").write_text(self.html)
        (self.source / "COPYING").write_text("Upstream license notice\n")
        self.manifest = self.web / "webui.qrc"
        self.manifest.write_text(
            "<RCC><qresource prefix='/www'>"
            "<file>public/index.html</file><file>private/index.html</file>"
            "<file>private/download.html</file>"
            "<file alias='private/views/options.html'>private/views/preferences.html</file>"
            "</qresource></RCC>",
            encoding="utf-8",
        )

    def test_prepare_private_pages_and_theme_mounts(self) -> None:
        """Keep the public login intact and load the palette in the main page and dialog."""
        prepare(self.source, self.output, "5.3.1")
        private = self.output / "private"
        self.assertEqual((self.output / "public/index.html").read_text(), self.html)
        for file in ("index.html", "download.html"):
            self.assertIn('data-swatcharr-app="qbittorrent"', (private / file).read_text())
        self.assertEqual((private / "views/options.html").read_text(), "<div>Settings</div>\n")
        self.assertFalse((private / "unused.html").exists())
        self.assertEqual((self.output / "COPYING").read_text(), "Upstream license notice\n")
        integration = private / "swatcharr"
        self.assertTrue((integration / "shared/load-theme.js").is_file())
        for mount in ("state", "published"):
            self.assertEqual(list((integration / mount).iterdir()), [])
        self.assertEqual((self.web / "private/index.html").read_text(), self.html)

    def test_protect_existing_destination(self) -> None:
        """An existing bundle remains available even if preparation is repeated."""
        self.output.mkdir()
        marker = self.output / "original"
        marker.touch()
        with self.assertRaises(FileExistsError):
            prepare(self.source, self.output, "5.3.1")
        self.assertEqual(list(self.output.iterdir()), [marker])

    def test_reject_mismatched_version(self) -> None:
        """An image and source mismatch leaves no output to accidentally activate."""
        with self.assertRaisesRegex(ValueError, "does not match"):
            prepare(self.source, self.output, "5.2.4")
        self.assertFalse(self.output.exists())

    def test_reject_outside_resource_paths(self) -> None:
        """The manifest may refer only to files within the public and private roots."""
        self.manifest.write_text(
            "<RCC><qresource prefix='/www'>"
            "<file alias='private/../outside'>private/index.html</file>"
            "</qresource></RCC>"
        )
        with self.assertRaisesRegex(ValueError, "resource path"):
            prepare(self.source, self.output, "5.3.1")
        self.assertFalse(self.output.exists())
        self.assertFalse((self.root / "outside").exists())

    def test_compile_optional_translations(self) -> None:
        """Compile Qt catalogs locally when the operator supplies a tool."""
        translations = self.web / "translations"
        translations.mkdir()
        french = translations / "webui_fr.ts"
        french.touch()
        with patch("docker.swatcharr.integrations.qbittorrent.prepare.subprocess.run") as run:
            prepare(self.source, self.output, "5.3.1", "lrelease")
        run.assert_called_once()
        command: list[str] = run.call_args.args[0]
        self.assertEqual(command[:3], ["lrelease", str(french.resolve()), "-qm"])
        self.assertEqual(Path(command[3]).name, "webui_fr.qm")
        self.assertTrue((self.output / "translations").is_dir())
