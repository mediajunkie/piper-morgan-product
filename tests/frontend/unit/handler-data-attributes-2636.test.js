/**
 * Issue 2636: buttons on the project configuration panel and the Connected apps page carry
 * their values in data attributes, and the handler's text is a constant.
 *
 * LAYER: the runtime DOM, in jsdom. Each page's inline <script> is taken out of the template,
 * evaluated with the real escape.js, and given records whose text holds quotes and markup.
 * The button is then clicked, so the handler really runs.
 *
 * It is the same shape as page-text-escaping-2632.test.js (the share row's Remove button).
 *
 * What it is NOT: a browser run against the app. fetch and Dialog are stubbed.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');
const ESCAPE_JS = fs.readFileSync(path.join(ROOT, 'web/static/js/escape.js'), 'utf8');

// A single quote ends a JS string once the attribute's entities are decoded.
const QUOTE_BREAK = "x'),window.__ran2636=1,('";
// An entity the HTML parser decodes into a double quote before the script engine runs.
const ENTITY_BREAK = 'x&quot;+(window.__ran2636=1)+&quot;';
const MARKUP = '<img src=x onerror="window.__ran2636 = 1">';

function inlineScript(template) {
  const html = fs.readFileSync(path.join(ROOT, 'templates', template), 'utf8');
  const script = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)]
    .map((m) => m[1])
    .join('\n');
  const markup = html
    .replace(/\{#-[\s\S]*?-#\}/g, '')
    .replace(/<script[\s\S]*?<\/script>/g, '')
    .replace(/<style[\s\S]*?<\/style>/g, '');
  return { script, markup };
}

const tick = () => new Promise((r) => setTimeout(r, 0));

beforeEach(() => {
  delete window.__ran2636;
  global.Dialog = { show: jest.fn(), confirm: jest.fn(), close: jest.fn() };
  global.Toast = { show: jest.fn(), success: jest.fn(), error: jest.fn(), warning: jest.fn() };
});

afterEach(() => {
  delete global.Dialog;
  delete global.Toast;
  delete window.PiperProjectConfigPanel;
  delete window.revokeConnection;
  delete window.__ran2636;
  global.fetch.mockReset();
  document.body.innerHTML = '';
});

describe('project_config_panel.html (issue 2636)', () => {
  const INTEGRATION = {
    id: 'i1',
    name: QUOTE_BREAK,
    type: 'jira',
    is_active: true,
    config: { note: ENTITY_BREAK, other: MARKUP },
  };
  const REPO = { id: 'r1', full_name: QUOTE_BREAK, provider: 'github', is_primary: false, url: '' };

  async function mountPanel() {
    const { script, markup } = inlineScript('components/project_config_panel.html');
    document.body.innerHTML = `<h1>Demo</h1>${markup}`;
    global.fetch.mockImplementation(async (url) => ({
      ok: true,
      json: async () =>
        String(url).endsWith('/repositories')
          ? { repositories: [REPO] }
          : { integrations: [INTEGRATION] },
    }));
    // eslint-disable-next-line no-new-func
    new Function(`${ESCAPE_JS}\n${script}`)();
    window.PiperProjectConfigPanel.mount('p1');
    await tick();
    await tick();
  }

  test('Unlink carries the repository in data attributes and passes its name as text', async () => {
    await mountPanel();
    const button = document.querySelector('#pcp-repositories-list button');
    expect(button.getAttribute('onclick')).toBe(
      'PiperProjectConfigPanel.unlinkRepo(this.dataset.repoId, this.dataset.repoName)'
    );
    expect(button.dataset.repoId).toBe('r1');
    expect(button.dataset.repoName).toBe(QUOTE_BREAK);

    button.click();
    expect(window.__ran2636).toBeUndefined();
    expect(global.Dialog.confirm).toHaveBeenCalledTimes(1);
    expect(global.Dialog.confirm.mock.calls[0][0].title).toBe(`Unlink ${QUOTE_BREAK} from Demo?`);
  });

  test('Edit carries only the id, and the dialog gets the stored record', async () => {
    await mountPanel();
    const button = [...document.querySelectorAll('#pcp-integrations-list button')].find(
      (b) => b.textContent.trim() === 'Edit'
    );
    expect(button.getAttribute('onclick')).toBe(
      'PiperProjectConfigPanel.editIntegrationById(this.dataset.integrationId)'
    );
    expect(button.dataset.integrationId).toBe('i1');
    // The record's stored settings are nowhere in the button's own markup.
    expect(button.outerHTML).not.toContain('note');
    expect(button.outerHTML).not.toContain('onerror');

    button.click();
    expect(window.__ran2636).toBeUndefined();
    expect(global.Dialog.show).toHaveBeenCalledTimes(1);
    expect(global.Dialog.show.mock.calls[0][0].title).toBe(`Edit ${QUOTE_BREAK}`);
  });

  test('Edit with an id the panel does not hold opens nothing', async () => {
    await mountPanel();
    window.PiperProjectConfigPanel.editIntegrationById('nope');
    expect(global.Dialog.show).not.toHaveBeenCalled();
  });

  test('Remove carries the integration in data attributes and passes its name as text', async () => {
    await mountPanel();
    const button = [...document.querySelectorAll('#pcp-integrations-list button')].find(
      (b) => b.textContent.trim() === 'Remove'
    );
    expect(button.getAttribute('onclick')).toBe(
      'PiperProjectConfigPanel.removeIntegration(this.dataset.integrationId, this.dataset.integrationName)'
    );
    expect(button.dataset.integrationId).toBe('i1');
    expect(button.dataset.integrationName).toBe(QUOTE_BREAK);

    button.click();
    expect(window.__ran2636).toBeUndefined();
    expect(global.Dialog.confirm).toHaveBeenCalledTimes(1);
    expect(global.Dialog.confirm.mock.calls[0][0].title).toBe(`Remove ${QUOTE_BREAK}?`);
  });

  test('no element is made from stored text', async () => {
    await mountPanel();
    expect(document.querySelectorAll('#project-config-panel-root img')).toHaveLength(0);
  });
});

describe('settings_connected_apps.html (issue 2636)', () => {
  function loadPage() {
    const { script } = inlineScript('settings_connected_apps.html');
    for (const name of ['renderActiveList', 'revokeConnection']) {
      expect(script).toContain(`function ${name}`);
    }
    // eslint-disable-next-line no-new-func
    return new Function(
      `${ESCAPE_JS}\n${script}\nreturn { renderActiveList, revokeConnection };`
    )();
  }

  test.each([
    ['a single quote', QUOTE_BREAK],
    ['an entity for a double quote', ENTITY_BREAK],
    ['markup', MARKUP],
  ])('Revoke passes an app name holding %s as text', async (_label, name) => {
    const page = loadPage();
    window.revokeConnection = jest.fn();
    document.body.innerHTML = '<div id="active-connections-list"></div>';
    page.renderActiveList([
      { client_id: 'c1', client_name: name, connected_at: null, last_used_at: null },
    ]);
    const list = document.getElementById('active-connections-list');
    expect(list.querySelectorAll('img')).toHaveLength(0);
    expect(list.querySelector('.connection-name').textContent).toBe(name);

    const button = list.querySelector('button.btn-revoke');
    expect(button.getAttribute('onclick')).toBe(
      'revokeConnection(this.dataset.clientId, this.dataset.clientName)'
    );
    button.click();
    expect(window.__ran2636).toBeUndefined();
    expect(window.revokeConnection).toHaveBeenCalledTimes(1);
    expect(window.revokeConnection).toHaveBeenCalledWith('c1', name);
  });
});

describe('settings_slack.html (issue 2636)', () => {
  const LINE =
    "Piper couldn't load your Slack channels. Nothing was changed. " +
    'Reload to try again, and if it keeps happening, reconnect Slack.';

  async function failedLoad(fetchImpl) {
    const { script } = inlineScript('settings_slack.html');
    expect(script).toContain('function loadChannelSettings');
    document.body.innerHTML =
      '<div id="channel-settings-content"></div><div id="channel-settings-form"></div>';
    global.parseApiDetail = (detail, fallback) => detail || fallback;
    global.fetch.mockImplementation(fetchImpl);
    const errorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    // eslint-disable-next-line no-new-func
    const page = new Function(`${ESCAPE_JS}\n${script}\nreturn { loadChannelSettings };`)();
    await page.loadChannelSettings();
    errorSpy.mockRestore();
    delete global.parseApiDetail;
    return document.getElementById('channel-settings-content');
  }

  test('a failed channel load shows our one sentence and none of the reply\'s text', async () => {
    const content = await failedLoad(async () => ({
      ok: false,
      status: 502,
      json: async () => ({ detail: `Failed to fetch Slack channels: ${MARKUP}` }),
    }));
    expect(content.querySelectorAll('img')).toHaveLength(0);
    expect(content.textContent.trim()).toBe(LINE);
    expect(content.querySelector('[role="alert"]')).not.toBeNull();
    expect(window.__ran2636).toBeUndefined();
  });

  test('a request that never reaches the server shows its own line (CXO)', async () => {
    const content = await failedLoad(async () => {
      throw new TypeError('Failed to fetch');
    });
    expect(content.textContent.trim()).toBe(
      "Piper couldn't reach the server to load your Slack channels. " +
        'Check your connection and reload the page.'
    );
    expect(content.querySelector('[role="alert"]')).not.toBeNull();
  });

  test('a reply that is not JSON still shows the first sentence', async () => {
    const content = await failedLoad(async () => ({
      ok: false,
      status: 502,
      json: async () => {
        throw new SyntaxError('Unexpected token <');
      },
    }));
    expect(content.textContent.trim()).toBe(LINE);
  });
});
