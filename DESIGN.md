# Dev Desk design — "Console", editor style

Dev Desk is used when something is broken and someone needs an answer: docs, issues,
logs, code. It should feel like a good code editor: slate panes, file-like tabs, a
folder sidebar, a status bar at the bottom. Information first, the evidence for
every answer one glance away. Nothing on the screen is there to look nice.

## Layout

- Three panes on desktop. Left (240px): project and source filters with counts and a
  time range. Middle: question and answer. Right (360px): the evidence for the answer,
  a doc page or section, an issue, a log line with its time, `file:line`. Click opens
  a preview in place.
- Under 1100px wide the evidence pane becomes a drawer.
- Lists are tables: connectors, runs, archive, history, analytics. Not card grids.
- 4px grid. Rows 32px. Radius 0 on rows and tables, 4px on inputs and buttons,
  6px on dialogs and menus.

## Colour

Neutrals, one accent, and severity colours that only mean severity.

| Token | Dark | Light | Used for |
|---|---|---|---|
| `bg` | `#303841` | `#fbfcfd` | editor area, the answer |
| `panel` | `#262c33` | `#eef1f4` | sidebar and sources pane |
| `chrome` | `#1f242a` | `#e3e7ec` | tab bar and status bar |
| `line` | `#3d4650` | `#d3d9e0` | borders and row dividers |
| `text` | `#d8dee9` | `#2e3540` | main text |
| `muted` | `#a3abb8` | `#5b6574` | metadata |
| `accent` | `#5fb4b4` | `#1d7272` | cyan: active tab line, links, focus, main button, citations |
| `sev-high` / `sev-mid` | `#ff8589` / `#f9ae58` | `#b42318` / `#8a5300` | errors and warnings only |
| `ok` | `#99c794` | `#2f6b2a` | success only |

The dark palette follows the colours of the classic slate editor schemes (Mariana style).
Every text pair passes WCAG AA in both themes.

Text uses several colours on purpose, like editor syntax colours. Each colour means one
thing everywhere: headings blue, bold orange, inline code green, list markers purple,
citations and links cyan. Source types too: docs blue, logs orange, issues green, code
yellow, notes
purple, the same in the filter, the sources pane and the answer.
Code blocks have their own palette (`--code-*`), like the editor: keywords purple,
functions blue, strings green, numbers orange, comments grey. Purple is only for code
keywords, never for the interface.

The values live in `frontend/app/globals.css` and nowhere else. Use the Tailwind names
(`bg-panel`, `border-line`, `text-muted`, `text-accent`...). Both themes are real, the
default follows the system, the choice is saved in the browser.

Severity always has text and an icon too, never colour alone.

## Type

IBM Plex Sans for the interface, IBM Plex Mono only for log lines, code, file names,
ids and timestamps. Self-hosted with `@fontsource`, no font CDN.

Sizes and letter spacing come from IBM Carbon, the system Plex was drawn for:

| Use | Size / line height | Tracking | Tailwind |
|---|---|---|---|
| metadata, table headers | 12 / 16 | 0.32px | `text-xs` |
| interface text | 14 / 20 | 0.16px | `text-sm` |
| answers (reading) | 14 / 22, max 72 characters per line | 0.16px | `answer` |
| section titles | 16 / 24, 600 | | `text-base` |
| page titles | 20 / 28, 600 | | `text-xl` |

Numbers in tables use `tabular-nums`. Nothing bigger than 20px inside the app.

## Answers

- Answers render as markdown: short headings, lists, tables, code blocks with highlighting.
- Every claim cites its source inline as a small cyan `[1]`. Hover shows the source,
  click selects it in the evidence pane on the right.
- The evidence pane always lists all sources of the current answer: number, type, name,
  match score. Click opens the excerpt in place.

## Banned

The lint rule in `frontend/eslint.config.mjs` fails the build on the first five, and on
Tailwind's own colour scales (`zinc-400`, `sky-500`...). `lib/__tests__/design-guard.test.ts`
checks the CSS: no gradients or blur, and no purple in the interface tokens.

- indigo, violet, purple in the interface (purple code keywords are fine)
- gradients, `backdrop-blur`, glass panels
- glow or coloured shadows. One plain shadow is allowed, only on menus and dialogs
- `rounded-xl` and bigger, `rounded-full`, pill buttons
- hardcoded colours in classes (`bg-[#09090b]`), use tokens
- animations when something appears. Only 120ms colour changes on hover, focus, press,
  and nothing at all with `prefers-reduced-motion`
- a login page that is a glowing card in the middle of the screen
- all-caps labels, emoji as icons, numbers that are not real data

## Words

Buttons say what they do: "Add connector", "Run sync", "Restore chunk". Empty states
say the next step: "No connectors. Add one to sync GitHub issues or logs".
