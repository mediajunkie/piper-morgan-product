/**
 * Issue 2632 [SECURITY]: stored text on the Lists, Projects and Work items pages is drawn as text.
 *
 * LAYER: the runtime DOM, in jsdom. Each page builds its cards in an inline <script> template
 * string and sets it with innerHTML. This suite takes that script out of the template, evaluates
 * it with the real escape.js and permissions.js, and renders hostile records into a jsdom
 * container. It shows the escaping works when the code runs: no element is created, no handler
 * fires, and the person still sees the text they stored.
 *
 * It is the same shape as todos-page-xss.test.js (issue 1578) and files-page-xss.test.js (1581),
 * for the two sibling pages that sweep missed, and for Work items.
 *
 * What it is NOT: a browser run against the app. fetch, Dialog and the toasts are stubbed.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');
const ESCAPE_JS = fs.readFileSync(path.join(ROOT, 'web/static/js/escape.js'), 'utf8');
const PERMISSIONS = fs.readFileSync(path.join(ROOT, 'web/static/js/permissions.js'), 'utf8');

// Breaks out of HTML text, a double-quoted attribute and a single-quoted JS string.
const HOSTILE = '<img src=x onerror="window.__pwned = true">\'";--</script>';
const HOSTILE_ATTR = '"><img src=x onerror="window.__pwned = true">';

function loadPage(template, exported, { sharing = false } = {}) {
  const html = fs.readFileSync(path.join(ROOT, 'templates', template), 'utf8');
  const inline = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)]
    .map((m) => m[1])
    .join('\n');
  for (const name of exported) {
    expect(inline).toContain(`function ${name}`);
  }
  // Share is hidden on beta (SHARING_ENABLED = false, issue 2166). The share-path pins load the
  // page with it on, so the protection is measured for the day it returns.
  expect(PERMISSIONS).toContain('const SHARING_ENABLED = false;');
  const permissions = sharing
    ? PERMISSIONS.replace('const SHARING_ENABLED = false;', 'const SHARING_ENABLED = true;')
    : PERMISSIONS;
  const wrapped = `
    ${ESCAPE_JS}
    ${permissions}
    ${inline}
    return { ${exported.join(', ')} };
  `;
  // eslint-disable-next-line no-new-func
  return new Function(wrapped)();
}

function inert(container) {
  expect(container.querySelectorAll('img, script')).toHaveLength(0);
  expect(window.__pwned).toBeUndefined();
}

beforeEach(() => {
  window.currentUser = { user_id: 'u1', username: 'xian', is_admin: false };
  delete window.__pwned;
  delete window.LifecycleIndicator;
  global.ToastMessages = { success: jest.fn(), error: jest.fn(), info: jest.fn() };
  global.Dialog = { show: jest.fn(), confirm: jest.fn(), close: jest.fn() };
});

afterEach(() => {
  delete global.ToastMessages;
  delete global.Dialog;
  delete window.currentUser;
  delete window.LifecycleIndicator;
});

describe('lists.html (issue 2632)', () => {
  const container = () => document.getElementById('lists-container');
  const load = (opts) => loadPage('lists.html', ['renderLists', 'renderCurrentShares'], opts);

  beforeEach(() => {
    document.body.innerHTML = '<div id="lists-container"></div>';
  });

  test('a hostile name and description are shown as text', () => {
    load().renderLists([{ id: 'l1', name: HOSTILE, description: HOSTILE, owner_id: 'u1' }]);
    inert(container());
    expect(container().querySelector('.resource-title').textContent).toContain('<img src=x onerror=');
    expect(container().querySelector('.resource-item > p').textContent).toBe(HOSTILE);
  });

  test("a hostile owner name on another account's list is shown as text", () => {
    load().renderLists([
      {
        id: 'l2',
        name: 'benign',
        owner_id: 'attacker',
        owner_username: HOSTILE,
        shared_with: [{ user_id: 'u1', role: 'VIEWER' }],
      },
    ]);
    inert(container());
    expect(container().querySelector('.shared-indicator').textContent).toContain('<img src=x');
  });

  test('the Share button carries the name as data, never inside its handler', () => {
    load({ sharing: true }).renderLists([{ id: 'l3', name: HOSTILE, owner_id: 'u1' }]);
    const btn = container().querySelector('.share-btn');
    expect(btn).toBeTruthy();
    const onclick = btn.getAttribute('onclick');
    expect(onclick).toContain('l3');
    expect(onclick).not.toContain('<img');
    expect(onclick).not.toContain('__pwned');
    expect(btn.dataset.listName).toBe(HOSTILE); // the exact name, as data
    inert(container());
  });

  test('a hostile share row is shown as text', () => {
    const holder = document.createElement('div');
    holder.innerHTML = load().renderCurrentShares(
      [{ user_id: 'u2', user_email: HOSTILE, role: 'VIEWER' }],
      'lists',
      'l1'
    );
    inert(holder);
    expect(holder.querySelector('strong').textContent).toBe(HOSTILE);
  });
});

describe('projects.html (issue 2632)', () => {
  const container = () => document.getElementById('projects-container');
  const load = (opts) => loadPage('projects.html', ['renderProjects', 'renderCurrentShares'], opts);

  beforeEach(() => {
    document.body.innerHTML = '<div id="projects-container"></div>';
  });

  test('a hostile name, description and start date are shown as text', () => {
    load().renderProjects([
      { id: 'p1', name: HOSTILE, description: HOSTILE, start_date: HOSTILE, owner_id: 'u1' },
    ]);
    inert(container());
    expect(container().querySelector('.project-link').textContent).toContain('<img src=x onerror=');
    expect(container().querySelector('.resource-item > p').textContent).toBe(HOSTILE);
    expect(container().querySelector('.resource-item > small').textContent).toBe(`Start: ${HOSTILE}`);
  });

  test("a hostile owner name on another account's project is shown as text", () => {
    load().renderProjects([
      {
        id: 'p2',
        name: 'benign',
        owner_id: 'attacker',
        owner_username: HOSTILE,
        shared_with: [{ user_id: 'u1', role: 'VIEWER' }],
      },
    ]);
    inert(container());
    expect(container().querySelector('.shared-indicator').textContent).toContain('<img src=x');
  });

  test('a hostile lifecycle state stays inside its attribute', () => {
    window.LifecycleIndicator = { getPhrase: (s) => `phase of ${s}` };
    load().renderProjects([
      { id: 'p3', name: 'benign', owner_id: 'u1', lifecycle_state: HOSTILE_ATTR },
    ]);
    inert(container());
    const indicator = container().querySelector('.lifecycle-indicator');
    expect(indicator.getAttribute('data-lifecycle-stage')).toBe(HOSTILE_ATTR);
    expect(indicator.querySelector('.lifecycle-phrase').textContent).toBe(`phase of ${HOSTILE_ATTR}`);
  });

  test('the Share button carries the name as data, never inside its handler', () => {
    load({ sharing: true }).renderProjects([{ id: 'p4', name: HOSTILE, owner_id: 'u1' }]);
    const btn = container().querySelector('.share-btn');
    expect(btn).toBeTruthy();
    const onclick = btn.getAttribute('onclick');
    expect(onclick).toContain('p4');
    expect(onclick).not.toContain('<img');
    expect(onclick).not.toContain('__pwned');
    expect(btn.dataset.projectName).toBe(HOSTILE);
    inert(container());
  });

  test('a hostile share row is shown as text', () => {
    const holder = document.createElement('div');
    holder.innerHTML = load().renderCurrentShares(
      [{ user_id: 'u2', user_email: HOSTILE, role: 'VIEWER' }],
      'projects',
      'p1'
    );
    inert(holder);
    expect(holder.querySelector('strong').textContent).toBe(HOSTILE);
  });
});

describe('work_items.html (issue 2632)', () => {
  const container = () => document.getElementById('work-items-container');
  const load = () => loadPage('work_items.html', ['renderWorkItems']);

  beforeEach(() => {
    document.body.innerHTML = '<div id="work-items-container"></div>';
  });

  test('every field that comes from another system is shown as text', () => {
    window.LifecycleIndicator = { getPhrase: (s) => `phase of ${s}` };
    load().renderWorkItems([
      {
        id: 'w1',
        title: HOSTILE,
        type: HOSTILE_ATTR,
        status: HOSTILE_ATTR,
        priority: HOSTILE,
        description: HOSTILE,
        assignee: HOSTILE,
        lifecycle_state: HOSTILE_ATTR,
        external_url: 'https://example.com/issue/1',
        source_system: HOSTILE,
      },
    ]);
    inert(container());
    expect(container().querySelector('.resource-title').textContent).toContain('<img src=x onerror=');
    expect(container().querySelector('.work-item-type').textContent).toBe(HOSTILE_ATTR);
    expect(container().querySelector('.work-item-status').textContent).toBe(HOSTILE_ATTR);
    expect(container().querySelector('.work-item-external-link').textContent).toContain('<img src=x');
  });

  test('an address that is not http or https never becomes a link', () => {
    load().renderWorkItems([
      { id: 'w2', title: 'benign', external_url: 'javascript:window.__pwned = true' },
      { id: 'w3', title: 'benign', external_url: ' javascript:window.__pwned = true' },
      { id: 'w4', title: 'benign', external_url: 'data:text/html,<script>window.__pwned = true</script>' },
    ]);
    expect(container().querySelectorAll('a')).toHaveLength(0);
    inert(container());
  });

  test('an http address is kept, with a hostile one held inside the attribute', () => {
    const url = `https://example.com/?q=${HOSTILE_ATTR}`;
    load().renderWorkItems([{ id: 'w5', title: 'benign', external_url: url }]);
    const link = container().querySelector('a.work-item-external-link');
    expect(link.getAttribute('href')).toBe(url);
    expect(link.getAttribute('rel')).toBe('noopener noreferrer');
    inert(container());
  });
});

describe('standup.html (issue 2632)', () => {
  // The standup page's items come from other systems: a meeting's title, a pull request's
  // title. Its renderer is a closure inside the click handler, so this reads the source of the
  // one function and evaluates it alone.
  function loadRenderItems() {
    const html = fs.readFileSync(path.join(ROOT, 'templates/standup.html'), 'utf8');
    const start = html.indexOf('const renderItems = (items) => {');
    const end = html.indexOf('// #1889', start);
    expect(start).toBeGreaterThan(-1);
    expect(end).toBeGreaterThan(start);
    const source = html.slice(start, end);
    // eslint-disable-next-line no-new-func
    return new Function(`
      ${ESCAPE_JS}
      const STANDUP_ITEM_CAP = 4;
      ${source}
      return renderItems;
    `)();
  }

  test('a hostile item, in each of its shapes, is shown as text', () => {
    const renderItems = loadRenderItems();
    const holder = document.createElement('ul');
    holder.innerHTML = renderItems([
      HOSTILE,
      { display: HOSTILE, meta: HOSTILE, icon: HOSTILE, lifecycle_state: HOSTILE_ATTR },
    ]);
    inert(holder);
    const items = holder.querySelectorAll('li');
    expect(items).toHaveLength(2);
    expect(items[0].textContent).toBe(HOSTILE);
    expect(items[1].textContent).toContain('<img src=x onerror=');
    expect(items[1].querySelector('.lifecycle-slot').getAttribute('data-stage')).toBe(HOSTILE_ATTR);
    expect(items[1].querySelector('.standup-item-meta').textContent).toBe(`— ${HOSTILE}`);
  });

  test('the page still caps the list and says how many more', () => {
    const renderItems = loadRenderItems();
    const holder = document.createElement('ul');
    holder.innerHTML = renderItems(['a', 'b', 'c', 'd', 'e', 'f']);
    expect(holder.querySelectorAll('li')).toHaveLength(5);
    expect(holder.querySelector('.standup-item-more').textContent).toBe('…and 2 more');
  });
});

// HOST's read (12-11): the Remove button on a share row. Its three values ride in data
// attributes; none is written inside the handler's text, where an attribute-escaped quote is
// decoded again before the script engine reads it.
describe.each([
  ['lists.html', 'lists', 'l1'],
  ['projects.html', 'projects', 'p1'],
  // Issue 2707: the to-do page has no share row; single to-do sharing was removed.
])('%s share row Remove button (issue 2632)', (template, resourceType, resourceId) => {
  const QUOTE_BREAK = "x'),window.__ran2632=1,('";

  afterEach(() => {
    delete window.__ran2632;
    delete window.removeShare;
    global.fetch.mockReset();
  });

  test('a stored id with quotes in it stays data, and Remove sends it as one path part', async () => {
    const page = loadPage(template, ['renderCurrentShares', 'removeShare']);
    window.removeShare = page.removeShare;
    global.fetch.mockImplementation(async () => ({ ok: false, json: async () => ({}) }));
    document.body.innerHTML = `<div id="holder">${page.renderCurrentShares(
      [{ user_id: QUOTE_BREAK, user_email: null, role: 'VIEWER' }],
      resourceType,
      resourceId
    )}</div>`;
    const button = document.querySelector('#holder button');
    expect(button.getAttribute('onclick')).toBe(
      'removeShare(this.dataset.resourceType, this.dataset.resourceId, this.dataset.shareUserId)'
    );
    expect(button.dataset.shareUserId).toBe(QUOTE_BREAK);
    expect(button.dataset.resourceType).toBe(resourceType);
    expect(button.dataset.resourceId).toBe(resourceId);

    button.click();
    await new Promise((r) => setTimeout(r, 0));
    expect(window.__ran2632).toBeUndefined();
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(global.fetch.mock.calls[0][0]).toBe(
      `/api/v1/${resourceType}/${resourceId}/share/${encodeURIComponent(QUOTE_BREAK)}`
    );
  });
});
