# Dev Desk design — "Console"

Dev Desk is used when something is broken and someone needs an answer: docs, issues,
logs, code. It should look like a good ops tool. Information first, the evidence for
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
| `bg` | `#141618` | `#fafaf9` | page background |
| `panel` | `#1b1e21` | `#f1f2f0` | side panes, table headers |
| `line` | `#2c3034` | `#d9dbd8` | borders and row dividers |
| `text` | `#e4e6e3` | `#1b1d1f` | main text |
| `muted` | `#949a96` | `#5d6360` | metadata |
| `accent` | `#4fb3a9` | `#1f7a72` | links, focus ring, the main button, selection |
| `sev-high` / `sev-mid` | `#e5675e` / `#d9a13b` | `#b42318` / `#8a5a00` | errors and incidents only |
| `ok` | `#6aae7d` | `#2e7d32` | success only |

The values live in `frontend/app/globals.css` and nowhere else. Use the Tailwind names
(`bg-panel`, `border-line`, `text-muted`, `text-accent`...). Both themes are real, the
default follows the system, the choice is saved in the browser.

Severity always has text and an icon too, never colour alone.

## Type

IBM Plex Sans for the interface, IBM Plex Mono only for log lines, code, ids and
timestamps. Self-hosted with `@fontsource`, no font CDN. Sizes 12, 13, 14, 16, 20px,
body 14px. Nothing bigger than 20px inside the app.

## Banned

The lint rule in `frontend/eslint.config.mjs` checks the first five.

- indigo, violet, purple
- gradients, `backdrop-blur`, glass panels
- glow or coloured shadows. One plain shadow is allowed, only on menus and dialogs
- `rounded-xl` and bigger, pill buttons
- hardcoded colours in classes (`bg-[#09090b]`), use tokens
- animations when something appears. Only 120ms colour changes on hover, focus, press,
  and nothing at all with `prefers-reduced-motion`
- a login page that is a glowing card in the middle of the screen
- all-caps labels, emoji as icons, numbers that are not real data

## Words

Buttons say what they do: "Add connector", "Run sync", "Restore chunk". Empty states
say the next step: "No connectors. Add one to sync GitHub issues or logs".
