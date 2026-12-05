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
const brands = document.querySelector("#brands");
const brandChoices = document.querySelector("#brand-choices");
const brandAddons = document.querySelector("#brand-addons");
const addons = document.querySelector("#addon-choices");
const apply = document.querySelector("#apply");
const revert = document.querySelector("#revert");
const statusMessage = document.querySelector("#status");
const viewer = document.querySelector("#viewer");
const selectedPreview = document.querySelector("#selected-preview");
const navToggle = document.querySelector("#nav-toggle");
const navLinks = [...document.querySelectorAll("#page-links a")];
const paletteInputs = 'input[name="theme"], input[name="brand-theme"]';
const offline = location.protocol === "file:";

let catalog;
let saved = null;
let draft = { theme: "default", addons: [] };
let busy = true;
let stylesheet = null;
let viewedTheme;
let screenshotIndex = 0;
let screenshotRequest = 0;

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
  const name = document.querySelector("#current");
  const theme = saved && themeById(saved.theme);
  const id = theme?.id || "";

  if (name.dataset.theme === id) {
    return;
  }

  name.dataset.theme = id;
  document.querySelector("#active-banner")?.remove();
  name.hidden = false;
  name.textContent = theme?.name || "Unknown";

  //
  // Keep the text label visible until the saved banner loads.
  //
  if (theme?.screenshots.length) {
    const banner = new Image(144, 32);
    banner.id = "active-banner";
    banner.alt = theme.name;
    banner.onload = () => {
      if (name.dataset.theme === id && !name.hidden) {
        name.after(banner);
        name.hidden = true;
      }
    };
    banner.src = previewImage(theme, "banner");
  }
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
  const name = globalThis.swatcharrCatalog.apps[app] ?? app;
  presentScreenshot(
    previewImage(viewedTheme, app),
    `${name} using the ${viewedTheme.name} theme`,
    `${name} · ${screenshotIndex + 1} of ${apps.length}`
  );
  document.querySelector("#viewer-nav").hidden = apps.length < 2;
}

function openScreenshots(theme) {
  viewedTheme = theme;
  screenshotIndex = 0;
  document.querySelector("#viewer-title").textContent = `${theme.name} screenshots`;
  document.querySelector("#viewer-credit").textContent = "Official theme.park preview";
  viewer.showModal();
  showScreenshot();
}

function addonImage(addon) {
  return `previews/addon-${addon.id}.webp`;
}

function openAddonPreview(addon) {
  viewedTheme = null;
  document.querySelector("#viewer-title").textContent = addon.name;
  document.querySelector("#viewer-credit").textContent =
    addon.id === "darker-panels" ? "Swatcharr comparison" : "theme.park preview";
  document.querySelector("#viewer-nav").hidden = true;
  viewer.showModal();
  presentScreenshot(addonImage(addon), addon.preview, addon.preview);
}

// Keep one draft when switching pages, including in the file-based preview.
function showPage() {
  const currentPage = navLinks.some((link) => link.hash === location.hash)
    ? location.hash
    : "#themes";
  const showingAddons = currentPage === "#addons";
  document.querySelector("#themes-page").hidden = currentPage !== "#themes";
  document.querySelector("#branding").hidden = currentPage !== "#branding";
  document.querySelector("#addons").hidden = !showingAddons;
  apply.textContent = offline
    ? "Apply to preview"
    : showingAddons
      ? "Apply changes"
      : currentPage === "#branding"
        ? "Apply brand"
        : "Apply theme";
  for (const link of navLinks) {
    if (link.hash === currentPage) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  }
}

function moveScreenshot(offset) {
  const count = viewedTheme.screenshots.length;
  screenshotIndex = (screenshotIndex + offset + count) % count;
  showScreenshot();
}

//
// Report stylesheet failures only for the currently selected preview.
//
function previewTheme(theme) {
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

  if (stylesheet?.dataset.theme === theme.id) {
    return;
  }

  stylesheet?.remove();
  stylesheet = null;

  if (theme.id === "default") {
    return;
  }

  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.dataset.theme = theme.id;
  const base = offline ? "../assets/shared/" : "/assets/shared/";
  link.href = base + encodeURIComponent(theme.id) + ".css";

  link.addEventListener("error", () => {
    if (stylesheet === link) {
      message("The palette stylesheet could not load. Check the bundled Swatcharr files.", true);
    }
  });

  stylesheet = link;
  document.head.append(link);
}

//
// Build labeled native controls for keyboard navigation.
//
function renderCatalog() {
  const nativeTheme = document.createElement("div");
  nativeTheme.className = "default-theme";
  choices.append(nativeTheme);

  const grids = { brand: brandChoices };
  for (const [id, name] of [
    ["studio", "Swatcharr Studio"],
    ["original", "Swatcharr originals"],
    ["gradient", "Swatcharr gradients"],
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
    label.className = "select-theme";
    radio.type = "radio";
    radio.name = theme.collection === "brand" ? "brand-theme" : "theme";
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
    if (theme.screenshots.length) {
      const button = document.createElement("button");
      const banner = document.createElement("img");
      button.type = "button";
      button.className = "theme-banner";
      button.setAttribute("aria-label", `View ${theme.name} screenshots`);
      button.setAttribute("aria-haspopup", "dialog");
      banner.src = previewImage(theme, "banner");
      banner.alt = "";
      button.append(banner);
      button.addEventListener("click", () => openScreenshots(theme));
      card.append(button);
    } else if (theme.collection) {
      const sample = document.createElement("span");
      sample.className = "palette-banner";
      sample.setAttribute("aria-hidden", "true");
      sample.style.background = `linear-gradient(118deg, ${theme.swatches.join(", ")})`;
      card.append(sample);
    } else {
      const native = document.createElement("span");
      native.className = "native-banner";
      native.textContent = "Native theme";
      card.append(native);
    }

    label.append(radio, swatch, title);
    if (theme.description) {
      const description = document.createElement("small");
      description.className = "brand-description";
      description.textContent = theme.description;
      label.append(description);
    }
    card.append(label);
    const destination = theme.id === "default" ? nativeTheme : grids[theme.collection ?? "gallery"];
    destination.append(card);
  }

  for (const addon of catalog.addons) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    const details = document.createElement("span");
    const title = document.createElement("strong");
    const info = document.createElement("small");
    const applies = document.createElement("small");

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

    if (addon.brand_only) {
      brandAddons.append(label);
      continue;
    }

    const card = document.createElement("article");
    const preview = document.createElement("button");
    const image = new Image();
    card.className = "addon-card";
    preview.type = "button";
    preview.className = "addon-preview";
    preview.setAttribute("aria-label", `Enlarge preview for ${addon.name}`);
    preview.setAttribute("aria-haspopup", "dialog");
    preview.addEventListener("click", () => openAddonPreview(addon));
    image.src = addonImage(addon);
    image.alt = addon.preview;
    image.loading = "lazy";
    preview.append(image);
    card.append(preview, label);
    addons.append(card);
  }

  extras.hidden = addons.children.length === 0;
  document.querySelector("#no-addons").hidden = !extras.hidden;
  document.querySelector("#addon-hint").hidden = extras.hidden;
  document.querySelector("#brand-options").hidden = brandAddons.children.length === 0;
  const appList = document.querySelector("#apps");

  for (const name of catalog.apps) {
    const item = document.createElement("li");
    item.textContent = name;
    appList.append(item);
  }

  document.querySelector("#coverage").hidden = catalog.apps.length === 0;
}

function refreshControls() {
  const theme = themeById(draft.theme);
  const branded = theme.collection === "brand";
  previewTheme(theme);

  for (const input of form.querySelectorAll(paletteInputs)) {
    input.checked = input.value === draft.theme;
  }

  for (const input of form.querySelectorAll('input[name="addon"]')) {
    input.checked = draft.addons.includes(input.value);
    input.disabled = busy || (brandAddons.contains(input) ? !branded : theme.id === "default");
  }

  document
    .querySelector(".brand-preview")
    .classList.toggle("branding-mark", branded && draft.addons.includes("brand-marks"));
  themes.disabled = busy;
  brands.disabled = busy;
  document.querySelector("#addon-hint").textContent =
    theme.id === "default"
      ? "Choose a theme to enable optional app changes."
      : "Optional changes for individual apps.";
  showActiveTheme();
  form.dataset.dirty = String(difference());
  apply.disabled = busy || !difference();
  revert.hidden = !saved || !difference();
  revert.disabled = busy;
}

async function requestPreference(options = {}) {
  const response = await fetch("/api/theme", { cache: "no-store", ...options });

  if (response.status === 409 && !options.method) {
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
      const bundled = globalThis.swatcharrCatalog;
      catalog = { ...bundled, apps: Object.values(bundled.apps) };
      document.querySelector("#local-tag").hidden = false;
      document.querySelector("#intro").textContent =
        "Try a palette on this page. Your stacks stay unchanged.";
      document.querySelector("#coverage summary").textContent = "Apps supported by Swatcharr";
      saved = copyPreference(draft);
    } else {
      const response = await fetch("/api/catalog", { cache: "no-store" });

      if (!response.ok) {
        throw new Error("The Swatcharr catalog could not load.");
      }

      catalog = await response.json();

      const version = document.querySelector("#build-version");
      if (catalog.release_tag) {
        const release = document.createElement("a");
        const tag = catalog.release_tag;
        release.textContent = tag;
        release.setAttribute("aria-label", `Swatcharr ${tag} release notes`);
        release.href = `https://github.com/scottgigawatt/swatcharr/releases/tag/${encodeURIComponent(tag)}`;
        version.replaceWith(release);
      } else if (catalog.version && catalog.version !== "local") {
        version.textContent = catalog.version;
      }

      //
      // Identify this stack when the picker is opened directly.
      //
      if (catalog.preset) {
        document.querySelector("#preset-name").textContent = catalog.preset;
        document.title = `Swatcharr · ${catalog.preset}`;
      }

      saved = await requestPreference();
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
    document.querySelector("#current").textContent = "Unavailable";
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

  if (input.name === "theme" || input.name === "brand-theme") {
    const wasBranded = themeById(draft.theme).collection === "brand";
    draft.theme = input.value;
    const branded = themeById(draft.theme).collection === "brand";
    const brandIds = catalog.addons.filter((addon) => addon.brand_only).map((addon) => addon.id);

    //
    // Clear add-ons when restoring native app styling.
    //
    if (input.value === "default") {
      draft.addons = [];
    } else if (!branded) {
      draft.addons = draft.addons.filter((id) => !brandIds.includes(id));
    } else if (!wasBranded) {
      draft.addons = [...draft.addons, ...brandIds].sort();
    }
  } else if (input.name === "addon") {
    draft.addons = [...form.querySelectorAll('input[name="addon"]:checked')]
      .map((addon) => addon.value)
      .sort();
  }

  message(difference() ? "Previewing changes." : "");
  refreshControls();
});

revert.addEventListener("click", () => {
  draft = copyPreference(saved);
  message("Saved theme restored.");
  refreshControls();
  const checked = form.querySelector(`:is(${paletteInputs}):checked`);
  const visible = checked && !checked.closest("[hidden]");
  (visible ? checked : document.querySelector('#page-links [aria-current="page"]')).focus();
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
      : await requestPreference({
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(draft)
        });
    draft = copyPreference(saved);
    message(offline ? "Applied to this preview." : "Saved. Reload your apps to see the change.");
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

selectedPreview.addEventListener("click", () => openScreenshots(themeById(draft.theme)));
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
  if (viewedTheme && (event.key === "ArrowLeft" || event.key === "ArrowRight")) {
    event.preventDefault();
    moveScreenshot(event.key === "ArrowLeft" ? -1 : 1);
  }
});

navToggle.addEventListener("click", () => {
  const expanded = navToggle.getAttribute("aria-expanded") === "true";
  navToggle.setAttribute("aria-expanded", String(!expanded));
  navToggle.setAttribute("aria-label", expanded ? "Expand navigation" : "Collapse navigation");
});
window.addEventListener("hashchange", () => {
  showPage();
  window.scrollTo(0, 0);
});
showPage();
initialize();
