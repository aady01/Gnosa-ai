# Design

<!-- impeccable:design-schema 1 -->

## World

Signal-brutalist study console. Electric cyan is the ground, signal orange is the
scarred slab that carries the big claim, and ink black supplies every border,
shadow, label, and display line. Screens use flat ink, hard offset shadows, sharp
corners, halftone strips, and oversized condensed italic display type. The
reference is a technical operations poster, not a generic SaaS dashboard.

## Palette

| Role      | Value     | Use                                                            |
| --------- | --------- | -------------------------------------------------------------- |
| Ground    | `#22d3e6` | Page background, card fill, dark text inverse                  |
| Signal    | `#ff5a1f` | Slabs, active step, highlights, error chips, suggested bullets |
| Ink       | `#111111` | Text, borders, shadows, table headers, footer                  |
| Paper     | `#f4fdff` | Expanded node detail panel                                     |
| Field     | `#eafcff` | Inputs, selects, checkbox and progress tracks                  |
| Soft cyan | `#a9eef8` | Completed node card and quiet fills                            |
| Muted ink | `#0b4f59` | Helper text and metadata on cyan                               |
| Alert ink | `#9f0d22` | Missing/destructive status                                     |

## Typography

- Display: Archivo 900 italic, uppercase, line-height 0.84, `letter-spacing -0.02em`.
- Body: Barlow 400-700 for prose and node titles (body measure ~65-75ch).
- Mono: DM Mono 400-500 for labels, metadata, controls, tables, and terminal panels.
- Labels are uppercase with wide tracking; helper text stays teal-tinted, never gray.

## Components

- Buttons: square, 2px ink border, mono uppercase, hard offset shadow; black fill with
  cyan text by default, orange on hover/active translation.
- Panels: 2px ink border, square corners, `7px 7px 0 #111` offset shadow; cards never
  nest inside cards.
- Inputs and selects: `#eafcff` fill, 2px ink border, square, shadow on focus.
- Badges: square, bordered, mono uppercase; black (default), orange (secondary),
  dark red (destructive), transparent (outline).
- Tabs: bordered block tabs with black active fill and cyan label.
- Progress: 2px ink track with orange fill; striped pattern used only for loading.
- Glossary: bordered square entries in a sticky desktop sidebar.
- Motion: one rise-in on the hero slab, blinking live square, moving stripe bar;
  all suppressed under `prefers-reduced-motion`.

## Layout

- Max width 1440px with 16px/24px gutters; sticky 2px-bordered header and black footer.
- Home: tilted orange hero slab, editorial three-column intro, black pipeline
  terminal panel, two-column form panel, editorial deliverables list, glossary aside.
- Analysis: progress page splits percentage/stage from the six-step pipeline list;
  results use block tabs, filter panel, progress summary strip, and expandable
  bordered node cards with nested children indented rather than side-barred.
