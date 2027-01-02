# Mobile web: template structure rulings (Arch, 2027-01-01)

**For:** CXO's outline (`docs/internal/design/mobile-web-design-process-outline-cxo-2027-01-01.md`, section "Where I need a structural ruling"), answered before the 01-08 proposal so the proposal can build on it. Epic 2591.
**Read from the code, origin/main today:**
- 34 pages extend one shell, `templates/layouts/app_shell.html` (104 lines).
- 27 Jinja components sit in `templates/components/` (skeleton, toast, confirmation-dialog, chat-inline, chat-widget, nav_rail, and others).
- Sign-in (`login.html`), password reset and `setup.html` write their own `<html>`, outside the shell. 2590's test exists because of that.
- No CI job renders a page in a browser today: the e2e workflow runs pytest against the API.

## 1. One template layer, not a component framework; one responsive template per page

- **The shared shell, form pattern and message list are Jinja, in the layer that already exists:** `layouts/` for shells, `components/` for includes and macros. No client-side component framework, and no second rendering path. The app is server-rendered with page scripts, and the 1.0 slice doesn't need more than that.
- **Two shells, not one per page:**
  - `app_shell.html` for the signed-in pages;
  - a new, smaller `layouts/public_shell.html` for sign-in, create account, password reset and setup.
  - The four standalone pages move onto it, so the 1.0 slice shares one shell pattern and the viewport comes from the shell. 2590's test stays as the guard for any page that still writes its own `<html>`.
- **One template per page, responsive, never a mobile copy and a desktop copy.** CXO's rule that words never change with width is only safe if there's one template to hold the words. Width changes layout, through CSS in the shell's stylesheet and the component's own, never the markup's text.
- **Chat:** the composer and the message list become two components (`components/composer.html`, `components/message_list.html`). The home page and the chat widget both include them. The desktop chat page is the same template at a wider width, not a second template.
- **The touch list** (44 px targets, 16 px fields) lives as CSS custom properties in the shell's stylesheet, so components use the tokens and the numbers sit in one place. **ADR or design note (Exec 01MB9T4QFF: CXO's and Arch's to settle, not xian's):** a design note, CXO's. It's an experience rule whose numbers are enforced by the tokens and layer 1's test, not an architectural decision. What *is* architectural (one template layer, two shells, frame-first routes) is this page, and a line in decisions.log.

## 2. Progressive rendering on server pages: the frame is in the first response, data comes after

- **The rule:** a page's route returns its template without awaiting any provider, integration or model call. The first HTML carries the shell, the page's one job and its main action, all usable.
- **Anything that needs a slow call** (a connected service, a model, a large list) loads afterwards from the page's script, through the existing `/api/v1/` endpoints, into a `components/skeleton.html` placeholder.
  - A failed or slow call fills its slot with a plain line and never blanks the page.
- **No streamed HTML and no server push for this.** The gain over "frame first, then fetch" is small, and it would add a second way to render.
- **The check:** a test per 1.0 page that its route returns with every provider and integration call replaced by one that never answers. Once that passes, the page can't wait on one.

## 3. The 390 px render test: two layers

- **Layer 1, in CI now, no browser:** a template test over the shared shells and components, asserting the structural rules:
  - the viewport comes from a shell;
  - the touch tokens exist and components use them, with no raw pixel size below the tokens in the shared CSS;
  - no fixed width over 390 px in shared CSS;
  - no hover-only control (a `:hover` rule with no matching `:focus` or tap path).
  - It's cheap, and it runs with the unit tests.
- **Layer 2, a real render at 390, 820 and 1180 px:** a headless browser against a local server.
  - **May assume:** a local server on a scratch database seeded by the test with a scratch account; no provider keys, with replies from a stub; a fixed clock; no network beyond localhost.
  - **Measures:** no sideways scroll; the main action inside the first screen; every target at or above the token; nothing clipped.
  - **Where it runs:** its own workflow job, not the unit suite, with a pinned browser version. Locally, it runs only through `scripts/seat_browser.py` or a launch with `--use-mock-keychain` (xian's keychain rule).
  - **A new CI job and a browser dependency are a change to a CI check**, so this layer needs HOST's read as well as mine before it is switched on. Web, the cohort's browser pilot, is the natural builder.
- **xian's phone and iPad still close each page,** as CXO's outline says. The tests are the floor, not the finish.

## What this doesn't decide

The 1.0 slice's size (Lead's, for PPM), the look, words and judging (CXO's), and the order (PPM's).

Verified how: `ls templates templates/layouts templates/components`; `grep -c extends` over the pages (34 extend the shell; `login.html` and `setup.html` don't); 2590's test read; the e2e workflow's steps read (pytest, no browser). All this turn. I rendered nothing.
