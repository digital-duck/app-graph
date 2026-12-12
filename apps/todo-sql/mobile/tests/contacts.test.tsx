import { fireEvent, screen, waitFor, within } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import * as api0 from '../src/contactsApi';
import { ApiError } from '../src/http';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/contactsApi', () => ({ ...jest.requireActual('../src/contactsApi'), listContacts: jest.fn(), listContactTags: jest.fn(), getContact: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const api = jest.mocked(api0);
const contact = (id: number, over: Partial<api0.Contact> = {}): api0.Contact => ({
  id, owner_id: 1, project_id: null, project_name: null, kind: 'person', name: `Contact ${id}`, organisation: '', job_title: '', notes: '',
  details: [], tags: [], tasks: [], linked_notes: [], created_at: '', updated_at: '', can_edit: true, ...over });
const project = (id: number, name: string): projectsApi.Project => ({
  id, name, description: '', status: 'active', start_date: null, due_date: null, role: 'owner', task_count: 0, open_task_count: 0 });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([project(4, 'Alpha')]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  api.listContactTags.mockResolvedValue(['vip', 'uk']);
  api.listContacts.mockResolvedValue({ total: 2, items: [contact(1), contact(2, { project_id: 4, project_name: 'Alpha', tags: ['vip'] })] });
});
const open = async () => {
  await renderRouter('./src/app', { initialUrl: '/contacts' });
  await screen.findByRole('header', { name: 'Contacts' });
};
const lastQuery = () => api.listContacts.mock.calls.at(-1)?.[0];

test('lists the contacts with the total, kind and scope', async () => {
  await open();
  expect(await screen.findByText('Contact 1')).toBeTruthy();
  expect(screen.getByText('Contact 2')).toBeTruthy();
  expect(screen.getByText('Contacts: 2')).toBeTruthy();
  expect(within(screen.getByTestId('contact-list')).getByText('Personal')).toBeTruthy();
  expect(lastQuery()).toMatchObject({ limit: 20, offset: 0 });
});

test('with no contacts it says so and offers Add contact', async () => {
  api.listContacts.mockResolvedValue({ total: 0, items: [] });
  await open();
  expect(await screen.findByText('No contacts yet.')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Add contact' })).toBeTruthy();
});

test('search asks again from the first page with q', async () => {
  await open();
  await fireEvent.changeText(screen.getByLabelText('Search contacts'), 'ada');
  await waitFor(() => expect(lastQuery()).toMatchObject({ q: 'ada', offset: 0 }));
});

test('kind filter, tag filter and scope filter send their query', async () => {
  await open();
  expect(screen.getByRole('radio', { name: 'Kind: all', selected: true })).toBeTruthy();
  await fireEvent.press(screen.getByRole('radio', { name: 'Kind: organisation' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ kind: 'organisation' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Tag: vip' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ tag: 'vip' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Scope: Personal' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ personal: true }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Scope: Alpha' }));
  await waitFor(() => expect(lastQuery()).toMatchObject({ project_id: 4 }));
  expect(lastQuery()?.personal).toBeFalsy();
});

test('a filter with no result says Nothing matches.', async () => {
  await open();
  api.listContacts.mockResolvedValue({ total: 0, items: [] });
  await fireEvent.press(screen.getByRole('radio', { name: 'Kind: organisation' }));
  expect(await screen.findByText('Nothing matches.')).toBeTruthy();
});

test('Load more appends the next page while fewer contacts than the total are shown', async () => {
  api.listContacts.mockResolvedValueOnce({ total: 3, items: [contact(1), contact(2)] });
  await open();
  api.listContacts.mockResolvedValueOnce({ total: 3, items: [contact(3)] });
  await fireEvent.press(await screen.findByRole('button', { name: 'Load more' }));
  expect(await screen.findByText('Contact 3')).toBeTruthy();
  expect(lastQuery()).toMatchObject({ offset: 2 });
  expect(screen.queryByRole('button', { name: 'Load more' })).toBeNull();
});

test('no Load more when everything is shown', async () => {
  await open();
  await screen.findByText('Contact 1');
  expect(screen.queryByRole('button', { name: 'Load more' })).toBeNull();
});

test('a failed list shows the full message', async () => {
  api.listContacts.mockRejectedValue(new Error('GET http://h:8000/contacts failed: Network request failed'));
  await open();
  expect(await screen.findByText(/GET http:\/\/h:8000\/contacts failed/)).toBeTruthy();
});

test('a failed tag list is ignored', async () => {
  api.listContactTags.mockRejectedValue(new ApiError('x', 'x', 500));
  await open();
  expect(await screen.findByText('Contact 1')).toBeTruthy();
  expect(screen.queryByRole('radio', { name: 'Tag: vip' })).toBeNull();
});

test('opening a contact goes to the contact screen, Add contact to the new screen', async () => {
  api.getContact.mockResolvedValue(contact(1));
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Contact 1' }));
  expect(await screen.findByRole('header', { name: 'Contact 1' })).toBeTruthy();
});

test('Add contact opens the New contact screen', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Add contact' }));
  expect(await screen.findByRole('header', { name: 'New contact' })).toBeTruthy();
});
