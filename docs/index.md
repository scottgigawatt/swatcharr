---
icon: material/palette
landing: true
hide:
  - navigation
  - toc
  - path
---

<div class="landing-copy" markdown="1">

Swatcharr
{ .landing-name }

# Give your apps *some color.* { #choose-a-palette-for-your-media-apps }

Preview palettes, pick a favorite, and apply it across your media apps. Each connected app serves its styles locally.

[Get started](quickstart.md){ .landing-primary }
[Browse palettes](palette-gallery.md){ .landing-secondary }

</div>

<div class="landing-guides" markdown="1">

## Start Swatcharr

[Run Swatcharr with Docker Compose](quickstart.md) to open the gallery and save your first palette. If you use Plundarr, [enable Swatcharr in your generated stack](https://github.com/scottgigawatt/plundarr/tree/main/docker/services/swatcharr#enable-the-picker). Each stack keeps its own selection. Choose **App default** to restore the original colors.

![Swatcharr palette picker](assets/images/picker.webp){ loading=lazy }

[Watch the picker switch between four palettes](assets/images/picker.gif) · [Compare all 54 palette choices](palette-gallery.md)

## Connect and manage your apps

| Task | Guide |
| --- | --- |
| Apply the saved palette to an app | [Choose the client integration](integrations.md#choose-the-client-integration) |
| Package the styles and hooks in another image | [Extract the integration files](integrations.md#extract-the-integration-files) |
| Fix a selection that fails to save or appear | [Troubleshoot Swatcharr](SUPPORT.md) |
| Change Swatcharr or test a build | [Contribute to Swatcharr](CONTRIBUTING.md) |

</div>
