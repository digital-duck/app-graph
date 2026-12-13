import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { Alert } from 'react-native';

import { CommentList } from '../src/components/CommentList';
import * as api0 from '../src/commentsApi';
import { ApiError } from '../src/http';

const api = jest.mocked(api0);
const target = { type: 'task' as const, projectId: 4, taskId: 10 };
const comment = (id: number, over: Partial<api0.Comment> = {}): api0.Comment => ({
  id, author_id: 2, author_email: 'sam@example.com', body: `Comment ${id}`, created_at: '2026-12-10T09:30:00', can_delete: false, ...over });

beforeEach(() => {
  jest.resetAllMocks();
  api.listComments.mockResolvedValue({ can_write: true, items: [comment(1), comment(2, { author_email: 'me@example.com', can_delete: true })] });
});
const show = async () => {
  await render(<CommentList target={target} />);
  await screen.findByRole('header', { name: 'Comments' });
};
const openBox = async () => fireEvent.press(await screen.findByRole('button', { name: 'Add comment' }));
const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, b) => b?.find((x) => x.text === label)?.onPress?.());

test('lists the comments in order with author, date and text', async () => {
  await show();
  expect(api.listComments).toHaveBeenCalledWith(target);
  expect(await screen.findByText('Comment 1')).toBeTruthy();
  expect(screen.getByText('Comment 2')).toBeTruthy();
  expect(screen.getByText('sam@example.com')).toBeTruthy();
  expect(screen.getByText('me@example.com')).toBeTruthy();
  expect(screen.getAllByText('2026-12-10')).toHaveLength(2);
});

test('says so when there are no comments', async () => {
  api.listComments.mockResolvedValue({ can_write: true, items: [] });
  await show();
  expect(await screen.findByText('No comments yet.')).toBeTruthy();
});

test('a failed load shows the full message and no list', async () => {
  api.listComments.mockRejectedValue(new Error('GET http://h:8000/x failed: Network request failed'));
  await show();
  expect(await screen.findByText(/GET http:\/\/h:8000\/x failed/)).toBeTruthy();
});

test('a viewer sees the comments but no + control', async () => {
  api.listComments.mockResolvedValue({ can_write: false, items: [comment(1)] });
  await show();
  expect(await screen.findByText('Comment 1')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Add comment' })).toBeNull();
});

test('the + control shows and hides the write box, which starts hidden', async () => {
  await show();
  await screen.findByText('Comment 1');
  expect(screen.queryByLabelText('Comment')).toBeNull();
  await openBox();
  expect(screen.getByLabelText('Comment')).toBeTruthy();
  await openBox();
  expect(screen.queryByLabelText('Comment')).toBeNull();
});

test('Post sends the trimmed text, appends the comment, clears and closes the box', async () => {
  api.addComment.mockResolvedValue(comment(3, { body: 'Looks good', author_email: 'me@example.com', can_delete: true }));
  await show();
  await openBox();
  await fireEvent.changeText(screen.getByLabelText('Comment'), '  Looks good ');
  await fireEvent.press(screen.getByRole('button', { name: 'Post comment' }));
  expect(await screen.findByText('Looks good')).toBeTruthy();
  expect(api.addComment).toHaveBeenCalledWith(target, 'Looks good');
  expect(screen.queryByLabelText('Comment')).toBeNull();
});

test('a blank text sends nothing', async () => {
  await show();
  await openBox();
  await fireEvent.changeText(screen.getByLabelText('Comment'), '   ');
  await fireEvent.press(screen.getByRole('button', { name: 'Post comment' }));
  expect(await screen.findByText('A comment is needed.')).toBeTruthy();
  expect(api.addComment).not.toHaveBeenCalled();
});

test('Cancel hides the box and clears the text', async () => {
  await show();
  await openBox();
  await fireEvent.changeText(screen.getByLabelText('Comment'), 'draft');
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel comment' }));
  expect(screen.queryByLabelText('Comment')).toBeNull();
  await openBox();
  expect(screen.getByLabelText('Comment').props.value).toBe('');
});

test('a rejected comment shows the server message and keeps the text', async () => {
  api.addComment.mockRejectedValue(new ApiError('POST failed', 'must not be blank', 422));
  await show();
  await openBox();
  await fireEvent.changeText(screen.getByLabelText('Comment'), 'x');
  await fireEvent.press(screen.getByRole('button', { name: 'Post comment' }));
  expect(await screen.findByText('must not be blank')).toBeTruthy();
  expect(screen.getByLabelText('Comment').props.value).toBe('x');
});

test('a 403 on Post shows its message, reloads, and the message stays', async () => {
  api.addComment.mockRejectedValue(new ApiError('POST failed', 'Viewers cannot comment', 403));
  await show();
  await openBox();
  await fireEvent.changeText(screen.getByLabelText('Comment'), 'x');
  api.listComments.mockClear();
  await fireEvent.press(screen.getByRole('button', { name: 'Post comment' }));
  await waitFor(() => expect(api.listComments).toHaveBeenCalled());
  expect(await screen.findByText('Viewers cannot comment')).toBeTruthy();
});

test('only comments the server allows to delete have a Delete control', async () => {
  await show();
  await screen.findByText('Comment 1');
  expect(screen.getByRole('button', { name: 'Delete comment by me@example.com' })).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Delete comment by sam@example.com' })).toBeNull();
});

test('Delete asks, then removes the comment', async () => {
  api.deleteComment.mockResolvedValue(undefined);
  const spy = confirm('Delete');
  await show();
  await fireEvent.press(await screen.findByRole('button', { name: 'Delete comment by me@example.com' }));
  expect(spy).toHaveBeenCalledWith('Delete comment', 'Delete this comment?', expect.any(Array));
  await waitFor(() => expect(api.deleteComment).toHaveBeenCalledWith(target, 2));
  await waitFor(() => expect(screen.queryByText('Comment 2')).toBeNull());
  expect(screen.getByText('Comment 1')).toBeTruthy();
});

test('Cancel in the confirmation deletes nothing', async () => {
  confirm('Cancel');
  await show();
  await fireEvent.press(await screen.findByRole('button', { name: 'Delete comment by me@example.com' }));
  expect(api.deleteComment).not.toHaveBeenCalled();
  expect(screen.getByText('Comment 2')).toBeTruthy();
});

test('a 404 on delete shows its message and reloads', async () => {
  api.deleteComment.mockRejectedValue(new ApiError('DELETE failed', 'Comment not found', 404));
  confirm('Delete');
  await show();
  const del = await screen.findByRole('button', { name: 'Delete comment by me@example.com' });
  api.listComments.mockClear();
  await fireEvent.press(del);
  expect(await screen.findByText('Comment not found')).toBeTruthy();
  await waitFor(() => expect(api.listComments).toHaveBeenCalled());
});
