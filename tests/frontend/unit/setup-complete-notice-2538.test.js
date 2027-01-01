/**
 * Issue 2538, row 3: when setup finishes without adding the saved key, the person
 * reads the server's line on step 4.
 *
 * Before this, /api/v1/setup/complete returned the line and the page went straight to
 * step 4 without reading it (Arch, 2027-01-01). CXO's rulings for the fix: the line is
 * visible where the person lands, shown whole, and the plain complete line does not
 * appear beside it.
 *
 * LAYER: runtime DOM via jsdom, through the REAL served script
 * (web/static/js/setup-complete-notice.js), given the reply the server sends on a
 * failed copy. What it is NOT: a browser run against the live server, or setup.js's own
 * fetch (that call is pinned at source in
 * tests/unit/web/test_setup_complete_notice_2538.py, with the template's element).
 */

const path = require('path');

const { showSetupCompleteNotice, SETUP_COMPLETE_LINE, SETUP_COMPLETE_NOTICE_ID } = require(
  path.join(__dirname, '../../../web/static/js/setup-complete-notice.js')
);

// The server's two success lines (web/api/routes/setup.py). The Python test pins that
// these are the constants' own text.
const KEY_NOT_ADDED =
  "Setup is complete, but your saved key wasn't added to your account. " +
  'Add it in Settings → LLM API Keys.';

function step4() {
  document.body.innerHTML =
    '<div id="step-4" class="setup-step">' +
    '<h2>Your Projects</h2>' +
    '<p id="setup-complete-notice" class="setup-complete-notice" role="status" hidden></p>' +
    '</div>';
  return document.getElementById(SETUP_COMPLETE_NOTICE_ID);
}

test('the failed-copy reply puts its whole line on step 4', () => {
  const el = step4();
  const reply = { success: true, message: KEY_NOT_ADDED, redirect_url: '/' };
  expect(showSetupCompleteNotice(reply.message)).toBe(true);
  expect(el.hidden).toBe(false);
  expect(el.textContent).toBe(KEY_NOT_ADDED);
  expect(document.getElementById('step-4').textContent).toContain(KEY_NOT_ADDED);
});

test('the plain complete line is not shown, alone or beside the other', () => {
  const el = step4();
  expect(showSetupCompleteNotice(SETUP_COMPLETE_LINE)).toBe(false);
  expect(el.hidden).toBe(true);
  expect(el.textContent).toBe('');
  showSetupCompleteNotice(KEY_NOT_ADDED);
  expect(document.body.textContent).not.toContain(SETUP_COMPLETE_LINE);
});

test('a reply with no line shows nothing', () => {
  const el = step4();
  for (const message of [undefined, null, '', '   ', 42, {}]) {
    expect(showSetupCompleteNotice(message)).toBe(false);
    expect(el.hidden).toBe(true);
  }
});

test('the line is text, never markup', () => {
  const el = step4();
  showSetupCompleteNotice('<img src=x onerror="window.__hit=1"> not added');
  expect(el.children.length).toBe(0);
  expect(el.textContent).toBe('<img src=x onerror="window.__hit=1"> not added');
  expect(window.__hit).toBeUndefined();
});

test('a later plain reply clears an earlier line', () => {
  const el = step4();
  showSetupCompleteNotice(KEY_NOT_ADDED);
  showSetupCompleteNotice(SETUP_COMPLETE_LINE);
  expect(el.hidden).toBe(true);
  expect(el.textContent).toBe('');
});

test('a page without the element does not throw', () => {
  document.body.innerHTML = '';
  expect(showSetupCompleteNotice(KEY_NOT_ADDED)).toBe(false);
});
