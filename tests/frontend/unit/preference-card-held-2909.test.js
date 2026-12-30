/**
 * Issue 2909, first landing: the preference suggestion card is held, and it shows no
 * confidence number.
 *
 * Concept: a number a person sees must come from something measured. The card under a
 * chat reply showed "Confidence: 50%" with a bar. The figure is a fixed weight a
 * pattern rule carries, the same for every sentence that matches the rule.
 *
 * What changed: chat.js no longer draws the card (CXO's hold, 2026-12-29), and the
 * card's markup in preferences.js no longer has the percentage or the bar, so the
 * number does not come back when the hold is lifted.
 *
 * Layer: the real preferences.js run in jsdom, and the source text of the files a
 * page loads. Not covered here: chat.js's send handler run end to end, and the
 * served turn, which is Web's read.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');
const PREFERENCES = path.join(ROOT, 'web/static/js/preferences.js');

function loadPreferences() {
  const code = fs.readFileSync(PREFERENCES, 'utf8');
  // eslint-disable-next-line no-new-func
  const wrapped = new Function(
    'window',
    'document',
    `${code}\nreturn { createSuggestionElement, renderPreferenceSuggestions };`
  );
  return wrapped(window, document);
}

function hint(overrides = {}) {
  return {
    id: 'hint-1',
    dimension: 'technical_depth',
    explanation: 'You asked for more explanation.',
    confidence_score: 0.5,
    detection_method: 'LANGUAGE_PATTERNS',
    ...overrides,
  };
}

/** Every .js and .html file under the folders a page is served from. */
function servedSources() {
  const out = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        if (entry.name !== 'vendor' && entry.name !== 'node_modules') walk(full);
      } else if (/\.(js|html)$/.test(entry.name)) {
        out.push(full);
      }
    }
  };
  ['web/static', 'web/assets', 'templates'].forEach((d) => walk(path.join(ROOT, d)));
  return out;
}

describe('issue 2909: the card shows no confidence number or bar', () => {
  let P;

  beforeEach(() => {
    document.body.innerHTML = '';
    P = loadPreferences();
  });

  test.each([0.5, 0.87, 1, 0, undefined])('score %p: no percentage, no bar', (score) => {
    const el = P.createSuggestionElement(hint({ confidence_score: score }));
    expect(el.textContent).not.toMatch(/%/);
    expect(el.textContent).not.toMatch(/confidence/i);
    expect(el.querySelector('[class*="confidence"]')).toBeNull();
    expect(el.querySelector('.suggestion-meta')).toBeNull();
    expect(el.innerHTML).not.toMatch(/width:\s*\d/);
  });

  test('control: the card still has its line, its dimension and both buttons', () => {
    const el = P.createSuggestionElement(hint());
    expect(el.id).toBe('pref-hint-hint-1');
    expect(el.querySelector('.suggestion-text').textContent).toBe(
      'You asked for more explanation.'
    );
    expect(el.querySelector('.suggestion-dimension').textContent).toBe('Technical depth');
    expect(el.querySelector('.btn-accept').textContent.trim()).toBe('Apply');
    expect(el.querySelector('.btn-dismiss').textContent.trim()).toBe('Dismiss');
  });

  test('the stylesheet the file injects has no confidence rule left', () => {
    const css = Array.from(document.head.querySelectorAll('style'))
      .map((s) => s.textContent)
      .join('\n');
    expect(css).toMatch(/\.suggestion-container/); // control: the style was injected
    expect(css).not.toMatch(/confidence/);
  });
});

describe('issue 2909: nothing a page loads draws the card', () => {
  test('the only mention of renderPreferenceSuggestions( is its own definition', () => {
    const files = servedSources();
    expect(files.length).toBeGreaterThan(20); // control: the walk found the served files
    expect(files).toContain(path.join(ROOT, 'web/static/js/chat.js'));

    const callers = [];
    for (const file of files) {
      const lines = fs.readFileSync(file, 'utf8').split('\n');
      lines.forEach((line, i) => {
        if (/renderPreferenceSuggestions\s*\(/.test(line)) {
          callers.push(`${path.relative(ROOT, file)}:${i + 1}: ${line.trim()}`);
        }
      });
    }
    expect(callers).toHaveLength(1);
    expect(callers[0]).toMatch(
      /^web\/static\/js\/preferences\.js:\d+: function renderPreferenceSuggestions\(/
    );
  });

  test('chat.js does not name the card renderer at all', () => {
    const chat = fs.readFileSync(path.join(ROOT, 'web/static/js/chat.js'), 'utf8');
    expect(chat).toMatch(/handleDirectResponse\(result, botDiv\)/); // control: the reply path is here
    expect(chat).not.toMatch(/renderPreferenceSuggestions/);
  });
});
