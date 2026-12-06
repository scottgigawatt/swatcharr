#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# test_swatcharr_server.py: Exercise the picker HTTP contract and shared stylesheet.
#

"""Test the local Swatcharr picker with disposable files and an ephemeral loopback port."""

import json
import subprocess
import sys
import tempfile
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from xml.etree import ElementTree

from docker.swatcharr.app.server import (
    CATALOG,
    STYLESHEETS,
    PickerHandler,
    read_selection,
    save_theme,
    trusted_host,
)


class SwatcharrServerTests(unittest.TestCase):
    """Exercise browser requests and independent app-container reads."""

    def setUp(self) -> None:
        """Use local fixtures for UI files, preferences, and HTTP traffic."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.selection = self.directory / "selected.css"
        save_theme(self.selection, "default")

        #
        # Bind the HTTP handler to this test’s files so requests never reach real picker state.
        #
        class Handler(PickerHandler):
            app_dir = self.directory
            selection = self.selection

            def log_message(self, format: str, *args: object) -> None:
                """Keep expected rejected requests out of the test output."""

        #
        # Register cleanup in reverse shutdown order so failed assertions cannot strand a server thread.
        #
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(self.server.server_close)
        serving = Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        serving.start()
        self.addCleanup(serving.join)
        self.addCleanup(self.server.shutdown)
        self.origin = f"http://127.0.0.1:{self.server.server_port}"

    def request(
        self,
        method: str,
        path: str,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        """Read the complete response so socket cleanup never masks a failure."""
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)

        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def test_switch_and_restore_default(self) -> None:
        """The single public file always reflects the browser's acknowledged choice."""
        self.assertEqual(read_selection(self.selection).theme, "default")
        seed = Path(__file__).resolve().parents[2] / "docker/swatcharr/state/selected.css"
        default_stylesheet = seed.read_text()
        self.assertIn("SPDX-License-Identifier: Apache-2.0", default_stylesheet)
        self.assertEqual(self.selection.read_text(), default_stylesheet)
        headers = {"Origin": self.origin, "Content-Type": "application/json"}

        #
        # Compare each acknowledged choice with the stylesheet that application containers read.
        #
        for item in CATALOG["themes"]:
            theme = item["id"]
            with self.subTest(theme=theme):
                addons = [] if theme == "default" else [addon["id"] for addon in CATALOG["addons"]]
                payload = json.dumps({"theme": theme, "addons": addons}).encode()
                self.assertEqual(
                    self.request("POST", "/api/theme", payload, headers), (200, payload)
                )
                self.assertEqual(self.request("GET", "/api/theme"), (200, payload))
                self.assertEqual(read_selection(self.selection), (theme, tuple(addons)))
                self.assertEqual(self.selection.stat().st_mode & 0o777, 0o644)
                stylesheet = self.selection.read_text()
                self.assertTrue(stylesheet.startswith(default_stylesheet))
                self.assertTrue(stylesheet.startswith(STYLESHEETS[theme]))

    def test_catalog_follows_this_project(self) -> None:
        """A second NAS with a smaller preset must see only its own apps and eligible add-ons."""
        save_theme(self.selection, "nord", ("calendar",))

        #
        # Hide inapplicable add-ons without deleting the preference from the saved stylesheet.
        #
        with (
            patch.object(PickerHandler, "preset", "Boudoirr"),
            patch.object(PickerHandler, "services", ["stash", "swatcharr"]),
        ):
            self.assertEqual(
                json.loads(self.request("GET", "/api/theme")[1]), {"theme": "nord", "addons": []}
            )
            self.assertEqual(read_selection(self.selection).addons, ("calendar",))
            code, result = self.request("GET", "/api/catalog")
            catalog = json.loads(result)
            self.assertEqual(code, 200)
            self.assertEqual(catalog["preset"], "Boudoirr")
            self.assertEqual(catalog["apps"], ["Swatcharr", "Stash"])
            self.assertEqual(catalog["addons"], [])
            self.assertEqual(catalog["themes"], CATALOG["themes"])
            headers = {"Origin": self.origin, "Content-Type": "application/json"}
            self.assertEqual(
                self.request(
                    "POST", "/api/theme", b'{"theme":"dark","addons":["calendar"]}', headers
                )[0],
                400,
            )

    def test_new_addons_list_only_supported_apps(self) -> None:
        """Darker panels can apply to Lidarr without enabling unrelated 4K logos."""
        with patch.object(PickerHandler, "services", ["lidarr"]):
            code, result = self.request("GET", "/api/catalog")

        self.assertEqual(code, 200)
        self.assertEqual(
            {addon["id"]: addon["apps"] for addon in json.loads(result)["addons"]},
            {"calendar": ["Lidarr"], "darker-panels": ["Lidarr"]},
        )

    def test_anime_logo_requires_sonarr_anime(self) -> None:
        """Offer the anime add-on only for the separately provisioned Sonarr instance."""
        for services, expected in (
            (["sonarr"], []),
            (["sonarr", "sonarr-anime"], [["Sonarr Anime"]]),
        ):
            with self.subTest(services=services), patch.object(PickerHandler, "services", services):
                result = json.loads(self.request("GET", "/api/catalog")[1])
                self.assertEqual(
                    [addon["apps"] for addon in result["addons"] if addon["id"] == "anime-logo"],
                    expected,
                )

    def test_rejected_requests_preserve_the_choice(self) -> None:
        """A foreign origin, form, oversized body, or unlisted palette cannot save."""
        headers = {"Origin": self.origin, "Content-Type": "application/json"}
        valid = b'{"theme":"hotline"}'

        #
        # Each rejected request must leave the previous selection readable.
        #
        for body, request_headers, status in (
            (valid, {**headers, "Origin": "https://untrusted.example"}, 403),
            (valid, {"Content-Type": "application/json"}, 403),
            (valid, {**headers, "Content-Type": "text/plain"}, 415),
            (b"x" * 257, headers, 413),
            (b"invalid-json", headers, 400),
            (b'{"theme":"../../outside"}', headers, 400),
            (b'{"theme":[]}', headers, 400),
            (b"null", headers, 400),
            (b'{"theme":"default","addons":["calendar"]}', headers, 400),
            (b'{"theme":"nord","addons":[null]}', headers, 400),
            (b'{"theme":"nord","addons":"calendar"}', headers, 400),
        ):
            with self.subTest(body=body, request_headers=request_headers):
                self.assertEqual(
                    self.request("POST", "/api/theme", body, request_headers)[0], status
                )
                self.assertEqual(read_selection(self.selection).theme, "default")

    def test_local_and_explicit_private_proxy_names(self) -> None:
        """A matching Origin on a rebound public name still cannot change the theme."""
        for authority in (
            "nas",
            "nas.local:8080",
            "nas.home.arpa.",
            "localhost",
            "127.0.0.1:8080",
            "[::1]:8080",
            "media.example.test:443",
        ):
            with self.subTest(authority=authority):
                self.assertTrue(trusted_host(authority, "MEDIA.example.test."))

        for authority in (
            "unknown.example",
            "nas.local.example",
            "[invalid",
            "nas.local:70000",
            "evil.test@nas.local",
            "unknown.example/path",
        ):
            with self.subTest(authority=authority):
                self.assertFalse(trusted_host(authority, "media.example.test"))

        #
        # A matching browser origin alone cannot authorize an unlisted Host header.
        #
        headers = {
            "Host": "rebound.example",
            "Origin": "http://rebound.example",
            "Content-Type": "application/json",
        }
        self.assertEqual(self.request("POST", "/api/theme", b'{"theme":"nord"}', headers)[0], 403)
        self.assertEqual(read_selection(self.selection).theme, "default")

    def test_failed_publish_preserves_state(self) -> None:
        """Remove only the pending write when publishing fails."""
        headers = {"Origin": self.origin, "Content-Type": "application/json"}

        #
        # Fail the final rename after writing the temporary stylesheet.
        #
        with (
            patch("os.replace", side_effect=OSError("disposable failure")),
            self.assertLogs("swatcharr", level="ERROR") as logs,
        ):
            self.assertEqual(
                self.request("POST", "/api/theme", b'{"theme":"nord"}', headers)[0], 500
            )

        self.assertEqual(
            logs.records[0].getMessage(),
            "Could not save the theme. Check state directory permissions.",
        )
        self.assertEqual(list(self.directory.iterdir()), [self.selection])
        self.assertEqual(read_selection(self.selection).theme, "default")

    def test_unrecognized_state_can_be_replaced(self) -> None:
        """An explicit selection can repair manually edited state without erasing it on startup."""
        self.selection.write_text("/* An unrecognized choice. */")
        save_theme(self.selection, "default", only_if_missing=True)
        with self.assertLogs("swatcharr", level="WARNING") as logs:
            self.assertEqual(self.request("GET", "/api/theme")[0], 409)
        self.assertIn("The saved stylesheet is unrecognized.", logs.records[0].getMessage())
        self.assertEqual(self.selection.read_text(), "/* An unrecognized choice. */")
        headers = {"Origin": self.origin, "Content-Type": "application/json"}
        with self.assertLogs("swatcharr", level="INFO") as logs:
            self.assertEqual(
                self.request("POST", "/api/theme", b'{"theme":"nord"}', headers)[0], 200
            )
        self.assertEqual(logs.records[0].getMessage(), "Saved theme nord (add-ons: none).")
        self.assertEqual(read_selection(self.selection).theme, "nord")

    def test_bundled_assets_revalidate_and_preferences_stay_fresh(self) -> None:
        """Revalidate cached assets without caching mutable stack state."""
        asset = self.directory / "index.html"
        asset.write_text("bundled picker")
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        self.addCleanup(connection.close)

        connection.request("GET", "/")
        response = connection.getresponse()
        self.assertEqual(response.getheader("Cache-Control"), "private, no-cache")
        validator = response.getheader("ETag")
        assert validator is not None
        self.assertEqual(response.read(), b"bundled picker")
        self.assertEqual(
            self.request("GET", "/", headers={"If-None-Match": f"W/{validator}"}), (304, b"")
        )

        asset.write_text("updated picker")
        self.assertEqual(
            self.request("GET", "/", headers={"If-None-Match": validator}),
            (200, b"updated picker"),
        )

        for route in ("/api/catalog", "/api/theme", "/api/diagnostics"):
            with self.subTest(route=route):
                connection.request("GET", route, headers={"If-None-Match": "*"})
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.getheader("Cache-Control"), "no-store")
                self.assertIsNone(response.getheader("ETag"))
                response.read()

    def test_diagnostics_report_is_redacted_and_read_only(self) -> None:
        """Distinguish a working, missing, and invalid selection without modifying it."""
        code, payload = self.request("GET", "/api/diagnostics")
        self.assertEqual(code, 200)
        report = json.loads(payload)
        self.assertEqual(set(report), {"version", "bundle_present", "selection", "app_ids"})
        self.assertEqual(report["selection"], "ready")
        self.selection.unlink()
        self.assertEqual(
            json.loads(self.request("GET", "/api/diagnostics")[1])["selection"], "missing"
        )
        self.assertFalse(self.selection.exists())

        self.selection.write_text("operator content")
        self.assertEqual(
            json.loads(self.request("GET", "/api/diagnostics")[1])["selection"], "unrecognized"
        )
        self.assertEqual(self.selection.read_text(), "operator content")

    def test_doctor_command_does_not_initialize_state(self) -> None:
        """Run the actual CLI with a missing selection directory."""
        directory = self.directory / "missing"
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                str(PickerHandler.app_dir / "server.py"),
                "--state-dir",
                str(directory),
                "--doctor",
            ],
            capture_output=True,
            check=True,
            timeout=5,
        )
        report = json.loads(result.stdout)
        self.assertEqual(report["selection"], "missing")
        self.assertTrue(report["bundle_present"])
        self.assertFalse(directory.exists())

    def test_serves_only_picker_assets(self) -> None:
        """The page loads from the bundle, while state and Python source remain private."""
        (self.directory / "index.html").write_text("bundled picker")
        self.assertEqual(self.request("GET", "/"), (200, b"bundled picker"))
        self.assertEqual(self.request("GET", "/index.html?v=2"), (200, b"bundled picker"))

        #
        # Only catalog images are public in the preview directory.
        #
        previews = self.directory / "previews"
        previews.mkdir()
        (previews / "hotline-banner.webp").write_bytes(b"banner")
        (previews / "hotline-sonarr.webp").write_bytes(b"screenshot")
        (previews / "addon-calendar.webp").write_bytes(b"calendar")
        (previews / "unlisted.webp").write_bytes(b"private")
        self.assertEqual(self.request("GET", "/previews/hotline-banner.webp"), (200, b"banner"))
        self.assertEqual(self.request("GET", "/previews/hotline-sonarr.webp"), (200, b"screenshot"))
        self.assertEqual(self.request("GET", "/previews/addon-calendar.webp"), (200, b"calendar"))
        self.assertEqual(self.request("GET", "/previews/addon-unlisted.webp")[0], 404)
        self.assertEqual(self.request("GET", "/previews/unlisted.webp")[0], 404)

        #
        # Homepage and the standalone picker share one logo without exposing other files.
        #
        code, logo = self.request("GET", "/assets/shared/swatcharr.svg")
        self.assertEqual(code, 200)
        self.assertEqual(ElementTree.fromstring(logo).tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(self.request("GET", "/assets/shared/unlisted.svg")[0], 404)
        self.assertEqual(self.request("GET", "/assets/shared/citrus-signal.css")[0], 200)
        self.assertEqual(self.request("GET", "/assets/shared/original-base.css")[0], 200)
        self.assertEqual(self.request("GET", "/previews/citrus-signal-banner.webp")[0], 404)

        self.assertEqual(self.request("GET", "/previews/../server.py")[0], 404)
        self.assertEqual(self.request("GET", "/server.py")[0], 404)
        self.assertEqual(self.request("GET", "/../selected.css")[0], 404)
