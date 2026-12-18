# Shared UI library (owner: Bisma Adil)

Location: `frontend/src/components/ui/` and `frontend/src/components/layout/`.
Import everything from the barrel, and import the stylesheet ONCE in `src/app/layout.tsx`:

    import "@/components/ui/ui.css";
    import { Button, Card, Timer } from "@/components/ui";
    import { AppShell } from "@/components/layout/AppShell";

(Assumes the default Next.js `@/*` -> `src/*` alias. Adjust paths if the skeleton differs.)
Style tokens are CSS variables in `ui.css` (`--ui-primary`, etc.), with automatic dark mode.

| Component | Props | Use |
|---|---|---|
| `Button` | `variant` primary/secondary/ghost/danger, `size` sm/md/lg, `loading`, + normal button props | Any action |
| `Card` | `title?`, `footer?`, `children` | Panels, task items |
| `TextField` / `TextArea` | `label`, `error?`, `hint?`, + input/textarea props | Forms, essay box, Part 2 notes box |
| `Timer` | `seconds`, `label?`, `autoStart?`, `onComplete?` | Countdown display |
| `useCountdown(seconds, onComplete?)` | returns `{remaining, running, start, pause, reset}` | When you need start/pause control |
| `AudioRecorder` | `maxSeconds?` (default 120), `disabled?`, `onRecorded(blob, durationSec)` | Speaking answers. Upload the blob to Cloud Storage, never commit audio |
| `AudioPlayer` | `src`, `playOnce?`, `onEnded?` | `playOnce` = Listening (one play, as in the exam) |
| `BandScore` | `band` (0-9, 0.5 steps), `label?` | Single band badge, colour-coded |
| `CriteriaBreakdown` | `criteria: Record<string, number>` | Speaking (fc, lr, gra, pr) and Writing (tr, cc, lr, gra) criteria |
| `AppShell` | `children`, `nav?`, `currentPath?` | Page layout with header nav |

Example (Speaking Part 2):

    <Timer seconds={60} label="Preparation" autoStart onComplete={() => setPhase("speak")} />
    <TextArea label="Notes" />
    <AudioRecorder maxSeconds={120} onRecorded={(blob, secs) => upload(blob, secs)} />
