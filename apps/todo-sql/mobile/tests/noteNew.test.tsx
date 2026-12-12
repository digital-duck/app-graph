import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import { ApiError } from '../src/http';
import * as notesApi from '../src/notesApi';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/notesApi', () => ({ ...jest.requireActual('../src/notesApi'), listNotes: jest.fn(), listNoteTags: jest.fn(), createNote: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const api = jest.mocked(notesApi);
const project = (id: number, name: string, role: projectsApi.Role): projectsApi.Project => ({
  id, name, description: '', status: 'active', start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });
const saved = { id: 9 } as notesApi.Note;

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([project(4, 'Alpha', 'member'), project(5, 'Beta', 'viewer'), project(6, 'Gamma', 'manager')]);
  api.listNoteTags.mockResolvedValue([]);
  api.listNotes.mockResolvedValue({ total: 0, items: [] });
  api.createNote.mockResolvedValue(saved);
});
const openNew = async () => {
  await renderRouter('./src/app', { initialUrl: '/notes' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Add note' }));
  await screen.findByRole('header', { name: 'New note' });
};
const create = () => fireEvent.press(screen.getByRole('button', { name: 'Create note' }));

test('starts as an empty personal note', async () => {
  await openNew();
  expect(screen.getByLabelText('Title').props.value).toBe('');
  expect(screen.getByRole('radio', { name: 'Kind note', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Where: Personal', selected: true })).toBeTruthy();
});

test('offers only the projects where the user may write', async () => {
  await openNew();
  expect(screen.getByRole('radio', { name: 'Where: Alpha' })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Where: Gamma' })).toBeTruthy();
  expect(screen.queryByRole('radio', { name: 'Where: Beta' })).toBeNull();
});

test('creates a personal note and goes back to the list', async () => {
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), '  Idea ');
  await fireEvent.press(screen.getByRole('radio', { name: 'Kind link' }));
  await fireEvent.changeText(screen.getByLabelText('Url'), 'https://x.io');
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'a, , b');
  await create();
  await waitFor(() => expect(api.createNote).toHaveBeenCalledWith({
    title: 'Idea', kind: 'link', body: '', url: 'https://x.io', author: '', tags: ['a', 'b'], project_id: null }));
  await screen.findByRole('header', { name: 'Notes' });
});

test('a note for a project sends its id; a blank url is null', async () => {
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Minutes');
  await fireEvent.press(screen.getByRole('radio', { name: 'Where: Gamma' }));
  await create();
  await waitFor(() => expect(api.createNote).toHaveBeenCalledWith(expect.objectContaining({ project_id: 6, url: null })));
});

test('a blank title sends nothing', async () => {
  await openNew();
  await create();
  expect(await screen.findByText('A title is needed.')).toBeTruthy();
  expect(api.createNote).not.toHaveBeenCalled();
});

test('a rejected note shows the server message and keeps what was typed', async () => {
  api.createNote.mockRejectedValue(new ApiError('POST failed', 'must be an http or https address', 422));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Kept');
  await create();
  expect(await screen.findByText('must be an http or https address')).toBeTruthy();
  expect(screen.getByLabelText('Title').props.value).toBe('Kept');
});

test('an unreachable server shows the full message', async () => {
  api.createNote.mockRejectedValue(new Error('POST http://h:8000/notes failed: Network request failed'));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'x');
  await create();
  expect(await screen.findByText(/POST http:\/\/h:8000\/notes failed/)).toBeTruthy();
});

test('Cancel goes back and sends nothing', async () => {
  await openNew();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await screen.findByRole('header', { name: 'Notes' });
  expect(api.createNote).not.toHaveBeenCalled();
});
