/**
 * Issue 2912: the pattern-suggestions card is gone from the chat renderer.
 *
 * Concept: a number a person sees must come from something measured, and an action
 * button must not run a learned pattern on a code-made confidence (Arch's ruling,
 * 2026-12-30). The card showed "N% confidence" with a bar and, at 0.9 or above, an
 * "Execute Now" button. Nothing a page loads ever drew it: the only caller of
 * renderSuggestions was the renderer file's own handleDirectResponse, and chat.js
 * has its own copy of that function inside its own scope. Arch ruled the family may
 * be removed (Rule 0). This file holds that it is gone and stays gone.
 *
 * Layer: the real renderer file run in jsdom, and the source text of the files a
 * page loads. Not covered: the server still puts `suggestions` in the reply's JSON
 * (left on purpose; the learning plan decides it), and nothing here is a served read.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');
const RENDERER = path.join(ROOT, 'web/assets/bot-message-renderer.js');

const REMOVED = [
  'handleDirectResponse',
  'handleErrorResponse',
  'renderSuggestions',
  'renderSuggestionCard',
  'toggleSuggestionsPanel',
  'handleSuggestionFeedback',
  'handleExecute',
  'handleSkip',
  'handleDisable',
  'removeSuggestionCard',
  'showFeedbackToast',
  'hasSeenSuggestions',
  'markSuggestionsAsSeen',
  'renderOnboardingTooltip',
  'dismissOnboarding',
  'showLearnMore',
  'closeLearnMoreModal',
];
const KEPT = ['renderBotMessage', 'handleWorkflowResponse', '_escapeHtml', '_escapeAttr'];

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

describe('issue 2912: the renderer file no longer defines the card or its handlers', () => {
  const source = fs.readFileSync(RENDERER, 'utf8');

  test.each(REMOVED)('%s is not defined in the renderer file', (name) => {
    expect(source).not.toMatch(new RegExp(`function\\s+${name}\\s*\\(`));
  });

  test.each(KEPT)('control: %s is still defined', (name) => {
    expect(source).toMatch(new RegExp(`function\\s+${name}\\s*\\(`));
  });

  test('the file holds no confidence wording, no Execute button and no learning route', () => {
    expect(source).not.toMatch(/confidence/i);
    expect(source).not.toMatch(/Execute Now/);
    expect(source).not.toMatch(/\/api\/v1\/learning\//);
  });

  test('loaded as a page loads it, none of the removed names is a global', () => {
    // eslint-disable-next-line no-new-func
    const names = new Function(
      'marked',
      'DOMPurify',
      `${source}\nreturn { ${[...REMOVED, ...KEPT]
        .map((n) => `${n}: typeof ${n}`)
        .join(', ')} };`
    )(undefined, undefined);
    REMOVED.forEach((n) => expect(names[n]).toBe('undefined'));
    KEPT.forEach((n) => expect(names[n]).toBe('function'));
  });
});

describe('issue 2912: nothing a page loads draws the card or calls its routes', () => {
  const files = servedSources();

  test('control: the walk found the served files', () => {
    expect(files.length).toBeGreaterThan(20);
    expect(files).toContain(RENDERER);
    expect(files).toContain(path.join(ROOT, 'web/static/js/chat.js'));
  });

  test.each([
    'renderSuggestions',
    'renderSuggestionCard',
    'handleSuggestionFeedback',
    'handleExecute',
    'suggestions-badge',
    'suggestion-card',
    'confidence-bar',
  ])('%s appears in no served file', (needle) => {
    // A whole name: "insight-confidence-bar" (another, unused template) is not this card's.
    const whole = new RegExp(`(?<![\\w-])${needle}(?![\\w-])`);
    const hits = files.filter((f) => whole.test(fs.readFileSync(f, 'utf8')));
    expect(hits.map((f) => path.relative(ROOT, f))).toEqual([]);
  });

  test('no served file calls the pattern execute or feedback route', () => {
    const hits = files.filter((f) =>
      /learning\/patterns\/[^'"`]*\/(execute|feedback)/.test(fs.readFileSync(f, 'utf8'))
    );
    expect(hits.map((f) => path.relative(ROOT, f))).toEqual([]);
  });

  test("chat.js keeps its own response handlers, which never touch result.suggestions", () => {
    const chat = fs.readFileSync(path.join(ROOT, 'web/static/js/chat.js'), 'utf8');
    expect(chat).toMatch(/function handleDirectResponse\(result, element\)/); // control
    expect(chat).not.toMatch(/result\.suggestions/);
  });
});
