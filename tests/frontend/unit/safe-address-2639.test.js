/**
 * Issue 2639: the one check for an address a page takes from a value.
 *
 * LAYER: the real web/static/js/safe-address.js, evaluated in jsdom, and two callers
 * through their real served sources (templates/integrations.html's configureHref, and
 * the navigation line in web/static/js/permission-intents.js).
 *
 * What it is NOT: a browser run against the app, and not a proof for every caller.
 * The per-file census (tests/unit/templates/test_address_write_census_2639.py) pins
 * that every address write was read and that no server reply field is used unchecked.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '../../..');
const SOURCE = fs.readFileSync(path.join(ROOT, 'web/static/js/safe-address.js'), 'utf8');
const INTEGRATIONS = fs.readFileSync(path.join(ROOT, 'templates/integrations.html'), 'utf8');
const PERMISSION = fs.readFileSync(path.join(ROOT, 'web/static/js/permission-intents.js'), 'utf8');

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

beforeAll(() => {
  // eslint-disable-next-line no-eval
  (0, eval)(SOURCE);
});

const SCRIPT_ADDRESSES = [
  'javascript:alert(1)',
  'JavaScript:alert(1)',
  ' javascript:alert(1)',
  'java\nscript:alert(1)',
  'java\tscript:alert(1)',
  'data:text/html,<script>alert(1)</script>',
  'vbscript:msgbox(1)',
  'blob:https://example.com/abc',
  'file:///etc/hosts',
];

describe('PiperAddress.http', () => {
  test('the script populates window.PiperAddress', () => {
    expect(typeof window.PiperAddress.http).toBe('function');
    expect(typeof window.PiperAddress.path).toBe('function');
    expect(typeof window.PiperAddress.httpOrPath).toBe('function');
  });

  test.each([
    'https://github.com/apps/piper/installations/new',
    'http://localhost:8001/auth/callback?x=1#y',
    'HTTPS://Example.com',
  ])('keeps an http(s) address: %s', (value) => {
    expect(window.PiperAddress.http(value)).toBe(value);
  });

  test('trims the spaces around an address', () => {
    expect(window.PiperAddress.http('  https://example.com/a  ')).toBe('https://example.com/a');
  });

  test.each(SCRIPT_ADDRESSES)('refuses %j', (value) => {
    expect(window.PiperAddress.http(value)).toBe('');
  });

  test.each([
    '/settings',
    '//example.com/x',
    'example.com',
    'https:example.com',
    'https:/example.com',
    'https://',
    'https:///x',
    'https://\\example.com',
    '',
    '   ',
  ])('refuses what is not an absolute http(s) address: %j', (value) => {
    expect(window.PiperAddress.http(value)).toBe('');
  });

  test.each([null, undefined, 0, 42, {}, [], true, { href: 'https://example.com' }])(
    'refuses a value that is not text: %p',
    (value) => {
      expect(window.PiperAddress.http(value)).toBe('');
    },
  );
});

describe('PiperAddress.path', () => {
  test.each(['/', '/settings', '/settings/integrations/github', '/projects/abc?tab=settings#x'])(
    'keeps a path on this site: %s',
    (value) => {
      expect(window.PiperAddress.path(value)).toBe(value);
    },
  );

  test.each([
    '//example.com',
    '//example.com/x',
    '/\\example.com',
    '/a\\b',
    'https://example.com',
    'settings',
    './settings',
    '/a\nb',
    '',
    ...SCRIPT_ADDRESSES,
  ])('refuses %j', (value) => {
    expect(window.PiperAddress.path(value)).toBe('');
  });

  test('httpOrPath keeps either and refuses the rest', () => {
    expect(window.PiperAddress.httpOrPath('/settings')).toBe('/settings');
    expect(window.PiperAddress.httpOrPath('https://example.com/x')).toBe('https://example.com/x');
    SCRIPT_ADDRESSES.concat(['//example.com']).forEach((value) => {
      expect(window.PiperAddress.httpOrPath(value)).toBe('');
    });
  });
});

describe('the integrations page: a card link (configureHref)', () => {
  let configureHref;
  beforeAll(() => {
    // eslint-disable-next-line no-eval
    configureHref = (0, eval)(`(${functionSource(INTEGRATIONS, 'configureHref')})`);
  });

  test('a path from the server is used as it is', () => {
    expect(configureHref({ name: 'slack', configure_url: '/settings/integrations/slack' })).toBe(
      '/settings/integrations/slack',
    );
  });

  test('an http(s) address from the server is used as it is', () => {
    expect(configureHref({ name: 'github', configure_url: 'https://github.com/settings/installations' })).toBe(
      'https://github.com/settings/installations',
    );
  });

  test.each([...SCRIPT_ADDRESSES, '//example.com', undefined, null, ''])(
    'anything else (%j) falls back to the card’s own settings page',
    (value) => {
      expect(configureHref({ name: 'slack', configure_url: value })).toBe('/settings/integrations/slack');
    },
  );

  test('the fallback encodes the name', () => {
    expect(configureHref({ name: 'a/b c' })).toBe('/settings/integrations/a%2Fb%20c');
  });

  test('every card link on the page goes through it', () => {
    expect(INTEGRATIONS).not.toMatch(/href="\$\{integration\.configure_url/);
    expect((INTEGRATIONS.match(/href="\$\{configureHref\(integration\)\}"/g) || []).length).toBe(5);
  });
});

describe('permission intents: the typed word becomes a path on this site or the home page', () => {
  test('the three navigation lines use PiperAddress.path with a home fallback', () => {
    const lines = PERMISSION.split('\n').filter((line) => line.includes('window.location.href ='));
    expect(lines.length).toBe(3);
    lines.forEach((line) => {
      expect(line.trim()).toBe("window.location.href = PiperAddress.path(`/${resourceType}`) || '/';");
    });
  });

  test.each([
    ['lists', '/lists'],
    ['todos', '/todos'],
    ['/example.com', '/'],
    ['\\example.com', '/'],
  ])('a type of %j goes to %j', (resourceType, expected) => {
    expect(window.PiperAddress.path(`/${resourceType}`) || '/').toBe(expected);
  });
});
