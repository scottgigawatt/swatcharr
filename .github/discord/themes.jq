#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# themes.jq: Store project-specific Discord identities and bounded joke variants.
#
# Usage: Loaded by .github/scripts/discord-notifier.sh with image, profile,
#        notification type, outcome, and deterministic selection inputs.
#

{
  "colors": {
    "start": 0,
    "success": 5763719,
    "failure": 15548997,
    "warning": 16705372,
    "cancelled": 10070709,
    "skipped": 10070709,
    "neutral": 10070709
  },
  "images": {
    "Swatcharr": {
      "color": 9722879,
      "image-primary": {
        "name": "Color Werkroom",
        "jokes": {
          "start": [
            "The paint crew has entered the werkroom.",
            "The paint crew brought tools and entirely too much setting spray."
          ],
          "success": [
            "Palette couture, with receipts.",
            "The paint crew would like a round of applause and better lighting."
          ],
          "failure": [
            "The paint crew needs a wardrobe adjustment.",
            "The paint crew has notes, and none of them say encore."
          ],
          "cancelled": [
            "The paint crew has been called offstage.",
            "The paint crew is taking five, heels included."
          ],
          "skipped": [
            "The paint crew kept the outfit on its hanger.",
            "The paint crew did not make an entrance this time."
          ],
          "neutral": [
            "The paint crew is waiting for a clearer brief.",
            "The paint crew has requested an actual verdict."
          ],
          "warning": [
            "The paint crew needs a closer look at the receipts.",
            "The paint crew is checking the fine print, darling."
          ]
        }
      },
      "image-secondary": {
        "name": "Styx Paint Department",
        "jokes": {
          "start": [
            "The Styx Paint Department has opened the paperwork.",
            "The ferryman would like this request in triplicate."
          ],
          "success": [
            "The ferryman stamped the manifest.",
            "The tunnel permit has survived infernal bureaucracy."
          ],
          "failure": [
            "The tunnel permit has reached infernal review.",
            "The ferryman has requested the incident log and exact change."
          ],
          "cancelled": [
            "The ferryman has returned this crossing to the queue.",
            "The Styx Paint Department has put down its stamp."
          ],
          "skipped": [
            "No crossing was booked with the ferryman.",
            "The tunnel permit stayed in the in-tray."
          ],
          "neutral": [
            "The paint department is awaiting a legible verdict.",
            "The ferryman has requested clarification in writing."
          ],
          "warning": [
            "The paint department needs someone to read the small print.",
            "The ferryman has found an unsigned form."
          ]
        }
      }
    }
  },
  "docs": {
    "subject": "Swatcharr",
    "image": "Swatcharr",
    "name": "Read Me, Daddy",
    "jokes": {
      "start": [
        "The reference queens have opened the book.",
        "The footnotes have been told to make an entrance."
      ],
      "success": [
        "Readable, searchable, and ready for your bookmarks.",
        "The footnotes understood the assignment."
      ],
      "failure": [
        "The reference queens have found a page that needs work.",
        "The footnotes have requested a rewrite."
      ],
      "cancelled": [
        "The reference queens have closed the book for now.",
        "The bookmark is holding our place."
      ],
      "skipped": [
        "This edition stayed on the reading list.",
        "The reference desk has no new edition this time."
      ],
      "neutral": [
        "The reference queens would like a clearer ending.",
        "The reference desk is waiting for a definite answer."
      ],
      "warning": [
        "The reference desk has a question before we celebrate.",
        "The reference queens are checking the small print."
      ]
    }
  }
} as $catalog
| $catalog.images[$image_name] as $image
| (if $notification_type | startswith("docs-") then
    if $profile == "docs" then $catalog.docs else null end
  elif $profile == "image-primary" or $profile == "image-secondary" then
    $image[$profile] + {subject: $image_name}
  else null end) as $identity
| ($notification_type | startswith("docs-")) as $docs
| (if $docs then "documentation update" else "image pipeline" end) as $noun
| {start: "started", success: (if $docs then "published" else "published" end), failure: "failed", cancelled: "cancelled", skipped: "skipped", neutral: "ended with a neutral result", warning: "needs attention"}[$outcome] as $state
| if $identity == null or $identity.jokes[$outcome] == null or $state == null then
    error("unsupported Discord notification definition")
  else
    {
      username: ($identity.subject + (if $docs then " Docs" else " Image Builds" end) + " • " + $identity.name),
      subject: $identity.subject,
      title: (({start: "🔨", success: "✅", failure: "❌", cancelled: "⏹️", skipped: "⏭️", neutral: "ℹ️", warning: "⚠️"}[$outcome]) + " " + $identity.subject + " " + (if $outcome == "success" and ($docs | not) then "image" else $noun end) + " " + $state),
      footer: ($identity.name + (if $docs then " • documentation updates" else " • image builds" end)),
      color: (if $outcome == "start" then (if $docs then $catalog.images[$catalog.docs.image].color else $image.color end) else $catalog.colors[$outcome] end),
      message: $identity.jokes[$outcome][$selection % ($identity.jokes[$outcome] | length)]
    }
  end
