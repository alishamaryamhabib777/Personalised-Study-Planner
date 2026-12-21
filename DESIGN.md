---
name: Fenzo IELTS
description: IELTS practice and an adaptive study plan; calm panels, one small colour mark per skill.
colors:
  ink: "#0f2140"
  sky-ground: "#eef4fa"
  surface: "#ffffff"
  sunken: "#e3ebf4"
  muted: "#46597a"
  border: "#cfdbe9"
  link: "#1a58c7"
  reading: "#1fa36b"
  listening: "#2aa7e0"
  writing: "#f28c28"
  speaking: "#7b61d1"
  good: "#13804c"
  warn: "#a65f00"
  danger: "#b93226"
  night-ground: "#0b1628"
  night-surface: "#13233d"
  night-text: "#e8eef7"
  night-muted: "#a3b3ca"
  night-border: "#263b5e"
  night-shell: "#071022"
  night-link: "#8cb6ff"
  night-reading: "#34c486"
  night-listening: "#45b9ee"
  night-writing: "#f59a3d"
  night-speaking: "#9a85e6"
typography:
  display-number:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "0em"
  headline:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1.1rem"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "0em"
  body:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "0em"
  label:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "0em"
rounded:
  field: "10px"
  panel: "16px"
  mark: "8px"
  track: "999px"
spacing:
  xs: "0.5rem"
  sm: "1rem"
  md: "1.5rem"
  lg: "2rem"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    rounded: "{rounded.field}"
    padding: "0.6rem 1.1rem"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "0.6rem 1.1rem"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    padding: "1.25rem 1.5rem"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "0.6rem 0.8rem"
  shell-bar:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    height: "4rem"
  skill-mark-reading:
    backgroundColor: "{colors.reading}"
    textColor: "{colors.ink}"
  skill-mark-speaking:
    backgroundColor: "{colors.speaking}"
    textColor: "{colors.surface}"
---

# Design System: Fenzo IELTS

## Overview

**Creative North Star: "The Quiet Desk"**

A calm study tool. A deep ink top bar, a pale sky ground (deep navy at night), and white rounded panels. Each of the four skills has one colour, but it appears only as a small mark: the icon tile, a task ring, a chart line, a lane fill. Pages share one rhythm: the same bar, the same heading position, the same panels; nothing under the bar changes colour from page to page.

Navigation, buttons, selects and tables are the standard web ones. Light and dark follow the device.

**Key Characteristics:**
- One colour per skill, used only as a small mark, never as a page band or as text.
- Plain, medium-weight type; numbers that matter are bold and tabular, not oversized.
- Actions are buttons, not loose text links.
- The results board: each skill's lane runs to its target line.

## Colors

### Primary
- **Ink** (`ink`): the top bar, primary buttons, text and the target line. In dark mode text and primary buttons flip to `night-text`, the bar to `night-shell`.

### Secondary
- **The four skill colours** (`reading`, `listening`, `writing`, `speaking`, brighter `night-*` versions after dark), each with an "on" colour for icons drawn on it (ink, or white on violet in light mode). Every pair passes 4.5:1.

### Tertiary
- **Link blue** (`link`, `night-link`): links, focus rings, the caret and native control accents.
- **Status** (`good`, `warn`, `danger`): band tiers, right and wrong answers, usage meters. Always with words or an icon.

### Neutral
- **Sky ground**, **surface** white for panels, **sunken** for tracks, tags and instruction boxes, **muted** for secondary text, **border** for rules and inputs.

### Named Rules
**The Small Mark Rule.** A skill colour appears only as a small mark (icon tile, ring, dot, line, lane fill). It never fills a page band or a whole card, and never colours text.

**The Same Frame Rule.** Every page has the same bar and the same heading position; the current page is shown by a white underline only.

## Typography

**Font:** Archivo at normal width, with the system sans as fallback.

### Hierarchy
- **Headline** (700, 1.6–2rem): page titles.
- **Title** (700, 1.1rem): panel titles.
- **Number** (700, 2rem, tabular): summary stats and result bands; lane results at 1.35rem.
- **Body** (400, 1rem, 1.55, 72ch max); Reading passages 1.05rem with 1.75 line height.
- **Label** (600–700, 0.85–0.9rem): field labels, tags, stat labels in muted.

## Layout

A 1100px column with 1.5rem side padding (1rem on phones). Panels stack with 1.25–1.5rem gaps. The study plan has a header row (title, "Change my goal" button), then two columns: summary and results board left, Today right; on narrow screens Today comes right after the summary. Reading and Listening show passage and questions side by side from 900px. Forms cap at 44rem.

## Elevation & Depth

Light mode panels carry one soft shadow; dark mode uses a 1px border instead. Never both.

## Shapes

10px for buttons, fields, options and answer boxes; 16px for panels; 8–10px for skill icon tiles; full rounding only for tags, chips and progress tracks.

## Components

### Buttons
Primary is ink with white text (inverted in dark mode); secondary is white with a 1px border that darkens on hover; ghost is link-blue text. All 10px radius, weight 600.

### Chips (if used)
Plan chips are sunken pills with a dot in the skill colour. Done chips strike through; missed chips are dashed.

### Cards / Containers
White panels with the soft shadow; never nested.

### Inputs / Fields
1px border fields that turn link blue on focus with a soft ring, red when invalid. Selects use a drawn chevron. Answer choices are bordered rows that take an ink border when chosen. Expandable sections ("Show as a table") use a small bordered toggle, not a text link.

### Navigation
The ink bar: brand, then muted white links; the current page is white with a 2px white underline. Under 720px it scrolls sideways.

### Results Board
One row per skill: icon tile, name and evidence line ("1 attempt, last on Tue 22 Dec"), a track from band 3 to 9 filled in the skill colour, an ink target line, and the estimate with "target 7.0" under it. Lanes run in once on load; reduced motion turns this off.

## Do's and Don'ts

### Do:
- Do keep every page on the same frame: bar, heading, panels.
- Do make every action a button.
- Do pair every status colour with words or a drawn icon.
- Do draw icons as SVG on a 24-unit grid with a 2-unit round stroke.

### Don't:
- Don't put coloured bands under the bar or fill cards with skill colours.
- Don't use oversized or condensed display numbers.
- Don't use a skill colour for text or links.
- Don't put a coloured stripe down one side of a box.
- Don't use emoji or text symbols as icons.
- Don't add streaks, points or mascots.
