/**
 * Issue 2639: one check for an address a page takes from a value.
 *
 * A link or a navigation whose target is not written in the page goes through one
 * of these first. Each returns the address when it passes and '' when it does not,
 * so a caller treats a refused address as no address and takes the path it already
 * has for that.
 *
 *   PiperAddress.http(value)        an absolute http: or https: address, nothing else
 *   PiperAddress.path(value)        a path on this site: starts with one '/', never
 *                                   '//', no backslash, no control character
 *   PiperAddress.httpOrPath(value)  either of the two
 *
 * Escaping is a different check: it stops markup, and it leaves `javascript:` and
 * `data:` addresses as they are. A value placed in an href inside a string of HTML
 * is checked here and escaped as well.
 */
// A top-level name, like escapeHtml in escape.js: page scripts call it bare, and the
// node harness that runs a page's script (scripts/card_state_file.py) loads this file
// the same way a <script src> does.
var PiperAddress = (function () {
  'use strict';

  // Tab, newline and other control characters are dropped by a browser when it reads
  // an address, so "java\nscript:" is "javascript:". An address holding one is refused.
  var CONTROL = /[\u0000-\u001f\u007f]/;

  function text(value) {
    return typeof value === 'string' ? value.trim() : '';
  }

  function http(value) {
    var s = text(value);
    if (!s || CONTROL.test(s)) return '';
    return /^https?:\/\/[^\s/?#\\]/i.test(s) ? s : '';
  }

  function path(value) {
    var s = text(value);
    if (!s || CONTROL.test(s)) return '';
    if (s.charAt(0) !== '/' || s.charAt(1) === '/' || s.indexOf('\\') !== -1) return '';
    return s;
  }

  function httpOrPath(value) {
    return http(value) || path(value);
  }

  return { http: http, path: path, httpOrPath: httpOrPath };
})();

if (typeof window !== 'undefined') {
  window.PiperAddress = PiperAddress;
}
if (typeof module !== 'undefined' && module.exports) {
  module.exports = PiperAddress;
}
