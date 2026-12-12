/**
 * Issue 1516 (with 2622): delete a conversation from the nav rail, for good.
 *
 * The rail (components/nav_rail.html, filled by nav.js) is the conversation list on every
 * page, and until this it rendered bare titles: nobody could reach delete at all. Each listed
 * row now carries a delete button. It asks first, in CXO's words (mail 01M9JM1TTZ, confirmed
 * 01M9KM36KR), then calls DELETE /api/v1/conversations/{id}, which since 2622 purges the
 * conversation in one transaction.
 *
 * The dialog is the promise form of Dialog.confirm (dialog.js), which builds its own element.
 * The callback form needs the #confirmation-dialog partial, and only 7 of the 36 pages that
 * carry the rail include it.
 *
 * Loaded by layouts/app_shell.html. nav.js builds its rows after DOMContentLoaded, when this
 * script has run whatever the tag order. Exported for the jest tests.
 */

// CXO's dialog, word for word: the first sentence is the title, the rest the body.
const RAIL_DELETE_TITLE = 'Delete this conversation for good?';
const RAIL_DELETE_MESSAGE =
  "Its messages are removed and can't be brought back. " +
  'Anything Piper made for you in it, such as a saved document, stays in your documents.';
const RAIL_DELETE_CONFIRM = 'Delete';
const RAIL_DELETE_LABEL = 'Delete conversation';
// The server refused (a 500): the purge is one transaction and rolled back.
const RAIL_DELETE_FAILED_TITLE = "That conversation wasn't deleted";
const RAIL_DELETE_FAILED_MESSAGE = 'Nothing was removed. Try again in a moment.';
// No reply came back: the server may have deleted it, so "nothing was removed" would be a
// guess (CXO, mail 01M9KVY2H2).
const RAIL_DELETE_UNKNOWN_TITLE = "We couldn't confirm the delete";
const RAIL_DELETE_UNKNOWN_MESSAGE =
  "We couldn't tell whether it was deleted. Reload the page to check.";

const RAIL_STORAGE_KEYS = ['piper_active_conversation_id', 'piper_chat_session_id'];

function railConversationIsCurrent(conversationId) {
  const fromUrl = new URLSearchParams(window.location.search).get('conversation');
  if (fromUrl && String(fromUrl) === String(conversationId)) return true;
  try {
    return RAIL_STORAGE_KEYS.some(function (key) {
      return localStorage.getItem(key) === String(conversationId);
    });
  } catch (e) {
    return false; // private browsing: the URL was the only signal
  }
}

// The page must not go on pointing at a conversation that no longer exists.
// piper_chat_history is the OPEN chat's cached transcript (chat.js), so it goes only when the
// open conversation was the one deleted: deleting another row must leave it alone (Arch).
function forgetRailConversation(conversationId, wasCurrent) {
  try {
    RAIL_STORAGE_KEYS.forEach(function (key) {
      if (localStorage.getItem(key) === String(conversationId)) localStorage.removeItem(key);
    });
    if (wasCurrent) localStorage.removeItem('piper_chat_history');
  } catch (e) {
    /* private browsing */
  }
}

function railDeleteNotice(title, message) {
  // Dialog.alert builds its own element. A toast needs the toast partial, which 12 of the 36
  // pages carrying the rail do not include, and a failed delete must not be silent on any.
  if (typeof Dialog.alert === 'function') Dialog.alert({ title: title, message: message });
}

/**
 * Ask, then delete. Resolves 'cancelled', 'deleted', 'failed' or 'unknown'.
 * onDeleted(wasCurrent) runs when the conversation is gone: a delete the server confirmed,
 * a 404 (already gone, or never this person's) or a 409 (two deletes raced). In each the
 * person's goal is met, so the row goes and nothing is reported (CXO, Arch).
 */
async function deleteRailConversation(conversation, onDeleted) {
  if (typeof Dialog === 'undefined' || typeof Dialog.confirm !== 'function') return 'cancelled';
  const yes = await Dialog.confirm({
    title: RAIL_DELETE_TITLE,
    message: RAIL_DELETE_MESSAGE,
    confirmText: RAIL_DELETE_CONFIRM,
  });
  if (!yes) return 'cancelled';

  let response;
  try {
    response = await fetch('/api/v1/conversations/' + encodeURIComponent(conversation.id), {
      method: 'DELETE',
      credentials: 'include',
    });
  } catch (e) {
    response = null;
  }
  if (!response) {
    railDeleteNotice(RAIL_DELETE_UNKNOWN_TITLE, RAIL_DELETE_UNKNOWN_MESSAGE);
    return 'unknown';
  }
  if (response.ok || response.status === 404 || response.status === 409) {
    const wasCurrent = railConversationIsCurrent(conversation.id);
    forgetRailConversation(conversation.id, wasCurrent);
    if (typeof onDeleted === 'function') onDeleted(wasCurrent);
    return 'deleted';
  }
  railDeleteNotice(RAIL_DELETE_FAILED_TITLE, RAIL_DELETE_FAILED_MESSAGE);
  return 'failed';
}

/** The row's delete button. textContent and setAttribute only: a title is never markup. */
function buildRailDeleteButton(conversation, onDeleted) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'nav-rail-chat-delete';
  button.textContent = '×';
  button.title = RAIL_DELETE_LABEL;
  button.setAttribute(
    'aria-label',
    RAIL_DELETE_LABEL + ': ' + (conversation.title || 'Untitled conversation')
  );
  button.addEventListener('click', function (event) {
    event.preventDefault();
    event.stopPropagation();
    deleteRailConversation(conversation, onDeleted);
  });
  return button;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    buildRailDeleteButton,
    deleteRailConversation,
    RAIL_DELETE_TITLE,
    RAIL_DELETE_MESSAGE,
    RAIL_DELETE_CONFIRM,
    RAIL_DELETE_LABEL,
    RAIL_DELETE_FAILED_TITLE,
    RAIL_DELETE_FAILED_MESSAGE,
    RAIL_DELETE_UNKNOWN_TITLE,
    RAIL_DELETE_UNKNOWN_MESSAGE,
  };
}
