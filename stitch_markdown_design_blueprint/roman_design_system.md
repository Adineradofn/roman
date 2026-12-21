---
name: "Roman — Minimalist Cyber-Utility"
description: "A minimalist, Cyberpunk 2077-inspired dual-theme desktop design system built for Python/Tkinter compatibility and high-clarity video pipeline operations."
---

## Overview

Roman is a desktop video-pipeline utility (`fetch → process → hook → upload`) designed for focused, repeatable operation. Its visual identity draws from Cyberpunk 2077's high-contrast utilitarian HUD—precision dark slate, electric yellow (`#FCEE0A`), and muted cyan (`#00D9E8`)—stripped of decorative sci-fi clutter, neon glow, gradients, and translucency.

Every surface, border, and state token uses flat hex colors and crisp 1px borders so the interface translates 1:1 into Python/Tkinter without blur, alpha compositing, or complex shaders.

## Colors

Both Dark Mode (default) and Light Mode use flat, high-contrast surfaces with a disciplined accent hierarchy: yellow (`primary`) is reserved for primary pipeline actions and active focus; muted cyan (`secondary`) marks secondary technical indicators and active navigation states. Semantic status colors (`success`, `warning`, `error`) are used strictly for clip and pipeline states and are always paired with a text label and icon.

```yaml
colors:
  dark:
    background: "#101114"
    on-background: "#F2F2F2"
    surface: "#191B20"
    on-surface: "#F2F2F2"
    surface-elevated: "#22252B"
    on-surface-elevated: "#F2F2F2"
    on-surface-muted: "#A0A4AB"
    primary: "#FCEE0A"
    on-primary: "#101114"
    secondary: "#00D9E8"
    on-secondary: "#101114"
    outline: "#2C3038"
    outline-strong: "#3F4550"
    success: "#22C55E"
    on-success: "#101114"
    warning: "#F59E0B"
    on-warning: "#101114"
    error: "#FF5449"
    on-error: "#101114"
  light:
    background: "#F5F5F2"
    on-background: "#17181A"
    surface: "#FFFFFF"
    on-surface: "#17181A"
    surface-elevated: "#ECEDE9"
    on-surface-elevated: "#17181A"
    on-surface-muted: "#5E6268"
    primary: "#D9C900"
    on-primary: "#17181A"
    secondary: "#008F9A"
    on-secondary: "#191919"
    outline: "#DCDCD6"
    outline-strong: "#BFBFB7"
    success: "#15803D"
    on-success: "#FFFFFF"
    warning: "#B45309"
    on-warning: "#FFFFFF"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
```

## Typography

**Space Grotesk** provides geometric, technical authority for screen titles and metric figures. **Inter** handles all UI labels, table rows, and controls for clean legibility at compact desktop densities. **Space Mono** is used for clip IDs, file paths, timestamps, and `logs/pipeline.log` output.

```yaml
typography:
  display-md:
    fontFamily: "Space Grotesk"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Space Grotesk"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.25px
  headline-sm:
    fontFamily: "Space Grotesk"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  title-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.4px
  mono-md:
    fontFamily: "Space Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Space Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Roman uses a fixed desktop shell: a **224px left navigation sidebar**, a **52px compact top bar** with theme switching and workspace status, and a fluid main content area built on a **12-column CSS Grid** with a strict **4px/8px** spacing scale.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy is expressed exclusively through **flat tonal layering** (`background` → `surface` → `surface-elevated`) and **1px crisp borders** (`outline`). Drop shadows, backdrop blurs, semi-transparent overlays, and gradients are prohibited to guarantee 1:1 parity with Python/Tkinter rendering.

## Shapes

Corner rounding is restrained and mechanical: sharp enough to feel technical, softened slightly for comfortable scanning.

```yaml
rounded:
  none: 0px
  sm: 2px
  DEFAULT: 4px
  md: 6px
  lg: 8px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are immediate and mechanical. Button hover/focus transitions complete in `100ms` with no layout shifts, no looping animations, and no animated backgrounds.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 160ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Direct, technical, and operational. No marketing copy or filler.
- **Capitalisation:** Sentence case for headings, descriptions, and table cells; concise Title Case for primary navigation items and action buttons (`Run Full Pipeline`, `Fetch`, `Process`, `Add Hook`, `Upload`).
- **Terminology:** Use exact pipeline terms from the codebase: `Raw`, `Ready`, `Final`, `Pending`, `Failed`, `Cooldown (3h)`.
- **Accessibility:** Never communicate status by color alone—every badge and stepper node pairs color with a clear icon and text label.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
