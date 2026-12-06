/*
 * Copyright 2025-2026 Scott Gigawatt
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * catalog.js: Share the same theme names, swatches and add-ons with offline previews.
 */

globalThis.swatcharrCatalog = {
  "themes": [
    {
      "id": "default",
      "name": "App default",
      "swatches": ["#20252d", "#667789", "#a3bed1"],
      "screenshots": ["sonarr", "jellyfin", "homepage"],
      "appearance": []
    },
    {
      "id": "aquamarine",
      "name": "Aquamarine",
      "swatches": ["#0b3161", "#47918a", "#12afa0"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "dark",
      "name": "Dark",
      "swatches": ["#141414", "#3a3a3a", "#dddddd"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "dracula",
      "name": "Dracula",
      "swatches": ["#282a36", "#44475a", "#50fa7b"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark"]
    },
    {
      "id": "hotline",
      "name": "Hotline",
      "swatches": ["#155fa5", "#ad5eaa", "#f765b8"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "hotpink",
      "name": "Hotpink",
      "swatches": ["#004249", "#204c80", "#fb3f62"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "maroon",
      "name": "Maroon",
      "swatches": ["#220a25", "#4c1533", "#d28c99"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "nord",
      "name": "Nord",
      "swatches": ["#2e3440", "#434c5e", "#79b8ca"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark"]
    },
    {
      "id": "organizr",
      "name": "Organizr",
      "swatches": ["#1f1f1f", "#333333", "#2cabe3"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark"]
    },
    {
      "id": "overseerr",
      "name": "Overseerr",
      "swatches": ["#111827", "#1f2937", "#a78bfa"],
      "screenshots": ["sonarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "plex",
      "name": "Plex",
      "swatches": ["#25272b", "#424353", "#e5a00d"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "space-gray",
      "name": "Space Gray",
      "swatches": ["#253237", "#576c75", "#9cb4bf"],
      "screenshots": ["sonarr", "radarr", "bazarr"],
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "field-notes",
      "name": "Field Notes",
      "swatches": ["#e8dfc5", "#657044", "#92291f"],
      "screenshots": ["sonarr", "jellyfin", "homepage"],
      "collection": "original",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "porcelain",
      "name": "Porcelain",
      "swatches": ["#e6ece6", "#82ab9a", "#173ea0"],
      "screenshots": [],
      "collection": "original",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "kiln",
      "name": "Kiln",
      "swatches": ["#261b16", "#984430", "#f2a46e"],
      "screenshots": [],
      "collection": "original",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "circuit-breaker",
      "name": "Circuit Breaker",
      "swatches": ["#121d26", "#50778b", "#ff8843"],
      "screenshots": [],
      "collection": "original",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "blacklight",
      "name": "Blacklight",
      "swatches": ["#171226", "#6753af", "#dcf784"],
      "screenshots": [],
      "collection": "original",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "alpine-punch",
      "name": "Alpine Punch",
      "swatches": ["#162820", "#547f52", "#ffa894"],
      "screenshots": [],
      "collection": "original",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "citrus-signal",
      "name": "Citrus Signal",
      "swatches": ["#ffec72", "#49b78c", "#17523f"],
      "screenshots": [],
      "collection": "gradient",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "prism-spill",
      "name": "Prism Spill",
      "swatches": ["#ffb8aa", "#a06de6", "#651544"],
      "screenshots": [],
      "collection": "gradient",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "glacier-veil",
      "name": "Glacier Veil",
      "swatches": ["#ecf0f2", "#8aabba", "#315577"],
      "screenshots": [],
      "collection": "gradient",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "moonpool",
      "name": "Moonpool",
      "swatches": ["#101b25", "#385f68", "#b8e1c8"],
      "screenshots": [],
      "collection": "gradient",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "afterburn",
      "name": "Afterburn",
      "swatches": ["#180e17", "#a92f32", "#ffbb88"],
      "screenshots": [],
      "collection": "gradient",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "violet-static",
      "name": "Violet Static",
      "swatches": ["#1f1145", "#7549ec", "#74f7ef"],
      "screenshots": [],
      "collection": "gradient",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "sundial",
      "name": "Sundial",
      "swatches": ["#241113", "#af5028", "#ffd26d"],
      "screenshots": [],
      "collection": "studio",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "ice-relay",
      "name": "Ice Relay",
      "swatches": ["#dff1ee", "#3e8f9b", "#1c4e96"],
      "screenshots": [],
      "collection": "studio",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "oil-slick",
      "name": "Oil Slick",
      "swatches": ["#101820", "#723a95", "#d4f38d"],
      "screenshots": ["sonarr", "jellyfin", "homepage"],
      "collection": "studio",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "paper-kites",
      "name": "Paper Kites",
      "swatches": ["#fff0bf", "#d97c44", "#194e58"],
      "screenshots": [],
      "collection": "studio",
      "appearance": ["light", "gradient"]
    },
    {
      "id": "signal-bloom",
      "name": "Signal Bloom",
      "swatches": ["#35152e", "#bb5379", "#fbd476"],
      "screenshots": ["sonarr", "jellyfin", "homepage"],
      "collection": "studio",
      "appearance": ["dark", "gradient"]
    },
    {
      "id": "obsidian-wire",
      "name": "Obsidian Wire",
      "swatches": ["#141314", "#7b4b3c", "#ffd6b4"],
      "screenshots": [],
      "collection": "studio",
      "appearance": ["dark", "gradient"]
    }
  ],
  "addons": [
    {
      "id": "calendar",
      "name": "Calendar status colors",
      "description": "Color calendar entries by release or download status.",
      "preview": "Radarr calendar with releases grouped by status color",
      "apps": ["Radarr", "Lidarr", "Whisparr", "Whisparr Alt"]
    },
    {
      "id": "wordmark",
      "name": "Header wordmarks",
      "description": "Show the application name in the desktop header.",
      "preview": "Sonarr header with the full Sonarr wordmark",
      "apps": ["Sonarr", "Sonarr Anime", "Prowlarr"]
    },
    {
      "id": "4k-logos",
      "name": "4K logo badges",
      "description": "Show 4K branding on the application logo.",
      "preview": "Radarr wordmark with a gold 4K badge",
      "apps": ["Sonarr", "Sonarr Anime", "Radarr", "Bazarr", "Whisparr", "Whisparr Alt"]
    },
    {
      "id": "darker-panels",
      "name": "Darker panels",
      "description": "Darken navigation and panels while keeping the palette accents.",
      "preview": "The same palette before and after enabling Darker panels",
      "apps": [
        "Sonarr",
        "Sonarr Anime",
        "Radarr",
        "Lidarr",
        "Prowlarr",
        "Bazarr",
        "Whisparr",
        "Whisparr Alt"
      ]
    },
    {
      "id": "anime-logo",
      "name": "Sonarr Anime logo",
      "description": "Use the anime logo in Sonarr Anime.",
      "preview": "The theme.park Sonarr Anime logo",
      "apps": ["Sonarr Anime"]
    }
  ],
  "apps": {
    "swatcharr": "Swatcharr",
    "homepage": "Homepage",
    "radarr": "Radarr",
    "sonarr": "Sonarr",
    "sonarr-anime": "Sonarr Anime",
    "lidarr": "Lidarr",
    "prowlarr": "Prowlarr",
    "bazarr": "Bazarr",
    "nzbget": "NZBGet",
    "jellyfin": "Jellyfin Web",
    "stash": "Stash",
    "whisparr": "Whisparr",
    "whisparr-alt": "Whisparr Alt"
  }
};
