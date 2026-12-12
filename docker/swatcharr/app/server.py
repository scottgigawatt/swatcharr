#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# server.py: Serve the Swatcharr picker and save the shared app stylesheet.
#

"""Serve the stack's theme preference using only the Python standard library."""

import argparse
import json
import logging
import os
import re
from contextlib import ExitStack
from errno import EEXIST, ENOTEMPTY
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from threading import Lock
from typing import Literal, NamedTuple, NotRequired, TypedDict, cast
from urllib.parse import urlsplit

LOGGER = logging.getLogger("swatcharr")


class Theme(TypedDict):
    """A named palette and its representative gallery colors."""

    id: str
    name: str
    swatches: list[str]
    screenshots: list[str]
    collection: NotRequired[Literal["original", "gradient", "studio", "holiday"]]
    appearance: list[Literal["light", "dark", "gradient"]]


class Addon(TypedDict):
    """An optional visual change for a specific group of apps."""

    id: str
    name: str
    description: str
    preview: str
    apps: list[str]


class Catalog(TypedDict):
    """Metadata bundled and tested with the offline picker."""

    themes: list[Theme]
    addons: list[Addon]
    apps: dict[str, str]


class DoctorReport(TypedDict):
    """Read-only findings for the local bundle and selection."""

    version: str
    bundle_present: bool
    selection: Literal["ready", "missing", "unrecognized", "unreadable", "read-only"]
    app_ids: list[str]


class Selection(NamedTuple):
    """One preference shared by the apps in this generated project."""

    theme: str
    addons: tuple[str, ...] = ()


#
# The offline picker reads the same catalog as a browser script.
#
catalog_source = Path(__file__).with_name("catalog.js").read_text(encoding="utf-8")
CATALOG = cast(
    Catalog,
    json.loads(
        catalog_source.split("globalThis.swatcharrCatalog = ", 1)[1].strip().removesuffix(";")
    ),
)

#
# A fresh state volume needs the same header as the generated selected.css seed.
#
DEFAULT_SHEET = """/*
 * Copyright 2025-2026 Scott Gigawatt
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * selected.css: Apply the stack's theme and optional add-ons.
 */
"""
STYLESHEETS = {
    item["id"]: DEFAULT_SHEET
    + (
        ""
        if item["id"] == "default"
        else f'\n@import url("../assets/base.css");\n@import url("../shared/{item["id"]}.css");\n'
    )
    for item in CATALOG["themes"]
}
ADDON_RULES = {
    item["id"]: f'@import url("../shared/{item["id"]}.css");\n' for item in CATALOG["addons"]
}

#
# Expose only the picker assets used by the browser.
#
PUBLIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
    "/swatcharr.css": ("swatcharr.css", "text/css; charset=utf-8"),
    "/catalog.js": ("catalog.js", "text/javascript; charset=utf-8"),
    "/swatcharr.js": ("swatcharr.js", "text/javascript; charset=utf-8"),
}

#
# Limit gallery routes to the images named in the catalog.
#
for theme in CATALOG["themes"]:
    if not theme["screenshots"]:
        continue

    has_banner = theme["id"] != "default" and "collection" not in theme
    subjects = ["banner", *theme["screenshots"]] if has_banner else theme["screenshots"]
    for subject in subjects:
        filename = f"previews/{theme['id']}-{subject}.webp"
        PUBLIC_FILES[f"/{filename}"] = (filename, "image/webp")

for addon in CATALOG["addons"]:
    filename = f"previews/addon-{addon['id']}.webp"
    PUBLIC_FILES[f"/{filename}"] = (filename, "image/webp")


def read_selection(selection: Path) -> Selection:
    """Accept only the exact local imports the picker can write."""
    content = selection.read_text(encoding="utf-8")

    for theme, stylesheet in STYLESHEETS.items():
        if not content.startswith(stylesheet):
            continue

        remaining = content.removeprefix(stylesheet)
        addons = tuple(key for key, rule in ADDON_RULES.items() if rule in remaining)

        if remaining == "".join(ADDON_RULES[key] for key in addons) and (
            not addons or theme != "default"
        ):
            return Selection(theme, addons)

    raise ValueError("The saved theme is unrecognized. Choose a theme to replace it.")


def save_theme(
    selection: Path, theme: str, addons: tuple[str, ...] = (), *, only_if_missing: bool = False
) -> None:
    """Atomically publish a palette and all its add-ons in one complete stylesheet."""
    stylesheet = STYLESHEETS[theme] + "".join(ADDON_RULES[key] for key in addons)
    temporary = NamedTemporaryFile(dir=selection.parent, delete=False, mode="w", encoding="utf-8")

    try:
        with temporary:
            temporary.write(stylesheet)

            #
            # Other app containers need read access under their own user IDs.
            #
            os.fchmod(temporary.fileno(), 0o644)

        if only_if_missing:
            #
            # Keep a selection published by another process during startup.
            #
            try:
                os.link(temporary.name, selection)
            except FileExistsError:
                pass
        else:
            os.replace(temporary.name, selection)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def publish_assets(bundle: Path, destination: Path, choice: Selection) -> str:
    """Publish an immutable client asset revision and switch its public manifest.

    Only browser assets and license notices are exported. The stable destination
    can be mounted read-only by clients. A failed export leaves the active
    manifest unchanged, and previous revisions remain available for rollback.
    """
    if destination.resolve().is_relative_to(bundle.resolve()):
        raise ValueError("The export directory must be outside the Swatcharr bundle.")

    assets = bundle / "assets"
    if assets.is_symlink() or not (assets / "shared/load-theme.js").is_file():
        raise ValueError("The Swatcharr bundle is missing the shared browser loader.")
    license_file = bundle / "LICENSE"
    if not license_file.is_file():
        raise ValueError("The Swatcharr bundle is missing its license notice.")

    paths = sorted(assets.rglob("*"))
    revisions = destination / "revisions"
    revisions.mkdir(parents=True, exist_ok=True)
    digest = sha256()

    #
    # Stage on the same filesystem and hash the exact bytes that will be published.
    #
    with TemporaryDirectory(dir=revisions, prefix=".staging-") as temporary:
        staged = Path(temporary) / "revision"
        staged.mkdir()
        for entry in [license_file, *paths]:
            if entry.is_symlink():
                raise ValueError("The Swatcharr asset bundle must not contain symbolic links.")
            if entry.is_dir():
                continue
            relative = entry.relative_to(bundle)
            content = entry.read_bytes()
            target = staged / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            target.chmod(0o644)
            digest.update(relative.as_posix().encode("utf-8") + b"\0")
            digest.update(sha256(content).digest())

        revision = digest.hexdigest()
        published = revisions / revision
        try:
            staged.rename(published)
        except OSError as error:
            #
            # Another startup can finish publishing the same complete revision first.
            #
            if (
                error.errno not in {EEXIST, ENOTEMPTY}
                or not published.is_dir()
                or published.is_symlink()
            ):
                raise

    #
    # Declare the revision active once its complete set of client sheets is visible.
    #
    ClientAssets(destination, revision).apply(choice, activate=True)
    return revision


def _stage_public_file(path: Path, content: bytes, cleanup: ExitStack) -> Path:
    """Prepare the complete replacement beside the currently visible file."""
    pending = NamedTemporaryFile(dir=path.parent, delete=False)
    temporary_path = Path(pending.name)
    cleanup.callback(temporary_path.unlink, missing_ok=True)
    with pending:
        pending.write(content)
        os.fchmod(pending.fileno(), 0o644)

    return temporary_path


def _write_public_file(path: Path, content: bytes) -> None:
    """Replace a public stylesheet or manifest without exposing partial content."""
    with ExitStack() as cleanup:
        _stage_public_file(path, content, cleanup).replace(path)


def _restore_public_file(path: Path, previous: bytes | None) -> None:
    """Best-effort restore after a failed save; restart reconciles from canonical state."""
    try:
        if previous is None:
            path.unlink(missing_ok=True)
        else:
            _write_public_file(path, previous)
    except OSError:
        LOGGER.exception("Could not restore a client stylesheet. Restart Swatcharr to reconcile.")


#
# Each client serves the same export from its own origin and has its own layout CSS.
#
CLIENT_LAYOUTS = {
    "bazarr": "bazarr/base.css",
    "homepage": "homepage/base.css",
    "jellyfin": "jellyfin/base.css",
    "lidarr": "lidarr/base.css",
    "nzbget": "nzbget/base.css",
    "prowlarr": "prowlarr/base.css",
    "qbittorrent": "qbittorrent/base.css",
    "radarr": "radarr/base.css",
    "sonarr": "sonarr/sonarr-base.css",
    "sonarr-v5": "sonarr/sonarr-v5-base.css",
    "stash": "stash/base.css",
    "whisparr": "whisparr/base.css",
}


class ClientAssets(NamedTuple):
    """Versioned browser assets shared with downstream clients."""

    directory: Path
    revision: str

    def apply(
        self, choice: Selection, *, selection: Path | None = None, activate: bool = False
    ) -> None:
        """Commit client sheets before recording the active revision or saving a choice."""
        with ExitStack() as cleanup, ExitStack() as rollback:
            staged = self._stage_stylesheets(choice, cleanup)
            if activate:
                manifest = self.directory / "revision.txt"
                staged.append(
                    (manifest, _stage_public_file(manifest, f"{self.revision}\n".encode(), cleanup))
                )

            for target, pending in staged:
                try:
                    previous = target.read_bytes()
                except FileNotFoundError:
                    previous = None

                pending.replace(target)
                rollback.callback(_restore_public_file, target, previous)

            if selection is not None:
                save_theme(selection, choice.theme, choice.addons)
            rollback.pop_all()

    def _stage_stylesheets(self, choice: Selection, cleanup: ExitStack) -> list[tuple[Path, Path]]:
        """Check every output directory before changing any live stylesheet."""
        asset_root = self.directory / "revisions" / self.revision / "assets"
        asset_url = f"../published/revisions/{self.revision}/assets"
        staged: list[tuple[Path, Path]] = []
        for app, layout in CLIENT_LAYOUTS.items():
            client = "sonarr" if app == "sonarr-v5" else app
            filename = "selected-v5.css" if app == "sonarr-v5" else "selected.css"
            target = self.directory / "selection" / client / filename
            target.parent.mkdir(parents=True, exist_ok=True)

            stylesheet = DEFAULT_SHEET
            if choice.theme != "default":
                imports = [layout, f"shared/{choice.theme}.css"]
                imports.extend(f"shared/{addon}.css" for addon in choice.addons)
                for item in imports:
                    if not (asset_root / item).is_file():
                        raise FileNotFoundError(f"The Swatcharr export is missing asset {item}.")

                stylesheet += "\n" + "".join(
                    f'@import url("{asset_url}/{item}");\n' for item in imports
                )

            staged.append((target, _stage_public_file(target, stylesheet.encode(), cleanup)))
        return staged


def diagnose(selection: Path, bundle: Path, services: list[str], version: str) -> DoctorReport:
    """Check local integration files and selection health without contacting apps or writing state."""
    report: DoctorReport = {
        "version": version,
        "bundle_present": all(
            (bundle / name).is_file()
            for name in (
                "hooks/90-swatcharr.sh",
                "hooks/91-swatcharr.sh",
                "assets/shared/original-base.css",
                "integrations/stash/swatcharr.yml",
                "integrations/qbittorrent/prepare.py",
            )
        ),
        "selection": "ready",
        "app_ids": [key for key in CATALOG["apps"] if key in services],
    }

    try:
        read_selection(selection)
    except FileNotFoundError:
        report["selection"] = "missing"
    except ValueError:
        report["selection"] = "unrecognized"
    except OSError:
        report["selection"] = "unreadable"
    else:
        if not os.access(selection.parent, os.W_OK | os.X_OK):
            report["selection"] = "read-only"

    return report


def trusted_host(authority: str, allowed_host: str) -> bool:
    """Allow local names, literal addresses, or an explicitly configured DNS hostname."""
    if not re.fullmatch(r"[a-zA-Z0-9.:\[\]-]+", authority):
        return False

    try:
        parsed = urlsplit(f"//{authority}")
        hostname = (parsed.hostname or "").removesuffix(".")

        #
        # Accessing the parsed port validates its range and syntax.
        #
        if parsed.port == 0 or not hostname:
            return False
    except ValueError:
        return False

    try:
        ip_address(hostname)
    except ValueError:
        labels = hostname.split(".")

        if not all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels
        ):
            return False

        return (
            len(labels) == 1
            or hostname.endswith((".local", ".localhost", ".home.arpa"))
            or hostname == allowed_host.lower().removesuffix(".")
        )

    return True


class PickerHandler(BaseHTTPRequestHandler):
    """Serve a small same-origin UI; only a JSON POST can change the theme."""

    app_dir = Path(__file__).resolve().parent
    selection = Path("/state/selected.css")
    client_assets: ClientAssets | None = None
    selection_lock = Lock()
    shared_dir = app_dir.parent / "assets/shared"
    preset = os.environ.get("SWATCHARR_PRESET", "")
    build_version = os.environ.get("SWATCHARR_BUILD_VERSION") or "local"
    release_tag = os.environ.get("SWATCHARR_RELEASE_TAG", "")
    services = os.environ.get("SWATCHARR_SERVICES", ",".join(CATALOG["apps"])).split(",")
    allowed_host = os.environ.get("SWATCHARR_ALLOWED_HOST", "")
    timeout = 10

    def respond(
        self, status: int, content_type: str, body: bytes, *, etag: str | None = None
    ) -> None:
        """Send an API response or a bundled asset with a cache validator."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-cache" if etag else "no-store")
        if etag:
            self.send_header("ETag", etag)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        )
        self.end_headers()
        if body:
            self.wfile.write(body)

    def json_response(
        self,
        status: int,
        **fields: str | tuple[str, ...] | list[str] | list[Theme] | list[Addon] | None,
    ) -> None:
        """Use the same response format for updates and validation failures."""
        self.respond(status, "application/json", json.dumps(fields).encode("utf-8"))

    def available_apps(self) -> list[str]:
        """Report the supported apps selected in this deployment."""
        return [name for key, name in CATALOG["apps"].items() if key in self.services]

    def available_addons(self) -> list[Addon]:
        """Show only the applicable apps beside each add-on."""
        apps = set(self.available_apps())
        result: list[Addon] = []

        for item in CATALOG["addons"]:
            matches = [name for name in item["apps"] if name in apps]
            if matches:
                result.append({**item, "apps": matches})

        return result

    def do_GET(self) -> None:
        """Return the current selection or one of the bundled picker files."""
        path = self.path.partition("?")[0]

        if path == "/api/catalog":
            self.json_response(
                200,
                preset=self.preset,
                version=self.build_version,
                release_tag=self.release_tag,
                themes=CATALOG["themes"],
                addons=self.available_addons(),
                apps=self.available_apps(),
                app_ids=[key for key in CATALOG["apps"] if key in self.services],
            )
            return

        if path == "/api/diagnostics":
            report = diagnose(
                self.selection, self.app_dir.parent, self.services, self.build_version
            )
            self.respond(200, "application/json", json.dumps(report).encode("utf-8"))
            return

        if path == "/api/theme":
            try:
                choice = read_selection(self.selection)
            except ValueError:
                LOGGER.warning("The saved stylesheet is unrecognized. Choose a replacement theme.")
                self.json_response(
                    409, error="The saved stylesheet is unrecognized. Choose a replacement."
                )
                return
            except OSError:
                LOGGER.exception("Could not read the saved theme. Check the state directory.")
                self.json_response(
                    500, error="Could not read the saved theme. Check the state directory."
                )
                return

            #
            # Hide saved add-ons whose apps are absent from this stack.
            #
            available = {item["id"] for item in self.available_addons()}
            self.json_response(
                200, theme=choice.theme, addons=[key for key in choice.addons if key in available]
            )
            return

        asset = PUBLIC_FILES.get(path)
        directory = self.app_dir

        #
        # Resolve shared assets at the paths used by the offline picker.
        #
        if path.startswith("/assets/shared/"):
            name = path.removeprefix("/assets/shared/")
            directory = self.shared_dir
            if name == "swatcharr.svg":
                asset = (name, "image/svg+xml")
            elif (
                name.endswith(".css")
                and (name == "original-base.css" or name.removesuffix(".css") in STYLESHEETS)
                and name != "default.css"
            ):
                asset = (name, "text/css; charset=utf-8")

        if asset is None:
            self.json_response(404, error="Unknown path.")
            return

        filename, content_type = asset

        try:
            content = (directory / filename).read_bytes()
        except OSError:
            LOGGER.exception("Could not read the Swatcharr files.")
            self.json_response(
                500, error="Could not read the Swatcharr files. Check the app directory."
            )
            return

        etag = f'"{sha256(content).hexdigest()}"'
        validators = self.headers.get("If-None-Match", "").split(",")
        if any(value.strip().removeprefix("W/") in {etag, "*"} for value in validators):
            self.respond(304, content_type, b"", etag=etag)
        else:
            self.respond(200, content_type, content, etag=etag)

    def do_POST(self) -> None:
        """Accept a supported theme from the picker origin."""
        if self.path != "/api/theme":
            self.json_response(404, error="Unknown path.")
            return

        #
        # After TLS termination, the proxy must forward the browser's original host.
        #
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")

        if (
            not host
            or origin not in (f"http://{host}", f"https://{host}")
            or not trusted_host(host, self.allowed_host)
        ):
            self.json_response(
                403,
                error=(
                    "Open Swatcharr at its LAN address, or set SWATCHARR_ALLOWED_HOST "
                    "to the reverse proxy hostname and forward the original Host header."
                ),
            )
            return

        if self.headers.get_content_type() != "application/json":
            self.json_response(415, error="Send the theme as JSON.")
            return

        #
        # Require one bounded body length before reading the selection.
        #
        lengths = self.headers.get_all("Content-Length", [])

        if (
            self.headers.get("Transfer-Encoding")
            or len(lengths) != 1
            or not lengths[0].isascii()
            or not lengths[0].isdecimal()
            or len(lengths[0]) > 3
        ):
            self.json_response(400, error="A single bounded Content-Length is required.")
            return

        length = int(lengths[0])

        if not 0 < length <= 256:
            self.json_response(413, error="The theme selection exceeds the size limit.")
            return

        #
        # Discard partial requests if the connection closes early.
        #
        body = self.rfile.read(length)
        if len(body) != length:
            self.json_response(400, error="The theme selection was incomplete. Try again.")
            return

        try:
            payload: object = json.loads(body.decode("utf-8"))
        except ValueError:
            self.json_response(400, error="Invalid JSON.")
            return

        fields = cast(dict[str, object], payload) if isinstance(payload, dict) else {}
        theme = fields.get("theme")

        if (
            set(fields) - {"theme", "addons"}
            or not isinstance(theme, str)
            or theme not in STYLESHEETS
        ):
            self.json_response(400, error="Choose a listed theme.")
            return

        requested = fields.get("addons", [])
        allowed = {item["id"] for item in self.available_addons()}

        if not isinstance(requested, list):
            self.json_response(400, error="Choose listed add-ons.")
            return

        items = cast(list[object], requested)
        if any(not isinstance(item, str) or item not in allowed for item in items) or (
            items and theme == "default"
        ):
            self.json_response(400, error="Choose add-ons available for this theme and stack.")
            return

        #
        # Write add-ons in catalog order for a reproducible stylesheet.
        #
        addons = tuple(key for key in ADDON_RULES if key in items)

        try:
            with self.selection_lock:
                if self.client_assets:
                    self.client_assets.apply(Selection(theme, addons), selection=self.selection)
                else:
                    save_theme(self.selection, theme, addons)
        except OSError:
            message = "Could not save the theme. Check state directory permissions."
            if self.client_assets:
                message = "Could not publish the theme. Check state and asset permissions."
            LOGGER.exception(message)
            self.json_response(500, error=message)
            return

        LOGGER.info("Saved theme %s (add-ons: %s).", theme, ", ".join(addons) or "none")
        self.json_response(200, theme=theme, addons=addons)


def main() -> None:
    """Start the picker and initialize only a new state directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="0.0.0.0", help="Interface to listen on.")
    parser.add_argument("--port", type=int, default=8080, help="TCP port to listen on.")
    parser.add_argument(
        "--state-dir", type=Path, default=Path("/state"), help="Writable theme state."
    )
    parser.add_argument(
        "--publish-dir",
        type=Path,
        default=os.environ.get("SWATCHARR_PUBLISH_DIR"),
        help="Publish client browser assets to a writable directory (SWATCHARR_PUBLISH_DIR).",
    )
    parser.add_argument("--doctor", action="store_true", help="Print a redacted diagnostic report.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    selection = args.state_dir / "selected.css"
    if args.doctor:
        print(
            json.dumps(
                diagnose(
                    selection,
                    PickerHandler.app_dir.parent,
                    PickerHandler.services,
                    PickerHandler.build_version,
                ),
                indent=2,
            )
        )
        return

    if args.publish_dir is not None:
        published = args.publish_dir.resolve()
        state = selection.parent.resolve()
        if published.is_relative_to(state) or state.is_relative_to(published):
            parser.error("The asset export and theme state must use separate directories.")

    selection.parent.mkdir(parents=True, exist_ok=True)

    if not selection.exists():
        save_theme(selection, "default", only_if_missing=True)

    if args.publish_dir is not None:
        try:
            choice = read_selection(selection)
        except ValueError:
            #
            # Preserve the unrecognized selection for diagnosis and recovery.
            #
            LOGGER.warning("The saved theme is unrecognized. Using app styles in the export.")
            choice = Selection("default")

        revision = publish_assets(PickerHandler.app_dir.parent, args.publish_dir, choice)
        PickerHandler.client_assets = ClientAssets(args.publish_dir, revision)
        LOGGER.info("Published client assets for revision %s.", revision)

    PickerHandler.selection = selection

    with ThreadingHTTPServer((args.bind, args.port), PickerHandler) as server:
        LOGGER.info("Swatcharr listening on %s:%d.", args.bind, server.server_port)
        server.serve_forever()


if __name__ == "__main__":
    main()
