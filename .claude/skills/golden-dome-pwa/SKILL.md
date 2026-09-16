---
name: golden-dome-pwa
description: Use when touching Golden Dome's PWA layer — sw.js, manifest.json, icons, offline caching, "why is the deployed game stale", or when a commit is rejected by sw-check.
---

# Golden Dome PWA

Site: https://jakeave.github.io/golden-dome/ (GitHub Pages, static). `manifest.json` (`display: fullscreen`, scope `./`), `sw.js`, icons, `splash.png`, `shot-*.png`. Both pages register `sw.js` and carry `apple-mobile-web-app-capable` for iOS fullscreen.

## How sw.js works

- `VERSION` names the cache. `ASSETS` is the precache list (pages, `sim/*.js`, the four icons, manifest).
- Install precaches with `new Request(a, { cache: 'reload' })`. **Do not drop that option** — plain `addAll` may be served from the HTTP cache and quietly refill the new `VERSION` with exactly the bytes the bump was meant to drop.
- Fetch: cache-first, refresh in background, `ignoreSearch` so every `play.html?map=..&seed=..` maps to the one cached page. A miss awaits the network and falls back to `Response.error()` — never `undefined`, which would make `respondWith` throw.
- `activate` deletes every cache whose name isn't `VERSION`.
- `splash.png` and the two `shot-*.png` screenshots are deliberately **not** precached: install-UI only, never needed offline, and `splash.png` is 2048².

## The rule

**Any change to a file in `ASSETS` needs a `VERSION` bump** (`gd-vN` → `gd-vN+1`). Otherwise installed clients keep the old build until the background refresh happens to win. `deno task sw-check` (in pre-commit) enforces this: it fails when a precached file is staged and `VERSION` equals HEAD's. It also fails if an `ASSETS` entry doesn't exist on disk.

New asset the game loads at runtime? Add it to `ASSETS` and bump `VERSION`.

## How a new build reaches a running client

`install` calls `skipWaiting()` and `activate` calls `clients.claim()`, so a new worker takes over as soon as it is fetched — which fires `controllerchange` in every open page.

- `index.html` reloads immediately on `controllerchange`, **but only if `navigator.serviceWorker.controller` was already set at load**. Without that guard the first-ever worker's `clients.claim()` reloads every new visitor for nothing.
- `play.html` sets a `pendingUpdate` flag and shows an `UPDATE READY` toast, then reloads from the rAF loop only once `game.phase === 'build'` — never mid-wave. The save is a deterministic command log that replays, so the reload is lossless.
- Both pages call `reg.update()` on `visibilitychange`, so an installed app that is never fully closed still notices a deploy.

## Icons

| file | role |
|---|---|
| `apple-touch-icon.png` 180 | iOS home screen |
| `icon-192.png` | Android launcher / `any` |
| `icon-512.png` | splash + store, `any` |
| `icon-maskable-512.png` | `maskable` **only** |

The maskable one is a separate file because Android masks it to a circle: the art is scaled to the inner 80% safe zone (410px) on a `#0b1220` field. Never give one file `"any maskable"` — the `any` slot then gets an over-padded icon, or the mask crops the art.

Regenerate from `icon-512.png` with `sips` + PIL; see `docs/plans/2026-09-16-pwa-hardening.md` for the exact recipe.

## Splash

`splash.png` is a 2048² lockup (logo, `GOLDEN DOME`, `MISSILE DEFENSE`) on `#0b1220`, referenced by a single `apple-touch-startup-image` link with no `media` attribute — best-effort; per-device `media` variants only if a real device ignores it.

iOS scale-to-fills a square splash, and crops differently per orientation: a 1206×2622 portrait screen keeps only the central **46% of the width**, a 2622×1206 landscape screen only the central **46% of the height**. So anything that must always be visible has to fit a **central ~942px box**. Regenerate with `python3 .claude/skills/golden-dome-pwa/mksplash.py` from the repo root (needs PIL + Menlo); it auto-fits the type and asserts the safe box — keep the assert.

## Orientation

`manifest.json` says `"orientation": "any"` on purpose — manifest orientation is app-wide, and the map menu should rotate freely. `play.html` asks for landscape itself with `screen.orientation.lock('landscape')`, which only resolves in an installed/fullscreen context and does not exist on iOS at all. That is fine: portrait fits since the `fit()` fix, and `#rot` hints at the better view. Do not put `orientation` back in the manifest — it would re-lock the menu.

## Screenshots

`shot-wide.png` 1280×720 and `shot-narrow.png` 720×1280 feed Chrome's rich install dialog. `sizes` in the manifest must match the file exactly or Chrome drops them. Regenerate by serving the game, driving it to a busy wave via `window.GD`, and `toDataURL()` on the canvas (backing store is 2× — `FINE = 2`, so 1248×576), then letterbox onto the target size in PIL.

## Other layout and lifecycle bits

- `visibilitychange` resumes the `AudioContext` — iOS suspends it on background and nothing else brings it back, so sound would die permanently after one task-switch.
- Screen wake lock is taken on the first user gesture and re-taken on becoming visible; it auto-releases whenever the page hides, so the `release` handler clears the handle.
- `index.html`'s `body` grid column is `minmax(0, 900px)`, **not** an auto column: an auto column is sized by `.maps`'s max-content (capped at its own `max-width: 900px`), so the menu stayed 900px wide on a 390px phone and ran off-screen.
- `fit()` measures `documentElement.clientWidth/Height`, **not** `innerWidth/Height` — the latter includes a desktop scrollbar and makes the canvas ~15px too wide. It scales below 1× too; a `Math.max(1, …)` floor used to clip the 624px canvas on any phone in portrait.

## Verify locally

```
deno task serve
```
Open http://localhost:4507/, DevTools → Application → Service Workers (should be activated) → Cache Storage `gd-vN` should list every `ASSETS` entry. Toggle Offline, reload `/play.html?map=valley&seed=1` — canvas must render. Headless: navigate, then `await navigator.serviceWorker.ready; (await (await caches.open('gd-vN')).keys()).length`.

Note: the in-app Claude Browser pane cannot register a service worker at all ("unknown error occurred when fetching the script"). Use Playwright or a real browser for any SW check; the pane is fine for layout and gameplay.

Stale SW while developing: DevTools → Application → Service Workers → "Update on reload" / Unregister.
