/**
 * Issue 2538, row 3: a setup that finished without adding the saved key says so
 * on the page.
 *
 * /api/v1/setup/complete answers success with one of two lines. The plain one
 * ("Setup complete! You're signed in.") needs no place on the page: the person
 * sees the next step. The other says the saved key was not added to the account,
 * and until this file the page dropped it, so the person went on with no key and
 * no word about it.
 *
 * The line is the server's, shown whole through textContent, in a paragraph at
 * the top of step 4, where the person lands. It is not a toast: it stays. Any
 * success line that is not the plain one is shown, so a line the server adds
 * later is not dropped the same way.
 */
const SETUP_COMPLETE_LINE = "Setup complete! You're signed in.";
const SETUP_COMPLETE_NOTICE_ID = 'setup-complete-notice';

/**
 * Show the server's success line on step 4 when it is not the plain one.
 * Returns true when a line was shown.
 */
function showSetupCompleteNotice(message, doc) {
  const root = doc || document;
  const el = root.getElementById(SETUP_COMPLETE_NOTICE_ID);
  if (!el) {
    return false;
  }
  const line = typeof message === 'string' ? message.trim() : '';
  if (!line || line === SETUP_COMPLETE_LINE) {
    el.textContent = '';
    el.hidden = true;
    return false;
  }
  el.textContent = line;
  el.hidden = false;
  return true;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { showSetupCompleteNotice, SETUP_COMPLETE_LINE, SETUP_COMPLETE_NOTICE_ID };
}
