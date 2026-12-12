import { fireEvent, screen, waitFor, within } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import { ApiError } from '../src/http';
import * as notesApi from '../src/notesApi';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/notesApi', () => ({ ...jest.requireActual('../src/notesApi'), listNotes: jest.fn(), listNoteTags: jest.fn(), getNote: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const api = jest.mocked(notesApi);
const note = (id: number, over: Partial<notesApi.Note> = {}): notesApi.Note => ({
  id, owner_id: 1, owner_email: 'o@example.com', project_id: null, project_name: null, kind: 'note', title: `Note ${id}`, body: '',
  url: null, author: '', tags: [], created_at: '', updated_at: '', can_edit: true, ...over });
const project = (id: number, name: string, role: projectsApi.Role = 'owner'): projectsApi.Project => ({
  id, name, description: '', status: 'active', start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([project(4, 'Alpha')]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  api.listNoteTags.mockResolvedValue(['ideas', 'rust']);
  api.listNotes.mockResolvedValue({ total: 2, items: [note(1), note(2, { project_id: 4, project_name: 'Alpha', tags: ['rust'] })] });
});
const open = async () => {
  await renderRouter('./src/app', { initialUrl: '/notes' });
  await screen.findByRole('header', { name: 'Notes' });
};
const lastQuery = () => api.listNotes.mock.calls.at(-1)?.[0];

test('lists the notes with the total, kind and scope', async () => {
  await open();
  expect(await screen.findByText('Note 1')).toBeTruthy();
  expect(screen.getByText('Note 2')).toBeTruthy();
  expect(screen.getByText('Notes: 2')).toBeTruthy();
  expect(within(screen.getByTestId('note-list')).getByText('Personal')).toBeTruthy();
  expect(lastQuery()).toMatchObject({ limit: 20, offset: 0 });
});

test('with no notes it says so and offers Add note', async () => {
  api.listNotes.mockResolvedValue({ total: 0, items: [] });
  await open();
  expect(await screen.findByText('No notes yet.')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Add note' })).toBeTruthy();
});

test('search asks again from the first page with q', async () => {
  await open();
  await fireEvent.changeText(screen.getByLabelText('Search notes'), 'rust');
  await waitFor(() => expect(lastQuery()).toMatchObject({ q: 'rust', offset: 0 }));
});

test('kind filter, tag filter and scope filter send their query', async () => {
  await open();
  expect(screen.getByRole('radio', { name: 'Kind: all', selected: true })).toBeTruthy();
  await fireEvent.press(screen.getByRole('radio', { name: 'Kind: book' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ kind: 'book' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Tag: rust' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ tag: 'rust' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Scope: Personal' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ personal: true }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Scope: Alpha' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ project_id: 4 }));
  expect(lastQuery()?.personal).toBeFalsy();
});

test('a filter with no result says Nothing matches.', async () => {
  await open();
  api.listNotes.mockResolvedValue({ total: 0, items: [] });
  await fireEvent.press(screen.getByRole('radio', { name: 'Kind: video' }));
  expect(await screen.findByText('Nothing matches.')).toBeTruthy();
});

test('Load more appends the next page while fewer notes than the total are shown', async () => {
  api.listNotes.mockResolvedValueOnce({ total: 3, items: [note(1), note(2)] });
  await open();
  api.listNotes.mockResolvedValueOnce({ total: 3, items: [note(3)] });
  await fireEvent.press(await screen.findByRole('button', { name: 'Load more' }));
  expect(await screen.findByText('Note 3')).toBeTruthy();
  expect(lastQuery()).toMatchObject({ offset: 2 });
  expect(screen.getByText('Note 1')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Load more' })).toBeNull();
});

test('no Load more when everything is shown', async () => {
  await open();
  await screen.findByText('Note 1');
  expect(screen.queryByRole('button', { name: 'Load more' })).toBeNull();
});

test('a failed list shows the full message', async () => {
  api.listNotes.mockRejectedValue(new Error('GET http://h:8000/notes failed: Network request failed'));
  await open();
  expect(await screen.findByText(/GET http:\/\/h:8000\/notes failed/)).toBeTruthy();
});

test('a failed tag list is ignored', async () => {
  api.listNoteTags.mockRejectedValue(new ApiError('x', 'x', 500));
  await open();
  expect(await screen.findByText('Note 1')).toBeTruthy();
  expect(screen.queryByRole('radio', { name: 'Tag: rust' })).toBeNull();
});

test('opening a note goes to the note screen, Add note to the new screen', async () => {
  api.getNote.mockResolvedValue(note(1));
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Note 1' }));
  expect(await screen.findByRole('header', { name: 'Note 1' })).toBeTruthy();
});

test('Add note opens the New note screen', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Add note' }));
  expect(await screen.findByRole('header', { name: 'New note' })).toBeTruthy();
});
