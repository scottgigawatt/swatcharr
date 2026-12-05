#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# test_swatcharr_native.py: Verify native web-client mounts and CSS entry points.
#

"""Keep the shared picker isolated from each app's existing customization files."""

import unittest
from pathlib import Path


class NativeSwatcharrTests(unittest.TestCase):
    """Exercise the native Homepage, Jellyfin Web, and Stash integrations."""

    def test_stash_plugin_exposes_only_the_bundled_styles_and_stack_selection(self) -> None:
        """Keep application settings and credentials outside the Stash plugin's public routes."""
        root = Path(__file__).resolve().parents[2] / "docker/swatcharr/integrations/stash"
        manifest = (root / "swatcharr.yml").read_text()
        self.assertIn("    - assets/load-theme.js", manifest)
        mounts = [line.strip() for line in manifest.splitlines() if line.strip().startswith("/")]
        self.assertEqual(mounts, ["/assets: assets", "/shared: shared", "/state: state"])
        script = (root.parents[1] / "assets/stash/load-theme.js").read_text()
        self.assertIn("plugin/swatcharr/assets/state/selected.css", script)
        self.assertIn('selection.searchParams.set("v"', script)
