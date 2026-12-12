/**
 * Issue 2631: on /lists, a list opens from the keyboard and reports its state.
 *
 * Before, a list's items opened only by clicking the card, whose heading was plain text: no tab
 * stop, no role, no state. Now the list's name is a real <button> inside the heading. A native
 * button is focusable and turns Enter and Space into a click, so this suite checks the element is
 * that, and that one click toggles once and keeps aria-expanded true to the panel.
 *
 * LAYER: the runtime DOM in jsdom, with the page's inline script evaluated beside the real
 * escape.js and permissions.js. NOT covered here: a real keyboard, a screen reader, the focus
 * ring's look. Web's served keyboard walk is that evidence.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');

function loadListsPage() {
  const html = fs.readFileSync(path.join(ROOT, 'templates/lists.html'), 'utf8');
  const inline = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)]
    .map((m) => m[1])
    .join('\n');
  const wrapped = `
    ${fs.readFileSync(path.join(ROOT, 'web/static/js/escape.js'), 'utf8')}
    ${fs.readFileSync(path.join(ROOT, 'web/static/js/permissions.js'), 'utf8')}
    ${inline}
    return { renderLists, toggleListItems };
  `;
  // eslint-disable-next-line no-new-func
  const page = new Function(wrapped)();
  // The cards call the page's functions from inline handlers, which look them up as globals.
  window.toggleListItems = page.toggleListItems;
  return page;
}

const tick = () => new Promise((r) => setTimeout(r, 0));

describe('lists.html heading button (issue 2631)', () => {
  let page;

  beforeEach(() => {
    document.body.innerHTML = '<div id="lists-container"></div>';
    window.currentUser = { user_id: 'u1', username: 'xian', is_admin: false };
    global.ToastMessages = { success: jest.fn(), error: jest.fn(), info: jest.fn() };
    global.Dialog = { show: jest.fn(), confirm: jest.fn(), close: jest.fn() };
    // setup.js owns global.fetch (a jest.fn it clears before each test); give it this page's reply.
    global.fetch.mockImplementation(async () => ({
      ok: true,
      json: async () => ({ items: [{ id: 'i1', text: 'milk' }], count: 1 }),
    }));
    page = loadListsPage();
    page.renderLists([
      { id: 'l1', name: 'Groceries', owner_id: 'u1', item_count: 1 },
      { id: 'l2', name: 'Errands', owner_id: 'u1', item_count: 0 },
    ]);
  });

  afterEach(() => {
    delete global.ToastMessages;
    delete global.Dialog;
    global.fetch.mockReset();
    delete window.currentUser;
    delete window.toggleListItems;
  });

  const button = (id) => document.getElementById(`list-toggle-${id}`);
  const panel = (id) => document.getElementById(`items-panel-${id}`);

  test("each list's name is a native button inside its heading, naming the panel it opens", () => {
    for (const [id, name] of [
      ['l1', 'Groceries'],
      ['l2', 'Errands'],
    ]) {
      const b = button(id);
      expect(b.tagName).toBe('BUTTON');
      expect(b.getAttribute('type')).toBe('button');
      expect(b.closest('h3.resource-title')).toBeTruthy();
      expect(b.textContent).toBe(name);
      expect(b.getAttribute('aria-controls')).toBe(`items-panel-${id}`);
      expect(panel(id)).toBeTruthy();
      expect(b.getAttribute('aria-expanded')).toBe('false');
      expect(b.hasAttribute('tabindex')).toBe(false); // a button needs none; -1 would hide it
      expect(b.disabled).toBe(false);
    }
  });

  test('one activation opens the list once, loads its items and says expanded', async () => {
    button('l1').click(); // what Enter or Space does on a native button
    await tick();
    expect(panel('l1').classList.contains('visible')).toBe(true);
    expect(button('l1').getAttribute('aria-expanded')).toBe('true');
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(global.fetch.mock.calls[0][0]).toBe('/api/v1/lists/l1/items');
    expect(document.getElementById('items-list-l1').textContent).toContain('milk');
    // the other list is untouched
    expect(panel('l2').classList.contains('visible')).toBe(false);
    expect(button('l2').getAttribute('aria-expanded')).toBe('false');
  });

  test('a second activation closes it and says collapsed', async () => {
    button('l1').click();
    await tick();
    button('l1').click();
    await tick();
    expect(panel('l1').classList.contains('visible')).toBe(false);
    expect(button('l1').getAttribute('aria-expanded')).toBe('false');
    expect(global.fetch).toHaveBeenCalledTimes(1); // closing loads nothing
  });

  test('a mouse click on the card itself still opens the list, and the button follows', async () => {
    document.getElementById('list-l2').click();
    await tick();
    expect(panel('l2').classList.contains('visible')).toBe(true);
    expect(button('l2').getAttribute('aria-expanded')).toBe('true');
  });

  test('a click inside the open panel does not close it', async () => {
    button('l1').click();
    await tick();
    document.getElementById('new-item-l1').click();
    await tick();
    expect(panel('l1').classList.contains('visible')).toBe(true);
    expect(button('l1').getAttribute('aria-expanded')).toBe('true');
  });

  test('the button has a visible keyboard focus style of its own', () => {
    const html = fs.readFileSync(path.join(ROOT, 'templates/lists.html'), 'utf8');
    const rule = html.slice(html.indexOf('.list-toggle:focus-visible'));
    expect(rule.slice(0, rule.indexOf('}'))).toContain('outline: var(--focus-outline-width)');
  });
});
