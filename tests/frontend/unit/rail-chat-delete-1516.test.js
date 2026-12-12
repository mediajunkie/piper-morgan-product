/**
 * Issue 1516 (with 2622): the nav rail's delete button asks first, in CXO's words, and
 * deletes only on a yes.
 *
 * LAYER: runtime DOM via jsdom, through the REAL served script
 * (web/static/js/rail-chat-delete.js), with Dialog.confirm, Dialog.alert and fetch replaced by
 * stand-ins. What it is NOT: a browser run against the live server, the real dialog's own
 * rendering (dialog.test.js covers Dialog), or nav.js's row builder (pinned at source in
 * tests/unit/templates/test_nav_rail_delete_1516.py).
 */

const path = require('path');

const {
  buildRailDeleteButton,
  deleteRailConversation,
  RAIL_DELETE_TITLE,
  RAIL_DELETE_MESSAGE,
  RAIL_DELETE_CONFIRM,
  RAIL_DELETE_FAILED_TITLE,
  RAIL_DELETE_FAILED_MESSAGE,
  RAIL_DELETE_UNKNOWN_TITLE,
  RAIL_DELETE_UNKNOWN_MESSAGE,
} = require(path.join(__dirname, '../../../web/static/js/rail-chat-delete.js'));

const CONV = { id: 'c-123', title: 'Quarterly plan <b>draft</b>' };

function response(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (body === undefined) throw new Error('not json');
      return body;
    },
  };
}

beforeEach(() => {
  document.body.innerHTML = '';
  localStorage.clear();
  window.history.replaceState({}, '', '/');
  global.Dialog = { confirm: jest.fn(), alert: jest.fn() };
  global.fetch = jest.fn();
});

test("the dialog's words are CXO's, word for word", () => {
  expect(RAIL_DELETE_TITLE + ' ' + RAIL_DELETE_MESSAGE).toBe(
    "Delete this conversation for good? Its messages are removed and can't be brought back. " +
      'Anything Piper made for you in it, such as a saved document, stays in your documents.'
  );
  expect(RAIL_DELETE_CONFIRM).toBe('Delete');
});

test('the button names the conversation for a screen reader and never renders its title as markup', () => {
  const button = buildRailDeleteButton(CONV, jest.fn());
  document.body.appendChild(button);
  expect(button.type).toBe('button');
  expect(button.getAttribute('aria-label')).toBe('Delete conversation: Quarterly plan <b>draft</b>');
  expect(button.querySelector('b')).toBeNull();
});

test('a no asks nothing of the server', async () => {
  Dialog.confirm.mockResolvedValue(false);
  const onDeleted = jest.fn();
  expect(await deleteRailConversation(CONV, onDeleted)).toBe('cancelled');
  expect(Dialog.confirm).toHaveBeenCalledWith({
    title: RAIL_DELETE_TITLE,
    message: RAIL_DELETE_MESSAGE,
    confirmText: RAIL_DELETE_CONFIRM,
  });
  expect(fetch).not.toHaveBeenCalled();
  expect(onDeleted).not.toHaveBeenCalled();
});

test('a yes sends one DELETE for that conversation and reports it gone', async () => {
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(200, { id: CONV.id, lifecycle_state: 'deleted' }));
  const onDeleted = jest.fn();
  expect(await deleteRailConversation(CONV, onDeleted)).toBe('deleted');
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch).toHaveBeenCalledWith('/api/v1/conversations/c-123', {
    method: 'DELETE',
    credentials: 'include',
  });
  expect(onDeleted).toHaveBeenCalledWith(false); // not the open conversation
  expect(Dialog.alert).not.toHaveBeenCalled();
});

test('deleting the open conversation forgets it, so the page cannot go on pointing at it', async () => {
  localStorage.setItem('piper_active_conversation_id', CONV.id);
  localStorage.setItem('piper_chat_session_id', 'another-session');
  localStorage.setItem('piper_chat_history', '[...]');
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(200, {}));
  const onDeleted = jest.fn();
  await deleteRailConversation(CONV, onDeleted);
  expect(onDeleted).toHaveBeenCalledWith(true);
  expect(localStorage.getItem('piper_active_conversation_id')).toBeNull();
  expect(localStorage.getItem('piper_chat_session_id')).toBe('another-session'); // not this one
  expect(localStorage.getItem('piper_chat_history')).toBeNull();
});

test('a conversation open by its URL counts as the open one', async () => {
  window.history.replaceState({}, '', '/?conversation=c-123');
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(200, {}));
  const onDeleted = jest.fn();
  await deleteRailConversation(CONV, onDeleted);
  expect(onDeleted).toHaveBeenCalledWith(true);
});

test('a 404 means it is already gone: the rail refreshes and nothing is reported as failed', async () => {
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(404, { detail: 'Conversation not found' }));
  const onDeleted = jest.fn();
  expect(await deleteRailConversation(CONV, onDeleted)).toBe('deleted');
  expect(onDeleted).toHaveBeenCalled();
  expect(Dialog.alert).not.toHaveBeenCalled();
});

test("the failure words are CXO's", () => {
  expect(RAIL_DELETE_FAILED_TITLE).toBe("That conversation wasn't deleted");
  expect(RAIL_DELETE_FAILED_MESSAGE).toBe('Nothing was removed. Try again in a moment.');
});

test('a server error says nothing was removed and leaves the rail alone', async () => {
  localStorage.setItem('piper_active_conversation_id', CONV.id);
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(500, { detail: 'Failed to delete conversation' }));
  const onDeleted = jest.fn();
  expect(await deleteRailConversation(CONV, onDeleted)).toBe('failed');
  expect(onDeleted).not.toHaveBeenCalled();
  expect(Dialog.alert).toHaveBeenCalledWith({
    title: RAIL_DELETE_FAILED_TITLE,
    message: RAIL_DELETE_FAILED_MESSAGE,
  });
  expect(localStorage.getItem('piper_active_conversation_id')).toBe(CONV.id); // still there
});

test('a 409 means two deletes raced and it is gone: the row goes and nothing is reported', async () => {
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(409, { detail: 'That conversation has already been deleted.' }));
  const onDeleted = jest.fn();
  expect(await deleteRailConversation(CONV, onDeleted)).toBe('deleted');
  expect(onDeleted).toHaveBeenCalled();
  expect(Dialog.alert).not.toHaveBeenCalled();
});

test("no reply does not claim nothing was removed: it says we couldn't tell", async () => {
  localStorage.setItem('piper_active_conversation_id', CONV.id);
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockRejectedValue(new Error('offline'));
  const onDeleted = jest.fn();
  expect(await deleteRailConversation(CONV, onDeleted)).toBe('unknown');
  expect(onDeleted).not.toHaveBeenCalled();
  expect(Dialog.alert).toHaveBeenCalledTimes(1);
  expect(Dialog.alert).toHaveBeenCalledWith({
    title: "We couldn't confirm the delete",
    message: "We couldn't tell whether it was deleted. Reload the page to check.",
  });
  expect(RAIL_DELETE_UNKNOWN_TITLE).toBe("We couldn't confirm the delete");
  expect(RAIL_DELETE_UNKNOWN_MESSAGE).toBe(
    "We couldn't tell whether it was deleted. Reload the page to check."
  );
  expect(localStorage.getItem('piper_active_conversation_id')).toBe(CONV.id); // not forgotten
});

test("deleting another conversation leaves the open chat's cached transcript alone", async () => {
  localStorage.setItem('piper_active_conversation_id', 'the-open-one');
  localStorage.setItem('piper_chat_history', '[open chat]');
  Dialog.confirm.mockResolvedValue(true);
  fetch.mockResolvedValue(response(200, {}));
  const onDeleted = jest.fn();
  await deleteRailConversation(CONV, onDeleted);
  expect(onDeleted).toHaveBeenCalledWith(false);
  expect(localStorage.getItem('piper_chat_history')).toBe('[open chat]');
  expect(localStorage.getItem('piper_active_conversation_id')).toBe('the-open-one');
});

test('clicking the button asks; it does not follow the row link', async () => {
  Dialog.confirm.mockResolvedValue(false);
  const row = document.createElement('div');
  const link = document.createElement('a');
  link.href = '/?conversation=c-123';
  const followed = jest.fn();
  row.addEventListener('click', followed);
  row.appendChild(link);
  const button = buildRailDeleteButton(CONV, jest.fn());
  row.appendChild(button);
  document.body.appendChild(row);
  button.click();
  await Promise.resolve();
  expect(Dialog.confirm).toHaveBeenCalledTimes(1);
  expect(followed).not.toHaveBeenCalled(); // the click stops at the button
});

test('without the dialog script nothing is deleted', async () => {
  delete global.Dialog;
  expect(await deleteRailConversation(CONV, jest.fn())).toBe('cancelled');
  expect(fetch).not.toHaveBeenCalled();
});
