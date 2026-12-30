/**
 * DDD Bot Message Renderer - Domain service for consistent message rendering
 */

/**
 * #1123 LINK-NEW-TAB: external links emitted by Piper open in a new tab so
 * the user's chat context isn't replaced. Internal/relative links stay
 * same-tab (those are intra-app navigation like /settings/...).
 *
 * #1992 RAW-HTML-VISIBLE: the same configuration also overrides marked's
 * `html` renderer (see htmlRenderer below).
 *
 * Configured once on first use; idempotent. Marked supports a custom renderer
 * via marked.use({ renderer: ... }) (modern) or new marked.Renderer() (legacy).
 * Try the modern path first; fall back to legacy.
 */
function _ensureLinkRendererConfigured() {
    if (typeof marked === 'undefined') return;
    if (renderBotMessage._linkRendererConfigured) return;
    const linkRenderer = (href, title, text) => {
        // The `href` may already be the full string or marked may pass an
        // object depending on version. Normalize.
        let url = href;
        let titleStr = title;
        let textStr = text;
        if (href && typeof href === 'object' && href.href) {
            url = href.href;
            titleStr = href.title;
            textStr = href.text || text;
        }
        const safeUrl = String(url || '');
        const titleAttr = titleStr ? ` title="${titleStr}"` : '';
        const isExternal = /^https?:\/\//i.test(safeUrl);
        if (isExternal) {
            return `<a href="${safeUrl}"${titleAttr} target="_blank" rel="noopener noreferrer">${textStr || safeUrl}</a>`;
        }
        return `<a href="${safeUrl}"${titleAttr}>${textStr || safeUrl}</a>`;
    };
    // #1992: marked passes raw inline/block HTML through untouched, and the
    // #1732 DOMPurify step then strips any tag it does not allow — so literal
    // text that merely LOOKS like a tag (`<city>`, a quoted `<title>`)
    // vanished from the served reply (alpha c613beabf5, 2026-10-12: 'say
    // "set my timezone to "' with the placeholder gone). Render raw HTML as
    // VISIBLE text instead: entity-escape it here, keep DOMPurify as the
    // backstop. Security-neutral or better — nothing new is let through; a
    // `<script>` in a reply now reads as text. No served string carries
    // intentional HTML (grep over services/ and web/ quoted strings,
    // 2026-10-12: 0 hits) and the floor prompt asks for markdown, so nothing
    // legitimate loses its rendering. Modern marked passes a token
    // ({ text }); legacy passes the raw string — accept both.
    const htmlRenderer = (tokenOrHtml) => {
        const raw =
            tokenOrHtml && typeof tokenOrHtml === 'object' ? tokenOrHtml.text : tokenOrHtml;
        return _escapeHtml(raw);
    };
    try {
        if (typeof marked.use === 'function') {
            marked.use({ renderer: { link: linkRenderer, html: htmlRenderer } });
        } else {
            const renderer = new marked.Renderer();
            renderer.link = linkRenderer;
            renderer.html = htmlRenderer;
            marked.setOptions({ renderer });
        }
        renderBotMessage._linkRendererConfigured = true;
    } catch (e) {
        console.warn('Marked link-renderer config failed; falling back to default:', e);
    }
}

/**
 * #1732 [SECURITY]: the render-boundary sanitizer — the ONE chokepoint between
 * message text (which carries user-controlled content, e.g. todo/reminder text
 * interpolated server-side) and innerHTML. marked does NOT sanitize; without
 * this, `<script>`/`onerror` payloads in a message execute (self-XSS minimum,
 * stored-XSS on any shared surface — the #1578 threat model).
 *
 * DOMPurify (vendored, pinned: /static/vendor/purify-3.2.7.min.js) when
 * available; ADD_ATTR keeps #1123's target="_blank" on external links, which
 * DOMPurify strips by default. If DOMPurify is missing we fail CLOSED —
 * entity-escape to inert text — never pass raw HTML through.
 */
function _sanitizeRenderedHtml(html) {
    if (typeof DOMPurify !== 'undefined' && DOMPurify.isSupported !== false) {
        return DOMPurify.sanitize(html, { ADD_ATTR: ['target'] });
    }
    return String(html)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

/**
 * Render bot message with consistent formatting
 * @param {string} content - The message content
 * @param {string} type - 'success', 'error', 'thinking'
 * @param {boolean} isThinking - Whether this is a thinking/loading state
 * @returns {string} - Rendered HTML
 */
function renderBotMessage(content, type = 'success', isThinking = false) {
    if (!content) return '';
    // #1732: thinking states are app-authored markup but still innerHTML-bound —
    // same chokepoint, no exceptions (DOMPurify preserves benign spinner markup).
    if (isThinking) return _sanitizeRenderedHtml(content);

    // Domain logic: Apply markdown only to success messages
    let processedContent = content;
    if (type === 'success' && typeof marked !== 'undefined') {
        try {
            _ensureLinkRendererConfigured();
            processedContent = marked.parse(content);
        } catch (error) {
            console.warn('Markdown parsing failed:', error);
            processedContent = content; // Fallback to raw content
        }
    }

    // #1732: sanitize EVERY path — parsed markdown, raw error text, and the
    // parse-failure fallback all reach innerHTML.
    processedContent = _sanitizeRenderedHtml(processedContent);

    // Domain logic: Apply consistent CSS classes
    const cssClasses = ['result', type];
    if (isThinking) cssClasses.push('thinking');

    return `<div class="${cssClasses.join(' ')}">${processedContent}</div>`;
}

/**
 * Escaping helpers for the one card this file writes outside the sanitizer: the
 * issue-created card in handleWorkflowResponse (issue 2636). The issue's number, title
 * and address are text from GitHub; each is escaped where it is placed.
 *
 * They were written for the pattern-suggestions card (issue 1741). That card, its
 * handlers and this file's own copies of handleDirectResponse and handleErrorResponse
 * were removed in issue 2912: nothing a page loads called them (chat.js has its own
 * copies of the two response handlers and never drew the card).
 */
function _escapeHtml(value) {
    return String(value ?? '')
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
}

// Attribute-context variant. Same escapes; the name documents the call-site
// context (mirrors templates/todos.html, #1568/#1578).
function _escapeAttr(value) {
    return _escapeHtml(value);
}

/**
 * Handle workflow completion responses
 * @param {Object} data - Workflow data object
 * @param {HTMLElement} element - DOM element to update
 */
function handleWorkflowResponse(data, element) {
    console.log('Workflow response:', data.message);

    if (data.type === 'analyze_file' || data.type === 'generate_report') {
        const message = data.message || 'File analysis completed successfully!';
        element.innerHTML = renderBotMessage(message, 'success', false);
    } else {
        // GitHub issue logic (keep existing special case)
        const finalResult = data.tasks && data.tasks[data.tasks.length - 1]?.result?.issue;
        if (finalResult && finalResult.url) {
            // Issue 2636: the issue's number, title and address are text from GitHub.
            // They are escaped, and the address becomes a link only when it is http(s).
            const issueUrl = /^https?:\/\//i.test(String(finalResult.url)) ? String(finalResult.url) : '';
            const issueLink = issueUrl
                ? `<a href="${_escapeAttr(issueUrl)}" target="_blank" rel="noopener">View on GitHub</a>`
                : _escapeHtml(finalResult.url);
            element.innerHTML = `
                <div class="result success">
                    <strong>✅ GitHub Issue Created!</strong><br>
                    <strong>#${_escapeHtml(finalResult.number)}:</strong> ${_escapeHtml(finalResult.title)}<br>
                    <strong>URL:</strong> ${issueLink}
                </div>`;
        } else {
            const message = data.message || 'Workflow completed successfully!';
            element.innerHTML = renderBotMessage(message, 'success', false);
        }
    }
}
