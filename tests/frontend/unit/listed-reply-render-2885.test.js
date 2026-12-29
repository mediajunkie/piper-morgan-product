/**
 * Issue 2885: a listed reply renders as a list on the chat page.
 *
 * Concept: the words a reply builder writes are only right if the page shows them the way they were meant.
 *
 * Web's served read of issue 2880's row r found six titles and a question in one
 * paragraph: one <p>, no <br>, no <li>. The builders wrote one bullet-glyph line per
 * title, which Markdown does not read as a list. `reminder_copy.listed` now writes a
 * Markdown list with blank lines around it, and escapes each title so the page shows
 * it as typed.
 *
 * Layer: the REAL vendored marked (15.0.12) and the REAL vendored DOMPurify (3.2.7)
 * through renderBotMessage in jsdom: the served pipeline without the browser. The
 * text rendered is the fixture `tests/frontend/fixtures/listed-replies-2885.json`,
 * which `tests/unit/services/intent_service/test_listed_replies_2885.py` pins as the
 * helper's own output. Not covered here: the page's CSS (whether a list item shows
 * a bullet mark is the stylesheet's doing) and the served turn, which is Web's read.
 */

const fs = require('fs');
const path = require('path');

function loadRenderer(markedImpl, purify) {
  const code = fs.readFileSync(
    path.join(__dirname, '../../../web/assets/bot-message-renderer.js'),
    'utf8'
  );
  const wrapped = new Function('marked', 'DOMPurify', `${code}\nreturn { renderBotMessage };`);
  return wrapped(markedImpl, purify).renderBotMessage;
}

function realPurify() {
  let purify = require('../../../web/static/vendor/purify-3.2.7.min.js');
  if (!purify.sanitize && typeof purify === 'function') purify = purify(window);
  return purify;
}

function realMarked() {
  const m = require('../../../web/static/vendor/marked-15.0.12.min.js');
  return m.marked && typeof m.marked.use === 'function' ? m.marked : m;
}

function asElement(html) {
  const div = document.createElement('div');
  div.innerHTML = html;
  return div;
}

const CASES = JSON.parse(
  fs.readFileSync(path.join(__dirname, '../fixtures/listed-replies-2885.json'), 'utf8')
).cases;

function caseNamed(name) {
  const found = CASES.find((c) => c.name === name);
  if (!found) throw new Error(`no fixture case named ${name}`);
  return found;
}

function paragraphs(el) {
  // Paragraphs of the reply itself, not ones inside a list item.
  return Array.from(el.querySelectorAll('p')).filter((p) => !p.closest('li'));
}

describe('issue 2885: a listed reply through the page renderer (real marked + DOMPurify)', () => {
  let renderBotMessage;

  beforeEach(() => {
    renderBotMessage = loadRenderer(realMarked(), realPurify());
  });

  test('six titles are six list items and the question is its own paragraph', () => {
    const c = caseNamed('six plain titles then a question');
    const el = asElement(renderBotMessage(c.text));
    const items = Array.from(el.querySelectorAll('li'));
    expect(items.map((li) => li.textContent.trim())).toEqual(c.items);
    expect(el.querySelectorAll('ul').length).toBe(1);
    const paras = paragraphs(el).map((p) => p.textContent.trim());
    expect(paras).toEqual([c.lead, c.after[0]]);
  });

  test('the question is not inside the last list item', () => {
    const c = caseNamed('six plain titles then a question');
    const el = asElement(renderBotMessage(c.text));
    const last = Array.from(el.querySelectorAll('li')).pop();
    expect(last.textContent).not.toContain('Before I touch these');
  });

  test('a leaving line and the question are two paragraphs after the list', () => {
    const c = caseNamed('a leaving line and a question');
    const el = asElement(renderBotMessage(c.text));
    expect(el.querySelectorAll('li').length).toBe(c.items.length);
    expect(paragraphs(el).map((p) => p.textContent.trim())).toEqual([c.lead, ...c.after]);
  });

  test('the old form is the fault: bullet-glyph lines are one paragraph and no list', () => {
    // What the builders wrote before, kept here so the difference is on the record.
    const c = caseNamed('six plain titles then a question');
    const old = [c.lead, ...c.items.map((t) => `\u2022 ${t}`), c.after[0]].join('\n');
    const el = asElement(renderBotMessage(old));
    expect(el.querySelectorAll('li').length).toBe(0);
    expect(el.querySelectorAll('p').length).toBe(1);
  });

  describe('a title that holds Markdown or a tag shows as typed', () => {
    const c = caseNamed('titles that hold Markdown or a tag');

    test('every title is one list item whose text is the title as typed', () => {
      const el = asElement(renderBotMessage(c.text));
      const items = Array.from(el.querySelectorAll('li'));
      expect(items.map((li) => li.textContent.trim())).toEqual(c.items);
    });

    test('no title became a heading, an emphasis, code, a quote or a nested list', () => {
      const el = asElement(renderBotMessage(c.text));
      for (const tag of ['h1', 'h2', 'h3', 'em', 'strong', 'code', 'blockquote', 'ol', 'li li', 'ul ul']) {
        expect(el.querySelectorAll(tag).length).toBe(0);
      }
      expect(el.querySelectorAll('ul').length).toBe(1);
    });

    test('a tag in a title is visible text, not an element (HOST, mail 01MAYQ6V0ENWAAYDQJ55J2YFB5)', () => {
      const el = asElement(renderBotMessage(c.text));
      expect(el.querySelectorAll('b').length).toBe(0);
      expect(el.textContent).toContain('a <b>bold</b> idea');
    });

    test('a bracketed link in a title is not made a link by its brackets', () => {
      const el = asElement(renderBotMessage(c.text));
      const item = Array.from(el.querySelectorAll('li')).find((li) =>
        li.textContent.includes('[docs]')
      );
      expect(item).toBeDefined();
      expect(item.textContent.trim()).toBe('see [docs](http://x.test)');
    });

    test('the closing words are their own paragraph', () => {
      const el = asElement(renderBotMessage(c.text));
      expect(paragraphs(el).map((p) => p.textContent.trim())).toEqual([c.lead, c.after[0]]);
    });
  });
});

/**
 * Issue 2886: the other two forms that name a title. The sentence form (five or
 * fewer titles, in quotation marks) and the numbered list now write each title
 * through the same escape, so a title holding Markdown or a tag shows as typed there
 * too. The text rendered is `tests/frontend/fixtures/title-forms-2886.json`, which
 * `tests/unit/services/intent_service/test_title_forms_2886.py` pins as the builders'
 * own output.
 */
const FORM_CASES = JSON.parse(
  fs.readFileSync(path.join(__dirname, '../fixtures/title-forms-2886.json'), 'utf8')
).cases;

const FORMATTING_TAGS = ['h1', 'h2', 'h3', 'em', 'strong', 'code', 'del', 'blockquote', 'b', 'ul'];

describe('issue 2886: the sentence form and the numbered list show a title as typed', () => {
  let renderBotMessage;

  beforeEach(() => {
    renderBotMessage = loadRenderer(realMarked(), realPurify());
  });

  test('the fixture covers both forms', () => {
    expect(new Set(FORM_CASES.map((c) => c.form))).toEqual(new Set(['sentence', 'numbered']));
  });

  for (const c of FORM_CASES.filter((x) => x.form === 'sentence')) {
    describe(c.name, () => {
      test('the sentence is one paragraph that reads as typed', () => {
        const el = asElement(renderBotMessage(c.text));
        const paras = Array.from(el.querySelectorAll('p'));
        expect(paras.length).toBe(1);
        expect(paras[0].textContent.trim()).toBe(c.shown);
      });

      test('no title became a heading, emphasis, code, a tag or a list', () => {
        const el = asElement(renderBotMessage(c.text));
        for (const tag of [...FORMATTING_TAGS, 'ol', 'li']) {
          expect(el.querySelectorAll(tag).length).toBe(0);
        }
      });

      test('no title became a link by its brackets', () => {
        const el = asElement(renderBotMessage(c.text));
        for (const a of Array.from(el.querySelectorAll('a'))) {
          // A bare address may be linked by the renderer; a bracketed label may not.
          expect(a.textContent).not.toBe('docs');
        }
      });
    });
  }

  for (const c of FORM_CASES.filter((x) => x.form === 'numbered')) {
    describe(c.name, () => {
      test('every title is one numbered item whose text is the title as typed', () => {
        const el = asElement(renderBotMessage(c.text));
        expect(el.querySelectorAll('ol').length).toBe(1);
        const items = Array.from(el.querySelectorAll('ol > li'));
        expect(items.map((li) => li.textContent.trim())).toEqual(c.items);
      });

      test('no title became a heading, emphasis, code, a tag or a nested list', () => {
        const el = asElement(renderBotMessage(c.text));
        for (const tag of [...FORMATTING_TAGS, 'li li', 'ol ol']) {
          expect(el.querySelectorAll(tag).length).toBe(0);
        }
      });

      test('the closing words are their own paragraph, outside the list', () => {
        const el = asElement(renderBotMessage(c.text));
        const paras = paragraphs(el).map((p) => p.textContent.trim());
        expect(paras[paras.length - 1]).toBe(c.tail);
      });
    });
  }

  test('the old form is the fault: a bare title in a sentence renders as emphasis', () => {
    const el = asElement(renderBotMessage('Complete 1 to-do: "ship *now*"? (yes/no)'));
    expect(el.querySelectorAll('em').length).toBe(1);
  });
});

/**
 * Issue 2893: a GitHub or calendar title quoted in a reply. The text rendered is
 * `tests/frontend/fixtures/title-forms-2893.json`, which
 * `tests/unit/services/intent_service/test_outside_titles_2893.py` pins as the
 * builders' own output. The meeting note opens with code's own bold "Note", so
 * `strong` is allowed exactly once there and nowhere else.
 */
const OUTSIDE_CASES = JSON.parse(
  fs.readFileSync(path.join(__dirname, '../fixtures/title-forms-2893.json'), 'utf8')
).cases;

describe('issue 2893: a GitHub or calendar title in a reply shows as typed', () => {
  let renderBotMessage;

  beforeEach(() => {
    renderBotMessage = loadRenderer(realMarked(), realPurify());
  });

  test('the fixture covers a GitHub title, a calendar title and a milestone name', () => {
    expect(new Set(OUTSIDE_CASES.map((c) => c.kind))).toEqual(
      new Set(['duplicate issue', 'meeting in minutes', 'meeting coming up', 'milestone scope'])
    );
  });

  for (const c of OUTSIDE_CASES) {
    describe(c.name, () => {
      test('the reply is one paragraph that reads as typed', () => {
        const el = asElement(renderBotMessage(c.text));
        const paras = Array.from(el.querySelectorAll('p'));
        expect(paras.length).toBe(1);
        expect(paras[0].textContent.trim()).toBe(c.shown);
        expect(paras[0].textContent).toContain(c.title);
      });

      test('the title became no emphasis, code, heading or list', () => {
        const el = asElement(renderBotMessage(c.text));
        for (const tag of ['h1', 'h2', 'h3', 'em', 'code', 'del', 'blockquote', 'ul', 'ol', 'li']) {
          expect(el.querySelectorAll(tag).length).toBe(0);
        }
        const bold = Array.from(el.querySelectorAll('strong')).map((s) => s.textContent);
        expect(bold).toEqual(c.kind.startsWith('meeting') ? ['Note'] : []);
      });

      test('the title became no link by its brackets', () => {
        const el = asElement(renderBotMessage(c.text));
        for (const a of Array.from(el.querySelectorAll('a'))) {
          expect(a.textContent).not.toBe('login');
        }
      });
    });
  }
});
