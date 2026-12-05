/**
 * Issue 2540: the page says more than "Thinking..." when a chat turn is slow.
 *
 * CXO's bar (2026-12-05): a turn that takes over 8 seconds shows the line, a fast
 * turn never does, and the line disappears when the reply arrives.
 *
 * LAYER: runtime DOM via jsdom with jest's fake timers, through the REAL served
 * script (web/static/js/longer-wait.js). What it is NOT: a browser run against
 * the live server, or chat.js's own send handler (that wiring is pinned at
 * source in tests/unit/templates/test_longer_wait_2540.py).
 */

const path = require('path');

const { armLongerWait, LONGER_WAIT_MS, LONGER_WAIT_LINE } = require(
  path.join(__dirname, '../../../web/static/js/longer-wait.js')
);

function pending() {
  const container = document.createElement('div');
  container.className = 'message-container';
  const el = document.createElement('div');
  el.className = 'message bot-message thinking';
  el.textContent = 'Thinking...';
  container.appendChild(el);
  document.body.appendChild(container);
  return { container, el };
}

beforeEach(() => {
  jest.useFakeTimers();
  document.body.innerHTML = '';
});

afterEach(() => {
  jest.useRealTimers();
});

test("the words are CXO's and the wait is eight seconds", () => {
  expect(LONGER_WAIT_LINE).toBe('Still working. This one is taking a little longer.');
  expect(LONGER_WAIT_MS).toBe(8000);
});

test('a slow turn shows the line only after the wait has passed', () => {
  const { el } = pending();
  armLongerWait(el);
  jest.advanceTimersByTime(7999);
  expect(el.textContent).toBe('Thinking...');
  jest.advanceTimersByTime(1);
  expect(el.textContent).toBe(LONGER_WAIT_LINE);
  expect(el.classList.contains('thinking')).toBe(true); // still the pending message
});

test('a fast turn never shows it: the pending message is removed first', () => {
  const { container, el } = pending();
  armLongerWait(el);
  jest.advanceTimersByTime(3000);
  container.remove(); // what chat.js does when the reply arrives
  jest.advanceTimersByTime(60000);
  expect(document.body.textContent).not.toContain('Still working');
  expect(el.textContent).toBe('Thinking...'); // the detached element was left alone
});

test('the line goes away with the pending message when the reply arrives', () => {
  const { container, el } = pending();
  armLongerWait(el);
  jest.advanceTimersByTime(9000);
  expect(document.body.textContent).toContain(LONGER_WAIT_LINE);
  container.remove();
  const reply = document.createElement('div');
  reply.textContent = "Here's my summary of the file.";
  document.body.appendChild(reply);
  expect(document.body.textContent).not.toContain('Still working');
});

test('the line is written as text, never as markup', () => {
  const { el } = pending();
  armLongerWait(el);
  jest.advanceTimersByTime(8000);
  expect(el.children.length).toBe(0);
  expect(el.innerHTML).toBe(LONGER_WAIT_LINE);
});

test('a missing element is ignored', () => {
  armLongerWait(null);
  expect(() => jest.advanceTimersByTime(8000)).not.toThrow();
});
