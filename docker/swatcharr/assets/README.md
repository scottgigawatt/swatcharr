<!--
  Copyright 2025-2026 Scott Gigawatt

  SPDX-License-Identifier: Apache-2.0

  README.md: Identify the source and local integration of the Swatcharr stylesheets.
  -->

# Swatcharr stylesheets

Swatcharr serves 42 original palettes and eleven official palettes from [theme.park revision `722485d`](https://github.com/themepark-dev/theme.park/tree/722485d78664c6592ced94493cdaf4330923a20e). The original styles use the [Apache License 2.0](../LICENSE) and share the color roles in [original-base.css](shared/original-base.css). The bundled theme.park styles, calendar rules, wordmarks, and 4K and anime artwork retain the [upstream MIT license](shared/THEME-PARK-LICENSE.txt).

Each participating app serves the selected stylesheet from its own address. The stylesheet loads the app's base rules, the shared palette and any selected add-ons, in that order. Local imports and asset URLs keep these files on the same origin. App-specific scopes limit each add-on to the clients it supports. The Homepage and Stash styles use shared palette values for their navigation, controls, and cards. The Jellyfin Web adapter also sets its Material UI palette variables.

The qBittorrent adapter maps the shared palette to the stock Web UI's color roles. Swatcharr publishes these styles alongside the shared palettes. The preparation helper adds the loader to a local copy of the matching upstream Web UI and retains its license files.
