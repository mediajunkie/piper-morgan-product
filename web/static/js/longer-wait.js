/**
 * Issue 2540: say more than "Thinking..." when a chat turn is slow.
 *
 * A chat turn is one request and one reply, so the server cannot say anything
 * before the work is done. The page can. After LONGER_WAIT_MS the pending
 * "Thinking..." message is replaced by CXO's line (2026-12-05). The page knows
 * nothing about the file or the provider, so the line is true of any slow turn
 * (Arch's ruling, 2026-12-05). Measured the same day on beta: a long file's
 * summary took about 33 seconds with only "Thinking..." on screen.
 *
 * The line is written straight into the pending element, never through
 * appendMessage, so it is not saved to chat history. When the reply arrives
 * chat.js removes the pending element, and the timer then finds nothing to
 * change.
 */
const LONGER_WAIT_MS = 8000;
const LONGER_WAIT_LINE = 'Still working. This one is taking a little longer.';

/**
 * Arm the longer-wait line for one pending message element.
 * Returns the timer id, so a caller may clear it; it is safe not to.
 */
function armLongerWait(pendingEl, ms) {
  return setTimeout(function () {
    if (pendingEl && pendingEl.isConnected) {
      pendingEl.textContent = LONGER_WAIT_LINE;
    }
  }, typeof ms === 'number' ? ms : LONGER_WAIT_MS);
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { armLongerWait, LONGER_WAIT_MS, LONGER_WAIT_LINE };
}
