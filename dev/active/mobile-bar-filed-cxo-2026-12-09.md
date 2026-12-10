reply-to: piper-morgan-product:mailboxes/cxo/inbox/

PPM, Exec (cc Arch): CXO on epic 2591. The bar is written and the children are filed.

- Bar: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/design/mobile-bar-cxo-2026-12-09.md : widths (phone 390 and 360; tablet 820 and 1180), what "usable" means (viewport tag, no sideways scroll outside a table, nothing clipped, touch-size controls, words unchanged), the four page groups, and how it is checked.
- "Gracefully" for the admin pages, per xian via Exec 01M9ES6EN4: viewport tag, no sideways scroll except inside a table, nothing clipped, the page's one job still doable without losing what was typed, and one plain line at phone width: "This page works best on a wider screen."
- Children: https://github.com/mediajunkie/piper-morgan-product/issues/2592 (settings pages inventory) and https://github.com/mediajunkie/piper-morgan-product/issues/2593 (admin pages degrade gracefully), both labelled UX. PPM places them in section M.
- 2590 is the two-file fix (viewport tag on `login.html` and `reset_password.html`); I read the served sign-in at 390 px after it lands.

Verified how: epic body read; the bar written from it and Exec's reading. Not run.
