---
name: Fenzo IELTS
description: IELTS practice and an adaptive study plan, set like a games programme with one colour per skill.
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
    fontSize: "8.5rem"
    fontWeight: 800
    lineHeight: 0.82
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "2.4rem"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1.2rem"
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "-0.01em"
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
  pill: "999px"
spacing:
  xs: "0.5rem"
  sm: "1rem"
  md: "1.5rem"
  lg: "2rem"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    rounded: "{rounded.pill}"
    padding: "0.6rem 1.15rem"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "0.6rem 1.15rem"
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
  skill-band-reading:
    backgroundColor: "{colors.reading}"
    textColor: "{colors.ink}"
  skill-band-speaking:
    backgroundColor: "{colors.speaking}"
    textColor: "{colors.surface}"
---

# Design System: Fenzo IELTS

## Overview

**Creative North Star: "The Games Programme"**

Fenzo treats the four IELTS skills like the disciplines of an athletics games: each owns one bright, flat colour, a pictogram and a name plate, and the student's bands read like results against a finish line. The shell is a deep ink bar with a four-colour strip under it; everything else sits on a pale sky ground (or deep navy at night) in rounded white panels.

The world lends type, palette, density and one signature move. It never supplies the layout or the controls: navigation, buttons, selects and tables stay the standard web ones. Light and dark follow the device.

**Key Characteristics:**
- One flat colour per skill, used as a field or a mark, never as text.
- Bands set huge in condensed, heavy numerals; hierarchy comes from size, not boxes.
- The results board: each skill's lane runs to its target line.
- Task state as a mark: hollow ring to do, filled ring with a tick done, in the skill's colour.

## Colors

### Primary
- **Ink** (`ink`): the shell bar, primary buttons, text and the target line on the results board. In dark mode text and primary buttons flip to `night-text` while the shell goes to `night-shell`.

### Secondary
- **The four skill colours** (`reading` green, `listening` sky, `writing` orange, `speaking` violet; brighter `night-*` versions after dark). Each carries its own "on" colour: ink on green, sky and orange; white on violet in light mode; deep navy on all four in dark mode. Every pair passes 4.5:1.

### Tertiary
- **Link blue** (`link`, `night-link`): links, focus rings, the caret and native control accents. It is the only colour besides ink that marks interaction.
- **Status** (`good`, `warn`, `danger`): band tiers, correct and wrong answers, usage meters. Always paired with words or an icon.

### Neutral
- **Sky ground** (`sky-ground`) under everything; **surface** white for panels; **sunken** for tracks, tags and instruction boxes; **muted** for secondary text (6.4:1 on the ground); **border** for rules and inputs.

### Named Rules
**The Colour Is A Field Rule.** A skill colour fills a whole region (the skill band, a home-page row, a lane, a mark), flat, never as a gradient, never as text colour.

**The Fixed Furniture Rule.** A skill always appears with the same colour, pictogram and name, in the nav, on the plan, in charts and on its own pages.

## Typography

**Font:** Archivo, loaded with its width axis, with the system sans as fallback.

### Hierarchy
- **Display number** (800, 65–68% width, 0.82 line height, up to 8.5rem): overall band on the plan, result bands, timers, lane results. Always tabular figures.
- **Headline** (800, 90% width, fluid 1.75–2.4rem): page titles. The home page pushes it to 4rem.
- **Title** (800, 90% width, 1.2rem): panel titles.
- **Body** (400, 1rem, 1.55 line height, 72ch max): all reading text; Reading passages run at 1.05rem with 1.75 line height and 68ch.
- **Label** (700, 0.9rem): field labels, tags, lane evidence lines (600, 0.85rem, muted).

### Named Rules
**The Scale Contrast Rule.** Numbers that matter (bands, time left) are set at display scale in the condensed width; the label beside them stays small and muted. No boxes around scores.

## Layout

Content sits in a 1160px column with 1.5rem side padding (1rem under 720px). Panels stack with 1.25–1.5rem gaps. The study plan opens in two columns, the band and results board left and Today right; under 900px it becomes one column with Today straight after the band. Reading and Listening use a two-column passage-and-questions view from 900px, with the passage sticky. Start forms and the goal form cap at 44rem.

## Elevation & Depth

Light mode panels carry one soft shadow (a 1px contact shadow plus a 28px blur offset down); dark mode drops the shadow and uses a 1px border instead. Elevation is declared once per mode, never both. Tooltips carry a slightly stronger shadow.

## Shapes

Pills (999px) for buttons, tags and chips; 16px panels and home-page rows; 10px fields, answer boxes and instruction boxes; 8px skill marks; full circles for task marks and question numbers.

## Components

### Buttons
Pill-shaped, bold. Primary is ink (white text), and inverts in dark mode; secondary is a white pill with a 2px border that darkens on hover; ghost is link-blue text. Pressed buttons move down 1px. Disabled buttons drop to half opacity.

### Chips (if used)
Plan chips are sunken pills with a dot in the skill's colour. Done chips strike through; missed chips go dashed with a hollow dot.

### Cards / Containers
Rounded white panels with the soft shadow; titles in the Title style. Never nested.

### Inputs / Fields
2px border fields on the surface colour; the border turns link blue on focus with a soft ring; red when invalid. Selects use a drawn chevron. Choice answers in Reading and Listening are bordered rows that take an ink border and sunken fill when chosen.

### Navigation
The ink shell bar: the brand in wide heavy Archivo, then links in muted white. Skill links carry a dot in their colour; the current page takes a 3px underline in its skill colour (white for other pages). A four-colour strip runs under the bar on every page. Under 720px the nav scrolls sideways.

### Results Board
The signature component. One row per skill: mark, name and evidence line ("3 attempts, last on Tue 22 Dec"), a rounded track from band 3 to 9 filled in the skill colour, an ink target line, and the estimate in display numerals with "target 7.0" under it. Lanes run in from the left once on load (1.1s, exponential ease-out, staggered); reduced motion turns this off.

### Skill Band
On each skill page a full-width field in the skill colour sits under the shell, holding the inverted mark, the skill name and one line on what the page does.

## Do's and Don'ts

### Do:
- Do give every new skill-related element the skill's colour, pictogram and name together.
- Do set band scores as display numerals with a small muted label.
- Do pair every status colour with words or a drawn icon.
- Do draw icons as SVG on a 24-unit grid with a 2-unit round stroke.

### Don't:
- Don't use a skill colour for text or links.
- Don't put a coloured stripe down one side of a box; use a tint and a full border.
- Don't use gradients on the skill colours.
- Don't use emoji or text symbols as icons.
- Don't add streaks, points or mascots; motivation comes from the bands and the plan.
