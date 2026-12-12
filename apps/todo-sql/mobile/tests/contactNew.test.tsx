import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import * as api0 from '../src/contactsApi';
import { ApiError } from '../src/http';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/contactsApi', () => ({ ...jest.requireActual('../src/contactsApi'), listContacts: jest.fn(), listContactTags: jest.fn(), createContact: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const api = jest.mocked(api0);
const project = (id: number, name: string, role: projectsApi.Role): projectsApi.Project => ({
  id, name, description: '', status: 'active', start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([project(4, 'Alpha', 'member'), project(5, 'Beta', 'viewer'), project(6, 'Gamma', 'manager')]);
  api.listContactTags.mockResolvedValue([]);
  api.listContacts.mockResolvedValue({ total: 0, items: [] });
  api.createContact.mockResolvedValue({ id: 9 } as api0.Contact);
});
const openNew = async () => {
  await renderRouter('./src/app', { initialUrl: '/contacts' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Add contact' }));
  await screen.findByRole('header', { name: 'New contact' });
};
const create = () => fireEvent.press(screen.getByRole('button', { name: 'Create contact' }));

test('starts as an empty personal person with no details', async () => {
  await openNew();
  expect(screen.getByLabelText('Name').props.value).toBe('');
  expect(screen.getByRole('radio', { name: 'Kind person', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Where: Personal', selected: true })).toBeTruthy();
  expect(screen.queryByLabelText('Detail 1 value')).toBeNull();
});

test('offers only the projects where the user may write', async () => {
  await openNew();
  expect(screen.getByRole('radio', { name: 'Where: Alpha' })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Where: Gamma' })).toBeTruthy();
  expect(screen.queryByRole('radio', { name: 'Where: Beta' })).toBeNull();
});

test('creates a personal person with a phone and goes back to the list', async () => {
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), '  Ada ');
  await fireEvent.changeText(screen.getByLabelText('Job title'), ' Programmer ');
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'a, , b');
  await fireEvent.press(screen.getByRole('button', { name: 'Add detail' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Detail 1 kind phone' }));
  await fireEvent.changeText(screen.getByLabelText('Detail 1 label'), ' mobile ');
  await fireEvent.changeText(screen.getByLabelText('Detail 1 value'), ' 123 ');
  await create();
  await waitFor(() => expect(api.createContact).toHaveBeenCalledWith({
    name: 'Ada', kind: 'person', organisation: '', job_title: 'Programmer', notes: '', details: [{ kind: 'phone', label: 'mobile', value: '123' }],
    tags: ['a', 'b'], project_id: null }));
  await screen.findByRole('header', { name: 'Contacts' });
});

test('detail rows with a blank value are dropped', async () => {
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), 'Ada');
  await fireEvent.press(screen.getByRole('button', { name: 'Add detail' }));
  await create();
  await waitFor(() => expect(api.createContact).toHaveBeenCalledWith(expect.objectContaining({ details: [] })));
});

test('a contact for a project sends its id', async () => {
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), 'Acme');
  await fireEvent.press(screen.getByRole('radio', { name: 'Kind organisation' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Where: Gamma' }));
  await create();
  await waitFor(() => expect(api.createContact).toHaveBeenCalledWith(expect.objectContaining({ kind: 'organisation', project_id: 6 })));
});

test('a blank name sends nothing', async () => {
  await openNew();
  await create();
  expect(await screen.findByText('A name is needed.')).toBeTruthy();
  expect(api.createContact).not.toHaveBeenCalled();
});

test('a rejected contact shows the server message and keeps what was typed', async () => {
  api.createContact.mockRejectedValue(new ApiError('POST failed', 'not an email address', 422));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), 'Kept');
  await create();
  expect(await screen.findByText('not an email address')).toBeTruthy();
  expect(screen.getByLabelText('Name').props.value).toBe('Kept');
});

test('an unreachable server shows the full message', async () => {
  api.createContact.mockRejectedValue(new Error('POST http://h:8000/contacts failed: Network request failed'));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), 'x');
  await create();
  expect(await screen.findByText(/POST http:\/\/h:8000\/contacts failed/)).toBeTruthy();
});

test('Cancel goes back and sends nothing', async () => {
  await openNew();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await screen.findByRole('header', { name: 'Contacts' });
  expect(api.createContact).not.toHaveBeenCalled();
});
