/**
 * Issue 2636: two places that write HTML from a string draw stored text as text.
 *
 * LAYER: the runtime DOM, in jsdom, through the real served sources.
 *  - the home page's greeting (templates/home.html, initializeGreeting);
 *  - the issue-created card in the chat renderer (web/assets/bot-message-renderer.js,
 *    handleWorkflowResponse).
 *
 * What it is NOT: a browser run against the app.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');
const ESCAPE_JS = fs.readFileSync(path.join(ROOT, 'web/static/js/escape.js'), 'utf8');
const RENDERER = fs.readFileSync(path.join(ROOT, 'web/assets/bot-message-renderer.js'), 'utf8');
const HOME = fs.readFileSync(path.join(ROOT, 'templates/home.html'), 'utf8');

const MARKUP = '<img src=x onerror="window.__ran2636 = 1">';

/** The text of one named function in a page's inline script, braces balanced. */
function functionSource(source, name) {
  const start = source.indexOf(`function ${name}(`);
  expect(start).toBeGreaterThan(-1);
  let depth = 0;
  for (let i = source.indexOf('{', start); i < source.length; i += 1) {
    if (source[i] === '{') depth += 1;
    if (source[i] === '}') {
      depth -= 1;
      if (depth === 0) return source.slice(start, i + 1);
    }
  }
  throw new Error(`unbalanced: ${name}`);
}

afterEach(() => {
  delete window.__ran2636;
  delete window.currentUser;
  document.body.innerHTML = '';
});

describe('home.html greeting (issue 2636)', () => {
  function runGreeting(user) {
    document.body.innerHTML =
      '<span id="greeting-text"></span><span id="greeting-time"></span>';
    window.currentUser = user;
    const code = [
      ESCAPE_JS,
      "const USER_TIMEZONE = '';", // the page sets this from the server; empty means local time
      functionSource(HOME, 'faceOptions'),
      functionSource(HOME, 'greetingWordFor'),
      functionSource(HOME, 'initializeGreeting'),
      'initializeGreeting();',
    ].join('\n');
    // eslint-disable-next-line no-new-func
    new Function(code)();
    return document.getElementById('greeting-text');
  }

  test('a display name holding markup is drawn as text', () => {
    const el = runGreeting({ display_name: MARKUP, username: 'xian' });
    expect(el.querySelectorAll('img')).toHaveLength(0);
    expect(el.querySelector('.greeting-name').textContent).toBe(MARKUP);
    expect(window.__ran2636).toBeUndefined();
  });

  test('a username is used when there is no display name, also as text', () => {
    const el = runGreeting({ display_name: '', username: `a&b ${MARKUP}` });
    expect(el.querySelectorAll('img')).toHaveLength(0);
    expect(el.querySelector('.greeting-name').textContent).toBe(`a&b ${MARKUP}`);
  });

  test('an ordinary name reads as before', () => {
    const el = runGreeting({ display_name: 'Xian', username: 'xian' });
    expect(el.textContent).toMatch(/^Good (morning|afternoon|evening), Xian$/);
  });
});

describe('issue-created card in the chat renderer (issue 2636)', () => {
  function loadRenderer() {
    // eslint-disable-next-line no-new-func
    return new Function(
      'marked',
      'DOMPurify',
      'module',
      'window',
      `${RENDERER}\nreturn { handleWorkflowResponse };`
    )(undefined, undefined, undefined, window);
  }

  function card(issue) {
    const { handleWorkflowResponse } = loadRenderer();
    const el = document.createElement('div');
    document.body.appendChild(el);
    const log = jest.spyOn(console, 'log').mockImplementation(() => {});
    handleWorkflowResponse({ type: 'create_issue', tasks: [{ result: { issue } }] }, el);
    log.mockRestore();
    return el;
  }

  test('a title holding markup is drawn as text', () => {
    const el = card({ number: 12, title: MARKUP, url: 'https://github.com/o/r/issues/12' });
    expect(el.querySelectorAll('img')).toHaveLength(0);
    expect(el.textContent).toContain(MARKUP);
    expect(el.textContent).toContain('#12:');
    expect(window.__ran2636).toBeUndefined();
  });

  test('an http address becomes the link, with its quotes kept inside the attribute', () => {
    const url = 'https://github.com/o/r/issues/12?x="><img src=x onerror="window.__ran2636=1">';
    const el = card({ number: 12, title: 'Fix it', url });
    const link = el.querySelector('a');
    expect(link.getAttribute('href')).toBe(url);
    expect(link.getAttribute('rel')).toBe('noopener');
    expect(el.querySelectorAll('img')).toHaveLength(0);
  });

  test('an address that is not http is shown as text, not as a link', () => {
    const el = card({ number: 12, title: 'Fix it', url: 'javascript:window.__ran2636=1' });
    expect(el.querySelector('a')).toBeNull();
    expect(el.textContent).toContain('javascript:window.__ran2636=1');
  });

  test('a number that is not a number is drawn as text', () => {
    const el = card({ number: MARKUP, title: 'Fix it', url: 'https://github.com/o/r/issues/1' });
    expect(el.querySelectorAll('img')).toHaveLength(0);
  });
});
