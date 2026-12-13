import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert, Linking } from 'react-native';

import { ApiError } from '../src/http';
import * as commentsApi from '../src/commentsApi';
import * as linksApi from '../src/linksApi';
import * as notesApi from '../src/notesApi';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/notesApi', () => ({ ...jest.requireActual('../src/notesApi'), listNotes: jest.fn(), listNoteTags: jest.fn(),
  getNote: jest.fn(), updateNote: jest.fn(), deleteNote: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const api = jest.mocked(notesApi);
const note = (over: Partial<notesApi.Note> = {}): notesApi.Note => ({
  id: 5, owner_id: 1, owner_email: 'o@example.com', project_id: null, project_name: null, kind: 'article', title: 'Rust ownership',
  body: 'Borrow checker notes', url: 'https://example.com/rust', author: 'Ferris', tags: ['rust', 'mem'],
  created_at: '', updated_at: '', can_edit: true, ...over });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(linksApi.listLinks).mockResolvedValue({ can_link: false, items: [], candidates: [] });
  jest.mocked(commentsApi.listComments).mockResolvedValue({ can_write: false, items: [] });
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  api.listNoteTags.mockResolvedValue([]);
  api.listNotes.mockResolvedValue({ total: 1, items: [note()] });
  api.getNote.mockResolvedValue(note());
});
const heading = (name: string) => screen.findByRole('header', { name });
// reached from the list, so Back has a history
const open = async () => {
  await renderRouter('./src/app', { initialUrl: '/notes' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Rust ownership' }));
  await heading('Rust ownership');
};
const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, b) => b?.find((x) => x.text === label)?.onPress?.());

test('reads the whole note', async () => {
  await open();
  expect(screen.getByText('Kind: article')).toBeTruthy();
  expect(screen.getByText('Personal')).toBeTruthy();
  expect(screen.getByText('By Ferris')).toBeTruthy();
  expect(screen.getByText('Tags: rust, mem')).toBeTruthy();
  expect(screen.getByText('Borrow checker notes')).toBeTruthy();
});

test('shows the note\'s comments below its content, not while editing', async () => {
  jest.mocked(commentsApi.listComments).mockResolvedValue({ can_write: true,
    items: [{ id: 1, author_id: 2, author_email: 'sam@example.com', body: 'Nice find', created_at: '2026-12-10T09:00:00', can_delete: false }] });
  await open();
  expect(await screen.findByRole('header', { name: 'Comments' })).toBeTruthy();
  expect(await screen.findByText('Nice find')).toBeTruthy();
  expect(commentsApi.listComments).toHaveBeenCalledWith({ type: 'note', noteId: 5 });
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await heading('Edit note');
  expect(screen.queryByRole('header', { name: 'Comments' })).toBeNull();
});

test('shows the note\'s linked contacts, not while editing', async () => {
  jest.mocked(linksApi.listLinks).mockResolvedValue({ can_link: true, candidates: [],
    items: [{ id: 1, name: 'Ada', kind: 'person', organisation: '', email: null, phone: null }] });
  await open();
  expect(await screen.findByRole('button', { name: 'Open contact Ada' })).toBeTruthy();
  expect(linksApi.listLinks).toHaveBeenCalledWith({ type: 'note', noteId: 5 });
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await heading('Edit note');
  expect(screen.queryByRole('button', { name: 'Open contact Ada' })).toBeNull();
});

test('tapping the url opens it in the browser', async () => {
  const spy = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
  await open();
  await fireEvent.press(screen.getByRole('link', { name: 'Open link' }));
  expect(spy).toHaveBeenCalledWith('https://example.com/rust');
});

test('a note without a url has no link', async () => {
  api.getNote.mockResolvedValue(note({ url: null }));
  await open();
  expect(screen.queryByRole('link', { name: 'Open link' })).toBeNull();
});

test('Back returns to the list', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  await heading('Notes');
});

test('no Edit or Delete note when the server says the user cannot edit', async () => {
  api.getNote.mockResolvedValue(note({ can_edit: false, project_id: 4, project_name: 'Alpha' }));
  await open();
  expect(screen.getByText('Alpha')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Delete note' })).toBeNull();
});

test('a missing note says so', async () => {
  api.getNote.mockRejectedValue(new ApiError('GET failed', 'Note not found', 404));
  await renderRouter('./src/app', { initialUrl: '/note/9' });
  expect(await screen.findByText('Note not found.')).toBeTruthy();
});

test('Edit shows the fields; Cancel returns to reading and sends nothing', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await heading('Edit note');
  expect(screen.getByLabelText('Title').props.value).toBe('Rust ownership');
  expect(screen.getByLabelText('Tags').props.value).toBe('rust, mem');
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await heading('Rust ownership');
  expect(api.updateNote).not.toHaveBeenCalled();
});

test('Save sends only what changed and shows the saved note', async () => {
  api.updateNote.mockResolvedValue(note({ title: 'Ownership', tags: ['rust'] }));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Title'), ' Ownership ');
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'rust, ,');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(api.updateNote).toHaveBeenCalledWith(5, { title: 'Ownership', tags: ['rust'] }));
  await heading('Ownership');
  expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
});

test('clearing the url sends null', async () => {
  api.updateNote.mockResolvedValue(note({ url: null }));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Url'), '  ');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(api.updateNote).toHaveBeenCalledWith(5, { url: null }));
});

test('Save with nothing changed sends nothing and returns to reading', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await heading('Rust ownership');
  expect(api.updateNote).not.toHaveBeenCalled();
});

test('a blank title sends nothing', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Title'), '   ');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('A title is needed.')).toBeTruthy();
  expect(api.updateNote).not.toHaveBeenCalled();
});

test('a 403 on Save shows its message and reloads the note', async () => {
  api.updateNote.mockRejectedValue(new ApiError('PATCH failed', 'Only its author or a project manager may change this note', 403));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Title'), 'X');
  api.getNote.mockClear();
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('Only its author or a project manager may change this note')).toBeTruthy();
  await waitFor(() => expect(api.getNote).toHaveBeenCalled());
});

test('another failure shows the detail and keeps what was typed', async () => {
  api.updateNote.mockRejectedValue(new ApiError('PATCH failed', 'must be an http or https address', 422));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Url'), 'ftp://x');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('must be an http or https address')).toBeTruthy();
  expect(screen.getByLabelText('Url').props.value).toBe('ftp://x');
});

test('Delete note asks, then deletes and goes back to the list', async () => {
  api.deleteNote.mockResolvedValue(undefined);
  const spy = confirm('Delete');
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete note' }));
  expect(spy).toHaveBeenCalledWith('Delete note', 'Delete "Rust ownership"?', expect.any(Array));
  await waitFor(() => expect(api.deleteNote).toHaveBeenCalledWith(5));
  await heading('Notes');
});

test('Cancel in the confirmation deletes nothing', async () => {
  confirm('Cancel');
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete note' }));
  expect(api.deleteNote).not.toHaveBeenCalled();
});

test('a 404 on delete also goes back', async () => {
  api.deleteNote.mockRejectedValue(new ApiError('DELETE failed', 'Note not found', 404));
  confirm('Delete');
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete note' }));
  await heading('Notes');
});
