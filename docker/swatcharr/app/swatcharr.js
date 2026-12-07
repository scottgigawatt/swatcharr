/*
 * Copyright 2025-2026 Scott Gigawatt
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * swatcharr.js: Preview the local palette and apply a shared preference to this stack.
 */

"use strict";

const form = document.querySelector("#picker");
const themes = document.querySelector("#themes");
const extras = document.querySelector("#extras");
const choices = document.querySelector("#choices");
const addons = document.querySelector("#addon-choices");
const apply = document.querySelector("#apply");
const revert = document.querySelector("#revert");
const statusMessage = document.querySelector("#status");
const viewer = document.querySelector("#viewer");
const selectedPreview = document.querySelector("#selected-preview");
const diagnosticsPage = document.querySelector("#diagnostics-page");
const diagnosticsChecks = document.querySelector("#diagnostics-checks");
const refreshChecks = document.querySelector("#refresh-diagnostics");
const pageTitle = document.querySelector("#page-title");
const diagnosticsStatus = document.querySelector("#diagnostics-status");
const downloadDiagnostics = document.querySelector("#download-diagnostics");
const themeSearch = document.querySelector("#theme-search");
const themeAppearance = document.querySelector("#theme-appearance");
const viewerOptions = document.querySelector("#viewer-options");
const viewerApp = document.querySelector("#viewer-app");
const viewerCompare = document.querySelector("#viewer-compare");
const bundled = globalThis.swatcharrCatalog;
const actionBar = document.querySelector(".actions");
const navToggle = document.querySelector("#nav-toggle");
const navLinks = [...document.querySelectorAll("#page-links a")];
const offline = location.protocol === "file:";
const settings = document.querySelector("#settings");
const settingsTrigger = document.querySelector("#open-settings");
const transitionEffect = document.querySelector("#transition-effect");
const transitionDuration = document.querySelector("#transition-duration");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const defaultTransition = { effect: "crossfade", duration: 180 };
const transitionStorageKey = "swatcharr.palette-transition";

let catalog;
let saved = null;
let draft = { theme: "default", addons: [] };
let busy = true;
let stylesheet = null;
let pendingStylesheet = null;
let visibleTheme;
let requestedTheme;
let previewRequest = 0;
let runningTransition;
let backgroundFade;
let thumbnailFade;
let viewedTheme;
let screenshotIndex = 0;
let screenshotRequest = 0;
let diagnosticReport;
let diagnosticRequest = 0;

//
// Show recovery advice when the server confirms why a request failed.
//
class PreferenceError extends Error {}

function copyPreference(preference) {
  return { theme: preference.theme, addons: [...preference.addons] };
}

function themeById(id) {
  return catalog.themes.find((theme) => theme.id === id);
}

function message(text, error = false) {
  statusMessage.dataset.error = String(error);
  statusMessage.textContent = text;
}

function difference() {
  return !saved || saved.theme !== draft.theme || saved.addons.join() !== draft.addons.join();
}

//
// Use the same relative image paths in hosted and offline previews.
//
function previewImage(theme, kind) {
  return `previews/${theme.id}-${kind}.webp`;
}

//
// Keep the saved theme in the header while previewing another palette.
//
function showActiveTheme() {
  const theme = saved && themeById(saved.theme);
  const name = theme?.name ?? "Unknown";
  document.querySelector("#current").textContent = name;
  document.querySelector("#mobile-current").textContent = name;
}

//
// Decode a replacement before swapping it in, and ignore images superseded by fast navigation.
//
async function presentScreenshot(src, alt, label) {
  const request = ++screenshotRequest;
  const caption = document.querySelector("#viewer-caption");
  const previous = document.querySelector("#viewer-image");
  const image = new Image();
  image.id = "viewer-image";
  image.alt = alt;
  image.src = src;

  if (!previous) {
    caption.textContent = "Loading preview…";
  }

  try {
    await image.decode();
  } catch {
    if (request === screenshotRequest && viewer.open) {
      previous?.remove();
      caption.textContent = `${label} could not load.`;
    }
    return;
  }

  if (request === screenshotRequest && viewer.open) {
    previous?.remove();
    caption.before(image);
    caption.textContent = label;
  }
}

//
// Keep gallery navigation independent of the draft theme.
//
function showScreenshot() {
  const apps = viewedTheme.screenshots;
  const app = apps[screenshotIndex];
  const name = bundled.apps[app] ?? app;
  const native = themeById("default");
  const canCompare = viewedTheme !== native && native.screenshots.includes(app);
  viewerCompare.hidden = !canCompare;
  if (!canCompare) {
    viewerCompare.setAttribute("aria-pressed", "false");
  }
  const comparing = viewerCompare.getAttribute("aria-pressed") === "true";
  const theme = comparing ? native : viewedTheme;
  document.querySelector("#viewer-credit").textContent = ["sonarr", "bazarr"].includes(app)
    ? "Official theme.park preview"
    : "Captured by Swatcharr";
  viewerApp.value = app;
  presentScreenshot(
    previewImage(theme, app),
    `${name} using ${theme.name}`,
    `${name} · ${theme.name}`
  );
  document.querySelector("#viewer-nav").hidden = apps.length < 2;
}

function openScreenshots(theme) {
  viewedTheme = theme;
  screenshotIndex = 0;
  viewerOptions.hidden = false;
  viewerApp.replaceChildren(
    ...theme.screenshots.map((app) => new Option(bundled.apps[app] ?? app, app))
  );
  viewerCompare.setAttribute("aria-pressed", "false");
  document.querySelector("#viewer-title").textContent = `${theme.name} screenshots`;
  viewer.showModal();
  showScreenshot();
}

function addonImage(addon) {
  return `previews/addon-${addon.id}.webp`;
}

function openAddonPreview(addon) {
  viewedTheme = null;
  viewerOptions.hidden = true;
  document.querySelector("#viewer-title").textContent = addon.name;
  document.querySelector("#viewer-credit").textContent =
    addon.id === "darker-panels" ? "Swatcharr comparison" : "theme.park preview";
  document.querySelector("#viewer-nav").hidden = true;
  viewer.showModal();
  presentScreenshot(addonImage(addon), addon.preview, addon.preview);
}

// Keep one draft when switching pages, including in the file-based preview.
function showPage() {
  const activeLink = navLinks.find((link) => link.hash === location.hash) ?? navLinks[0];
  const showingAddons = activeLink.hash === "#addons";
  const showingDiagnostics = activeLink.hash === "#diagnostics";
  form.hidden = showingDiagnostics;
  diagnosticsPage.hidden = !showingDiagnostics;
  document.querySelector("#themes-page").hidden = showingAddons;
  document.querySelector("#addons").hidden = !showingAddons;
  document.querySelector("#intro").hidden = activeLink.hash !== "#themes";
  pageTitle.textContent = activeLink.textContent;
  apply.textContent = offline
    ? "Apply to preview"
    : showingAddons
      ? "Apply changes"
      : "Apply theme";
  for (const link of navLinks) {
    if (link === activeLink) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  }

  navToggle.setAttribute("aria-expanded", "false");
  if (showingDiagnostics && catalog) {
    refreshDiagnostics();
  }
}

function moveScreenshot(offset) {
  const count = viewedTheme.screenshots.length;
  screenshotIndex = (screenshotIndex + offset + count) % count;
  showScreenshot();
}

function updateTransitionSettings(preference) {
  transitionEffect.value = preference.effect;
  transitionDuration.value = preference.duration;
  const duration = `${transitionDuration.value} ms`;
  document.querySelector("#duration-value").value = duration;
  transitionDuration.setAttribute("aria-valuetext", duration);
  transitionDuration.disabled = reducedMotion.matches || preference.effect === "instant";
  document.querySelector("#motion-status").hidden = !reducedMotion.matches;
  document.documentElement.style.setProperty("--palette-duration", `${transitionDuration.value}ms`);
}

function restoreTransitionSettings() {
  try {
    const preference = JSON.parse(localStorage.getItem(transitionStorageKey));
    if (
      ["crossfade", "blend", "instant"].includes(preference?.effect) &&
      Number.isInteger(preference.duration) &&
      preference.duration >= 100 &&
      preference.duration <= 400 &&
      preference.duration % 10 === 0
    ) {
      return preference;
    }
  } catch {
    // File previews still work when the browser blocks storage.
  }
  return defaultTransition;
}

function changeTransitionSettings(preference) {
  updateTransitionSettings(preference);
  try {
    localStorage.setItem(transitionStorageKey, JSON.stringify(preference));
  } catch {
    // Keep the in-page preference when the browser blocks storage.
  }
}

function paintTheme(theme) {
  theme.swatches.forEach((color, index) => {
    document.documentElement.style.setProperty(["--chip-a", "--chip-b", "--chip-c"][index], color);
  });
  if (theme.collection) {
    document.documentElement.dataset.collection = theme.collection;
  } else {
    delete document.documentElement.dataset.collection;
  }
  document.querySelector("#selected-name").textContent = theme.name;

  //
  // Themes without bundled screenshots use a live color preview.
  //
  const hasPreview = theme.screenshots.length > 0;
  document.querySelector(".poster").hidden = hasPreview;
  selectedPreview.hidden = !hasPreview;

  if (hasPreview && selectedPreview.dataset.theme !== theme.id) {
    selectedPreview.dataset.theme = theme.id;
    selectedPreview.setAttribute("aria-label", `View ${theme.name} screenshots`);
    const image = selectedPreview.querySelector("img") ?? new Image();
    image.alt = "";
    image.src = previewImage(theme, theme.screenshots[0]);
    selectedPreview.prepend(image);
  }
}

// Keep the previous wallpaper behind the controls while the new palette takes over.
function fadePreviousBackground() {
  const backdrop = document.createElement("div");
  backdrop.className = "previous-palette-background";
  backdrop.setAttribute("aria-hidden", "true");
  backdrop.style.background = getComputedStyle(document.body).background;
  document.body.prepend(backdrop);

  const animation = backdrop.animate([{ opacity: 1 }, { opacity: 0 }], {
    duration: Number(transitionDuration.value),
    easing: "ease-in-out"
  });
  animation.finished.then(
    () => backdrop.remove(),
    () => backdrop.remove()
  );
  return animation;
}

function commitPreview(theme, link, request) {
  runningTransition?.skipTransition();
  const effect = !visibleTheme || reducedMotion.matches ? "instant" : transitionEffect.value;
  const root = document.documentElement;
  root.dataset.previewEffect = effect;

  const paint = () => {
    if (request !== previewRequest) {
      link?.remove();
      return;
    }

    // Keep the previous stylesheet active until its replacement is ready to paint.
    stylesheet?.remove();
    stylesheet = link;
    pendingStylesheet = null;
    if (link) {
      link.media = "all";
    }
    paintTheme(theme);
    visibleTheme = theme.id;
  };

  if (effect === "crossfade" && document.startViewTransition) {
    const transition = document.startViewTransition(paint);
    runningTransition = transition;
    transition.ready.catch(() => {});
    transition.finished.finally(() => {
      if (runningTransition === transition) {
        runningTransition = undefined;
      }
    });
    return;
  }

  if (effect !== "instant") {
    backgroundFade = fadePreviousBackground();
  }
  paint();
  if (effect === "crossfade" && !selectedPreview.hidden) {
    thumbnailFade = selectedPreview.querySelector("img").animate([{ opacity: 0 }, { opacity: 1 }], {
      duration: Number(transitionDuration.value),
      easing: "ease-in-out"
    });
  }
}

function previewTheme(theme) {
  if (requestedTheme === theme.id) {
    return;
  }

  requestedTheme = theme.id;
  const request = ++previewRequest;
  pendingStylesheet?.remove();
  pendingStylesheet = null;
  runningTransition?.skipTransition();
  backgroundFade?.cancel();
  thumbnailFade?.cancel();

  if (theme.id === visibleTheme) {
    return;
  }
  if (theme.id === "default") {
    commitPreview(theme, null, request);
    return;
  }

  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.media = "not all";
  const base = offline ? "../assets/shared/" : "/assets/shared/";
  link.href = base + encodeURIComponent(theme.id) + ".css";

  link.addEventListener("load", () => {
    if (pendingStylesheet === link) {
      commitPreview(theme, link, request);
    }
  });
  link.addEventListener("error", () => {
    if (pendingStylesheet === link) {
      pendingStylesheet = null;
      link.remove();
      message("The palette stylesheet could not load. Check the bundled Swatcharr files.", true);
    }
  });

  pendingStylesheet = link;
  document.head.append(link);
}

//
// Build labeled native controls for keyboard navigation.
//
function renderCatalog() {
  const nativeTheme = document.createElement("div");
  nativeTheme.className = "default-theme";
  choices.append(nativeTheme);

  const grids = {};
  for (const [id, name] of [
    ["studio", "Swatcharr Studio"],
    ["original", "Swatcharr originals"],
    ["gradient", "Swatcharr gradients"],
    ["holiday", "Holidays & observances"],
    ["gallery", "theme.park"]
  ]) {
    const section = document.createElement("section");
    const heading = document.createElement("h2");
    heading.textContent = name;
    heading.id = `themes-${id}`;
    section.className = "theme-collection";
    section.setAttribute("aria-labelledby", heading.id);
    const grid = document.createElement("div");
    grid.className = "theme-grid";
    section.append(heading, grid);
    choices.append(section);
    grids[id] = grid;
  }

  for (const theme of catalog.themes) {
    const card = document.createElement("div");
    const label = document.createElement("label");
    const radio = document.createElement("input");
    const swatch = document.createElement("span");
    const title = document.createElement("span");

    card.className = "choice";
    card.dataset.theme = theme.id;
    label.className = "select-theme";
    radio.type = "radio";
    radio.name = "theme";
    radio.value = theme.id;
    swatch.className = "swatch";
    swatch.setAttribute("aria-hidden", "true");
    title.className = "choice-name";
    title.textContent = theme.name;

    for (const color of theme.swatches) {
      const strip = document.createElement("i");
      strip.style.backgroundColor = color;
      swatch.append(strip);
    }

    //
    // Keep screenshot browsing separate from palette selection.
    //
    if (theme.screenshots.length && !theme.collection && theme.id !== "default") {
      const button = document.createElement("button");
      const banner = document.createElement("img");
      button.type = "button";
      button.className = "theme-banner";
      button.setAttribute("aria-label", `View ${theme.name} screenshots`);
      button.setAttribute("aria-haspopup", "dialog");
      banner.loading = "lazy";
      banner.src = previewImage(theme, "banner");
      banner.alt = "";
      button.append(banner);
      button.addEventListener("click", () => openScreenshots(theme));
      card.append(button);
    } else if (theme.collection) {
      const sample = document.createElement(theme.screenshots.length ? "button" : "span");
      sample.className = "palette-banner";
      if (sample instanceof HTMLButtonElement) {
        sample.type = "button";
        sample.setAttribute("aria-label", `View ${theme.name} screenshots`);
        sample.setAttribute("aria-haspopup", "dialog");
        const caption = document.createElement("span");
        caption.textContent = "Screenshots";
        sample.append(caption);
        sample.addEventListener("click", () => openScreenshots(theme));
      } else {
        sample.setAttribute("aria-hidden", "true");
      }
      sample.style.background = `linear-gradient(118deg, ${theme.swatches.join(", ")})`;
      card.append(sample);
    } else {
      const native = document.createElement("button");
      native.type = "button";
      native.className = "native-banner";
      native.textContent = "View screenshot";
      native.setAttribute("aria-label", `View ${theme.name} screenshots`);
      native.setAttribute("aria-haspopup", "dialog");
      native.addEventListener("click", () => openScreenshots(theme));
      card.append(native);
    }

    label.append(radio, swatch, title);
    card.append(label);
    const destination = theme.id === "default" ? nativeTheme : grids[theme.collection ?? "gallery"];
    destination.append(card);
  }

  for (const addon of catalog.addons) {
    const card = document.createElement("article");
    const preview = document.createElement("button");
    const image = new Image();
    const label = document.createElement("label");
    const input = document.createElement("input");
    const details = document.createElement("span");
    const title = document.createElement("strong");
    const info = document.createElement("small");
    const applies = document.createElement("small");

    card.className = "addon-card";
    preview.type = "button";
    preview.className = "addon-preview";
    preview.setAttribute("aria-label", `Enlarge preview for ${addon.name}`);
    preview.setAttribute("aria-haspopup", "dialog");
    preview.addEventListener("click", () => openAddonPreview(addon));
    image.loading = "lazy";
    image.src = addonImage(addon);
    image.alt = addon.preview;
    preview.append(image);
    label.className = "extra";
    input.type = "checkbox";
    input.name = "addon";
    input.value = addon.id;
    title.textContent = addon.name;
    info.textContent = addon.description;
    applies.textContent = `Applies to ${addon.apps.join(", ")}`;
    applies.className = "addon-apps";
    details.append(title, info, applies);
    label.append(input, details);
    card.append(preview, label);
    addons.append(card);
  }

  extras.hidden = catalog.addons.length === 0;
  document.querySelector("#no-addons").hidden = catalog.addons.length > 0;
  document.querySelector("#addon-hint").hidden = catalog.addons.length === 0;
  filterThemes();
}

function filterThemes() {
  const query = themeSearch.value.trim().toLowerCase();
  const appearance = themeAppearance.value;
  let matches = 0;
  for (const card of choices.querySelectorAll(".choice")) {
    const theme = themeById(card.dataset.theme);
    card.hidden =
      !theme.name.toLowerCase().includes(query) ||
      Boolean(appearance && !theme.appearance.includes(appearance));
    if (!card.hidden) {
      matches += 1;
    }
  }
  for (const group of choices.children) {
    group.hidden = !group.querySelector(".choice:not([hidden])");
  }

  const results = document.querySelector("#theme-results");
  results.textContent =
    query || appearance
      ? matches === 0
        ? "No themes match. Try another name or appearance."
        : `${matches} ${matches === 1 ? "theme" : "themes"} found.`
      : "";
  results.hidden = !results.textContent;
}

function renderDiagnostics() {
  const setups = {
    homepage: ["Custom CSS", "Check the Swatcharr import in custom.css, then reload Homepage."],
    jellyfin: [
      "Manual setup",
      "Check Branding → Custom CSS in Jellyfin Web, then reload the page."
    ],
    qbittorrent: [
      "Alternate Web UI",
      "Check Use alternative Web UI and the version-matched Swatcharr folder in qBittorrent."
    ],
    stash: [
      "Plugin setup",
      "Look for Swatcharr in Settings → Plugins and reload plugins if needed."
    ],
    whisparr: ["Startup hook", "Check the Whisparr startup log and the mounted Swatcharr hook."]
  };
  const appList = document.querySelector("#apps");
  for (const id of catalog.app_ids.filter((app) => app !== "swatcharr")) {
    const [method, instructions] = setups[id === "whisparr-alt" ? "whisparr" : id] ?? [
      "Startup hook",
      "Check the Swatcharr mounts and startup log, then reload the app."
    ];
    const item = document.createElement("li");
    const name = document.createElement("strong");
    const badge = document.createElement("span");
    const detail = document.createElement("small");
    name.textContent = bundled.apps[id];
    badge.className = "integration-method";
    badge.textContent = method;
    detail.textContent = instructions;
    item.append(name, badge, detail);
    appList.append(item);
  }
  if (offline) {
    document.querySelector("#apps-heading").textContent = "Supported apps";
    document.querySelector("#apps-intro").textContent =
      "Setup methods for apps Swatcharr supports.";
    diagnosticsStatus.textContent =
      "Run Swatcharr to check the saved palette and integration files.";
  } else {
    document.querySelector("#diagnostics-actions").hidden = false;
    if (!appList.children.length) {
      document.querySelector("#apps-intro").textContent = "No client apps are configured.";
    }
  }
}

async function refreshDiagnostics() {
  if (offline || diagnosticsPage.hidden) {
    return;
  }
  const currentRequest = ++diagnosticRequest;
  diagnosticReport = undefined;
  downloadDiagnostics.disabled = true;
  diagnosticsChecks.hidden = true;
  diagnosticsStatus.textContent = "Checking local files…";
  try {
    const [response, currentPreference] = await Promise.all([
      fetch("/api/diagnostics", { cache: "no-store" }),
      fetch("/api/theme", { cache: "no-store" })
        .then((result) => readPreference(result, true))
        .catch(() => null)
    ]);
    if (!response.ok) {
      throw new Error("Diagnostics unavailable.");
    }
    const report = await response.json();
    if (currentRequest !== diagnosticRequest) {
      return;
    }
    diagnosticReport = report;
    const paletteName = currentPreference && themeById(currentPreference.theme)?.name;
    const selection = {
      ready: paletteName ? `${paletteName} · Readable and writable` : "Readable and writable",
      missing: "The saved palette file is missing.",
      unrecognized: "The saved palette format is unrecognized.",
      unreadable: "The saved palette could not be read.",
      "read-only": paletteName
        ? `${paletteName} · Read-only directory`
        : "The saved palette directory is read-only."
    };
    const version = report.version === "local" ? "Local build" : report.version;
    document.querySelector("#saved-palette").textContent = selection[report.selection];
    document.querySelector("#bundle-status").textContent = report.bundle_present
      ? `Expected files found · ${version}`
      : `Expected files missing · ${version}`;
    diagnosticsChecks.hidden = false;
    diagnosticsStatus.textContent = "Local checks complete.";
    downloadDiagnostics.disabled = false;
  } catch {
    if (currentRequest === diagnosticRequest) {
      diagnosticsStatus.textContent = "Diagnostics couldn’t load. Use Refresh checks to retry.";
    }
  }
}

function showStack(preset) {
  const name = preset?.trim();
  if (!name) {
    return;
  }

  const initial = Array.from(name)[0].toUpperCase();
  const ribbons = {
    P: ["M3 23V5l5-4h10l4 4v7l-5 4H9v4z M9 6v5h6l2-2V6z", "M17 6l5-1v7l-5 4H9v-5h6l2-2z"],
    C: ["M22 1H8L2 7v11l5 5h15v-5H9l-2-2V9l2-3h13z", "M2 7l5 2v7l2 2H2z"],
    D: ["M3 23V5l5-4h9l5 5v12l-5 5z M9 6v12h6l2-2V8l-2-2z", "m17 8 5-2v12l-5 5H9v-5h6l2-2z"],
    J: ["M21 1h-7v16l-2 1H8l-1-2v-3H2v6l4 4h10l5-5z", "M2 13h5v3l1 2h4l-6 5-4-4z"],
    W: ["M0 1h6l2 15 3-9h3l3 9 2-15h5l-4 22h-5l-3-8-3 8H4z", "M11 7h3l3 9-2 7-3-8-3 8-1-7z"],
    B: [
      "M3 23V5l5-4h9l4 4v5l-3 3 4 3v4l-4 3z M9 6v4h6l1-1V6z M9 15v4h7v-3l-2-1z",
      "m18 13 4 3v4l-4 3H9v-4h7v-3l-2-1z"
    ]
  };
  const ribbon = Object.hasOwn(ribbons, initial) ? ribbons[initial] : null;
  if (ribbon) {
    const [letter, fold] = ribbon;
    document.querySelector("#stack-letter-path").setAttribute("d", letter);
    document.querySelector("#stack-fold-path").setAttribute("d", fold);
    document.querySelector("#stack-ribbon").removeAttribute("hidden");
  } else {
    document.querySelector("#stack-initial").textContent = initial;
  }
  document.querySelector("#stack").hidden = false;
  document.querySelector("#preset-name").textContent = name;
  document.title = `Swatcharr · ${name}`;
}

function refreshControls() {
  const theme = themeById(draft.theme);
  previewTheme(theme);

  for (const input of choices.querySelectorAll("input")) {
    input.checked = input.value === draft.theme;
  }

  for (const input of addons.querySelectorAll("input")) {
    input.checked = draft.addons.includes(input.value);
    input.disabled = busy || theme.id === "default";
  }

  themes.disabled = busy;
  document.querySelector("#choose-theme").hidden =
    theme.id !== "default" || catalog.addons.length === 0;
  document.querySelector("#addon-hint").textContent =
    theme.id === "default"
      ? "Add-ons need an active palette."
      : "Optional changes for individual apps.";
  showActiveTheme();
  form.dataset.dirty = String(difference());
  document.querySelector("#preview-label").textContent = difference()
    ? "Previewing"
    : "Active theme";
  apply.disabled = busy || !difference();
  revert.hidden = !saved || !difference();
  revert.disabled = busy;
}

async function readPreference(response, allowUnknown = false) {
  if (response.status === 409 && allowUnknown) {
    return null;
  }

  if (!response.ok) {
    const details = await response.json().catch(() => null);

    if (typeof details?.error === "string") {
      throw new PreferenceError(details.error);
    }

    throw new Error("Could not read or save this stack's theme.");
  }

  const result = await response.json();
  const selectedAddons = result.addons ?? [];

  if (!themeById(result.theme) || !Array.isArray(selectedAddons)) {
    throw new Error("The saved preference is unrecognized.");
  }

  //
  // Ignore saved add-ons for apps removed during regeneration.
  //
  const available = new Set(catalog.addons.map((addon) => addon.id));
  const enabled = [...new Set(selectedAddons.filter((id) => available.has(id)))].sort();
  return { theme: result.theme, addons: enabled };
}

async function initialize() {
  try {
    if (offline) {
      catalog = { ...bundled, app_ids: Object.keys(bundled.apps) };
      document.querySelector("#local-tag").hidden = false;
      document.querySelector("#intro").textContent =
        "Try a palette on this page. Your stacks stay unchanged.";
      saved = copyPreference(draft);
    } else {
      const [response, preference] = await Promise.all([
        fetch("/api/catalog", { cache: "no-store" }),
        fetch("/api/theme", { cache: "no-store" })
      ]);

      if (!response.ok) {
        throw new Error("The Swatcharr catalog could not load.");
      }

      catalog = await response.json();

      const version = document.querySelector("#build-version");
      if (catalog.release_tag) {
        const release = document.createElement("a");
        const tag = catalog.release_tag;
        release.className = version.className;
        release.append(...version.childNodes);
        release.querySelector(".footer-version-label").textContent = tag;
        release.setAttribute("aria-label", `Swatcharr ${tag} release notes`);
        release.href = `https://github.com/scottgigawatt/swatcharr/releases/tag/${encodeURIComponent(tag)}`;
        version.replaceWith(release);
      } else if (catalog.version && catalog.version !== "local") {
        version.querySelector(".footer-version-label").textContent = catalog.version;
      }

      showStack(catalog.preset);
      renderDiagnostics();
      try {
        saved = await readPreference(preference, true);
      } finally {
        refreshDiagnostics();
      }
    }

    if (offline) {
      renderDiagnostics();
    }
    renderCatalog();

    if (saved) {
      draft = copyPreference(saved);
    } else {
      message("Choose a theme and apply it to replace the unrecognized saved preference.", true);
    }

    busy = false;
    refreshControls();
  } catch (error) {
    if (!catalog) {
      diagnosticsStatus.textContent = "The app setup information could not load. Reload to retry.";
    }
    document.querySelector("#current").textContent = "Unavailable";
    document.querySelector("#mobile-current").textContent = "Unavailable";
    document.querySelector("#selected-name").textContent = "Unavailable";
    message(
      error instanceof PreferenceError
        ? error.message
        : "Couldn’t load Swatcharr. Check the app files and reload this page.",
      true
    );
  }
}

form.addEventListener("change", (event) => {
  const input = event.target;
  if (input.name !== "theme" && input.name !== "addon") {
    return;
  }

  if (input.name === "theme") {
    draft.theme = input.value;

    //
    // Clear add-ons when restoring native app styling.
    //
    if (input.value === "default") {
      draft.addons = [];
    }
  } else if (input.name === "addon") {
    draft.addons = [...addons.querySelectorAll("input:checked")].map((addon) => addon.value).sort();
  }

  message(difference() ? "Previewing changes." : "");
  refreshControls();
});

revert.addEventListener("click", () => {
  draft = copyPreference(saved);
  message("Saved theme restored.");
  refreshControls();
  if (location.hash === "#addons") {
    navLinks[1].focus();
  } else {
    const visibleSelection = choices.querySelector(".choice:not([hidden]) input:checked");
    (visibleSelection ?? themeSearch).focus();
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (apply.disabled) {
    return;
  }

  busy = true;
  refreshControls();
  message("Saving…");

  try {
    saved = offline
      ? copyPreference(draft)
      : await readPreference(
          await fetch("/api/theme", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(draft)
          })
        );
    draft = copyPreference(saved);
    message(offline ? "Applied to this preview." : "Saved. Reload your apps to see the change.");
    refreshDiagnostics();
  } catch (error) {
    message(
      error instanceof PreferenceError
        ? error.message
        : "Couldn’t confirm the change. Reload this page to check the saved preference.",
      true
    );
  } finally {
    busy = false;
    refreshControls();
  }
});

themeSearch.addEventListener("input", filterThemes);
themeSearch.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
  }
});
themeAppearance.addEventListener("change", filterThemes);
refreshChecks.addEventListener("click", refreshDiagnostics);
downloadDiagnostics.addEventListener("click", () => {
  const report = new Blob([JSON.stringify(diagnosticReport, null, 2) + "\n"], {
    type: "application/json"
  });
  const href = URL.createObjectURL(report);
  const link = document.createElement("a");
  link.href = href;
  link.download = "swatcharr-diagnostics.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 1_000);
});
viewerApp.addEventListener("change", () => {
  screenshotIndex = viewerApp.selectedIndex;
  showScreenshot();
});
viewerCompare.addEventListener("click", () => {
  const pressed = viewerCompare.getAttribute("aria-pressed") === "true";
  viewerCompare.setAttribute("aria-pressed", String(!pressed));
  showScreenshot();
});

selectedPreview.addEventListener("click", () => openScreenshots(themeById(visibleTheme)));
document.querySelector("#viewer-close").addEventListener("click", () => viewer.close());
viewer.addEventListener("close", () => {
  if (!viewer.open) {
    screenshotRequest += 1;
    document.querySelector("#viewer-image")?.remove();
  }
});
document.querySelector("#viewer-prev").addEventListener("click", () => moveScreenshot(-1));
document.querySelector("#viewer-next").addEventListener("click", () => moveScreenshot(1));
viewer.addEventListener("keydown", (event) => {
  if (
    viewedTheme &&
    event.target !== viewerApp &&
    (event.key === "ArrowLeft" || event.key === "ArrowRight")
  ) {
    event.preventDefault();
    moveScreenshot(event.key === "ArrowLeft" ? -1 : 1);
  }
});

navToggle.addEventListener("click", () => {
  const expanded = navToggle.getAttribute("aria-expanded") === "true";
  navToggle.setAttribute("aria-expanded", String(!expanded));
});

document.querySelector(".app-nav").addEventListener("keydown", (event) => {
  if (event.key === "Escape" && navToggle.getAttribute("aria-expanded") === "true") {
    navToggle.setAttribute("aria-expanded", "false");
    navToggle.focus();
  }
});

for (const link of navLinks) {
  link.addEventListener("click", (event) => {
    if (event.button === 0 && !event.metaKey && !event.ctrlKey && link.hash === location.hash) {
      navToggle.setAttribute("aria-expanded", "false");
      pageTitle.focus();
    }
  });
}

document.querySelector(".skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  document.querySelector("#main").focus();
});

//
// Reserve space for the actual header and mobile action bar when text wraps or is enlarged.
//
const masthead = document.querySelector(".masthead");
new ResizeObserver(() => {
  const root = document.documentElement;
  root.style.setProperty("--masthead-height", `${masthead.offsetHeight}px`);
}).observe(masthead, { box: "border-box" });
new ResizeObserver(() => {
  document.documentElement.style.setProperty("--action-bar-height", `${actionBar.offsetHeight}px`);
}).observe(actionBar, { box: "border-box" });
window.addEventListener("hashchange", () => {
  showPage();
  window.scrollTo(0, 0);
  pageTitle.focus({ preventScroll: true });
});
settingsTrigger.addEventListener("click", () => settings.showModal());
settings.addEventListener("close", () => settingsTrigger.focus());
transitionEffect.addEventListener("change", () => {
  changeTransitionSettings({
    effect: transitionEffect.value,
    duration: Number(transitionDuration.value)
  });
});
transitionDuration.addEventListener("input", () => {
  changeTransitionSettings({
    effect: transitionEffect.value,
    duration: Number(transitionDuration.value)
  });
});
document.querySelector("#reset-transition").addEventListener("click", () => {
  changeTransitionSettings(defaultTransition);
});
reducedMotion.addEventListener("change", () => {
  if (reducedMotion.matches) {
    runningTransition?.skipTransition();
    backgroundFade?.cancel();
    thumbnailFade?.cancel();
  }
  updateTransitionSettings({
    effect: transitionEffect.value,
    duration: Number(transitionDuration.value)
  });
});
updateTransitionSettings(restoreTransitionSettings());
showPage();
initialize();
