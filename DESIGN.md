---
name: Fenzo IELTS
description: IELTS practice and an adaptive study plan in a playful, chunky style.
colors:
  primary: "#268510"
  primary-edge: "#1a5f0a"
  link: "#0f76c0"
  link-soft: "#e4f3fd"
  link-edge: "#8ccbf3"
  ground: "#ffffff"
  sunken: "#f1f4f5"
  text: "#2b3035"
  muted: "#687278"
  border: "#e2e6e8"
  reading: "#3fa51b"
  listening: "#1a9ad6"
  writing: "#f39200"
  speaking: "#a35fe6"
  danger: "#c62f2f"
  warn: "#b26a00"
  night-ground: "#111c21"
  night-surface: "#17242a"
  night-text: "#eef2f3"
  night-border: "#2e424a"
  night-primary: "#63c934"
  night-link: "#6cc4ff"
typography:
  headline:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "2.2rem"
    fontWeight: 900
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "1.2rem"
    fontWeight: 800
    lineHeight: 1.3
    letterSpacing: "0em"
  number:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "2.1rem"
    fontWeight: 900
    lineHeight: 1.1
    letterSpacing: "0em"
  body:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "0em"
  button-label:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "0.04em"
rounded:
  control: "12px"
  panel: "16px"
  tile: "14px"
  track: "999px"
spacing:
  xs: "0.5rem"
  sm: "1rem"
  md: "1.5rem"
  lg: "2.25rem"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.ground}"
    rounded: "{rounded.control}"
    padding: "0.7rem 1.25rem"
  button-secondary:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.link}"
    rounded: "{rounded.control}"
    padding: "0.7rem 1.25rem"
  panel:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.text}"
    rounded: "{rounded.panel}"
    padding: "1.25rem 1.5rem"
  input:
    backgroundColor: "{colors.sunken}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: "0.7rem 0.9rem"
  nav-current:
    backgroundColor: "{colors.link-soft}"
    textColor: "{colors.link}"
    rounded: "{rounded.control}"
---

# Design System: Fenzo IELTS

## Overview

**Creative North Star: "The Friendly Coach"**

A playful, chunky learning app: a rounded typeface, bright buttons with a thick darker bottom edge that press down when clicked, white tiles outlined in 2px grey with the same bottom edge, and fat rounded progress bars. The style is in the spirit of popular language-learning apps, built in Fenzo's own colours; it borrows no logo, mascot or font from any of them, and adds no streaks or points.

Light and dark follow the device. Every page shares the same white top bar.

**Key Characteristics:**
- Things you can press look pressable: a 4px darker bottom edge that disappears on click.
- Uppercase, extra-bold labels on buttons, tags and the nav.
- One bright colour per skill, on its icon tile, task ring, chart line and progress bar.
- Choices and the current page turn soft blue with a blue edge.

## Colors

### Primary
- **Green** (`primary`, edge `primary-edge`; `night-primary` with dark text after dark): the main action on every screen and the brand name.

### Secondary
- **The four skill colours** (`reading`, `listening`, `writing`, `speaking`): icon tiles (white icons, dark on orange), task rings, chart lines and lane fills.

### Tertiary
- **Blue** (`link`, `link-soft`, `link-edge`): links, secondary buttons, the current nav item, chosen answers and focus rings.

### Neutral
- **White ground**, **sunken** grey for inputs, tracks and tags, **border** grey for every outline and bottom edge, **muted** for secondary text.

### Named Rules
**The Press Rule.** Anything pressable carries a 4px bottom edge in a darker shade of its own colour; pressing it moves it down 4px and removes the edge.

**The Blue Means Chosen Rule.** Soft blue fill with a blue edge marks the current or chosen thing: the nav item, a picked answer, a selected option.

## Typography

**Font:** Nunito, with the system sans as fallback.

### Hierarchy
- **Headline** (900, up to 2.2rem): page titles.
- **Title** (800, 1.2rem): panel titles; task and skill names at 800.
- **Number** (900, about 2.1rem, tabular): summary stats and bands.
- **Body** (400, 1rem, 1.55); Reading passages 1.05rem at 1.75.
- **Button label** (800, 0.9rem, uppercase, 0.04em tracking): buttons, tags, nav, table headers and stat labels.

## Layout

A 1100px column with 1.5rem padding (1rem on phones). The study plan: title row with "Change my goal", then summary and results board on the left and Today on the right; on narrow screens Today comes right after the summary. Reading and Listening show passage and questions side by side from 900px. Forms cap at 44rem.

## Elevation & Depth

No soft shadows. Depth comes only from 2px outlines and the solid bottom edge on pressable things.

## Shapes

12px for buttons, inputs, answer tiles and nav items; 16px for panels and home tiles; 10–14px for skill icon tiles; full rounding for tags, chips and progress tracks.

## Components

### Buttons
Primary green with white uppercase label; secondary white with grey outline and blue label; ghost is blue text. All carry the bottom edge except ghost.

### Chips (if used)
Grey pills with a dot in the skill colour on the plan calendar; done chips strike through, missed ones are dashed.

### Cards / Containers
White panels with a 2px grey outline. Home skill tiles add the bottom edge and press down.

### Inputs / Fields
Grey-filled fields with a 2px outline that turn white with a blue outline on focus. Answer choices are outlined tiles with a bottom edge that turn soft blue when chosen.

### Navigation
White bar with a 2px bottom border, the brand in bold green, then uppercase links; the current page is a soft blue tab with a blue outline.

### Results Board
One row per skill: icon tile, name and evidence line, a fat track from band 3 to 9 filled in the skill colour with a light highlight stripe, a dark target line, and the estimate with "target 7.0" under it.

## Do's and Don'ts

### Do:
- Do give every pressable element the bottom edge.
- Do keep labels on buttons and tags uppercase and extra bold.
- Do pair every status colour with words or a drawn icon.
- Do draw icons as SVG on a 24-unit grid with a 2-unit round stroke.

### Don't:
- Don't copy another app's logo, mascot or font.
- Don't add streaks, points, hearts or mascots.
- Don't use soft drop shadows; depth is outlines and bottom edges.
- Don't use a skill colour for text.
- Don't use emoji or text symbols as icons.
