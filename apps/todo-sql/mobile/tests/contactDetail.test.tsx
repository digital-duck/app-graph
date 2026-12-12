import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert, Linking } from 'react-native';

import * as api0 from '../src/contactsApi';
import { ApiError } from '../src/http';
import * as notesApi from '../src/notesApi';
import * as projectsApi from '../src/projectsApi';
import * as ptApi from '../src/projectTasksApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';
import * as teamApi from '../src/teamApi';

jest.mock('../src/storage');
jest.mock('../src/teamApi');
jest.mock('../src/projectTasksApi');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/contactsApi', () => ({ ...jest.requireActual('../src/contactsApi'), listContacts: jest.fn(), listContactTags: jest.fn(),
  getContact: jest.fn(), updateContact: jest.fn(), deleteContact: jest.fn() }));
jest.mock('../src/notesApi', () => ({ ...jest.requireActual('../src/notesApi'), getNote: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), getProject: jest.fn(), listProjectProgress: jest.fn() }));

const api = jest.mocked(api0);
const contact = (over: Partial<api0.Contact> = {}): api0.Contact => ({
  id: 5, owner_id: 1, project_id: null, project_name: null, kind: 'person', name: 'Ada Lovelace', organisation: 'Analytical Engines',
  job_title: 'Programmer', notes: 'Met at the fair', tags: ['vip', 'uk'],
  details: [{ kind: 'email', label: 'work', value: 'ada@x.io' }, { kind: 'phone', label: '', value: '+44 20 1234' },
    { kind: 'url', label: '', value: 'https://ada.io' }, { kind: 'address', label: 'home', value: '1 Main St' }],
  tasks: [], linked_notes: [], created_at: '', updated_at: '', can_edit: true, ...over });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  jest.mocked(teamApi.listMembers).mockResolvedValue([]);
  jest.mocked(teamApi.listMilestones).mockResolvedValue([]);
  api.listContactTags.mockResolvedValue([]);
  api.listContacts.mockResolvedValue({ total: 1, items: [contact()] });
  api.getContact.mockResolvedValue(contact());
});
const heading = (name: string) => screen.findByRole('header', { name });
// reached from the list, so Back has a history
const open = async () => {
  await renderRouter('./src/app', { initialUrl: '/contacts' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Ada Lovelace' }));
  await heading('Ada Lovelace');
};
const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, b) => b?.find((x) => x.text === label)?.onPress?.());

test('reads the whole contact with its details', async () => {
  await open();
  expect(screen.getByText('Kind: person')).toBeTruthy();
  expect(screen.getByText('Personal')).toBeTruthy();
  expect(screen.getByText('Analytical Engines')).toBeTruthy();
  expect(screen.getByText('Programmer')).toBeTruthy();
  expect(screen.getByText('Tags: vip, uk')).toBeTruthy();
  expect(screen.getByText('Met at the fair')).toBeTruthy();
  expect(screen.getByText('work: ada@x.io')).toBeTruthy();
  expect(screen.getByText('+44 20 1234')).toBeTruthy();
  expect(screen.getByText('home: 1 Main St')).toBeTruthy();
});

test('email, phone and url open their apps; an address is not a link', async () => {
  const spy = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
  await open();
  await fireEvent.press(screen.getByRole('link', { name: 'Open email ada@x.io' }));
  expect(spy).toHaveBeenLastCalledWith('mailto:ada@x.io');
  await fireEvent.press(screen.getByRole('link', { name: 'Open phone +44 20 1234' }));
  expect(spy).toHaveBeenLastCalledWith('tel:+44201234');
  await fireEvent.press(screen.getByRole('link', { name: 'Open url https://ada.io' }));
  expect(spy).toHaveBeenLastCalledWith('https://ada.io');
  expect(screen.queryByRole('link', { name: /Open address/ })).toBeNull();
});

test('linked tasks and notes are listed and open when tapped', async () => {
  api.getContact.mockResolvedValue(contact({ tasks: [{ id: 10, project_id: 4, title: 'Call Ada' }], linked_notes: [{ id: 7, title: 'Fair notes' }] }));
  jest.mocked(notesApi.getNote).mockResolvedValue({ id: 7, owner_id: 1, owner_email: 'o@x.io', project_id: null, project_name: null, kind: 'note',
    title: 'Fair notes', body: '', url: null, author: '', tags: [], created_at: '', updated_at: '', can_edit: true });
  jest.mocked(projectsApi.getProject).mockResolvedValue({ id: 4, name: 'Alpha', description: '', status: 'active', start_date: null, due_date: null,
    role: 'owner', task_count: 1, open_task_count: 1 });
  jest.mocked(ptApi.listProjectTasks).mockResolvedValue([]);
  await open();
  expect(screen.getByText('Linked tasks')).toBeTruthy();
  expect(screen.getByText('Linked notes')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Open note Fair notes' }));
  expect(await screen.findByRole('header', { name: 'Fair notes' })).toBeTruthy();
});

test('a tapped linked task opens the project task route', async () => {
  api.getContact.mockResolvedValue(contact({ tasks: [{ id: 10, project_id: 4, title: 'Call Ada' }] }));
  jest.mocked(projectsApi.getProject).mockResolvedValue({ id: 4, name: 'Alpha', description: '', status: 'active', start_date: null, due_date: null,
    role: 'owner', task_count: 1, open_task_count: 1 });
  jest.mocked(ptApi.getProjectTask).mockResolvedValue(null);
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Open task Call Ada' }));
  await waitFor(() => expect(ptApi.getProjectTask).toHaveBeenCalledWith(4, 10));
});

test('without linked items there are no such headings', async () => {
  await open();
  expect(screen.queryByText('Linked tasks')).toBeNull();
  expect(screen.queryByText('Linked notes')).toBeNull();
});

test('Back returns to the list', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  await heading('Contacts');
});

test('no Edit or Delete contact when the server says the user cannot edit', async () => {
  api.getContact.mockResolvedValue(contact({ can_edit: false, project_id: 4, project_name: 'Alpha' }));
  await open();
  expect(screen.getByText('Alpha')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Delete contact' })).toBeNull();
});

test('a missing contact says so', async () => {
  api.getContact.mockRejectedValue(new ApiError('GET failed', 'Contact not found', 404));
  await renderRouter('./src/app', { initialUrl: '/contact/9' });
  expect(await screen.findByText('Contact not found.')).toBeTruthy();
});

test('Edit shows the fields and the details; Cancel returns to reading and sends nothing', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await heading('Edit contact');
  expect(screen.getByLabelText('Name').props.value).toBe('Ada Lovelace');
  expect(screen.getByLabelText('Tags').props.value).toBe('vip, uk');
  expect(screen.getByLabelText('Detail 2 value').props.value).toBe('+44 20 1234');
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await heading('Ada Lovelace');
  expect(api.updateContact).not.toHaveBeenCalled();
});

test('Save sends only what changed and shows the saved contact', async () => {
  api.updateContact.mockResolvedValue(contact({ name: 'Ada King', tags: ['vip'] }));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Name'), ' Ada King ');
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'vip, ,');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(api.updateContact).toHaveBeenCalledWith(5, { name: 'Ada King', tags: ['vip'] }));
  await heading('Ada King');
  expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
});

test('a changed detail sends the whole list, blank rows dropped', async () => {
  api.updateContact.mockResolvedValue(contact());
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Detail 2 value'), ' 999 ');
  await fireEvent.press(screen.getByRole('button', { name: 'Add detail' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(api.updateContact).toHaveBeenCalledWith(5, { details: [
    { kind: 'email', label: 'work', value: 'ada@x.io' }, { kind: 'phone', label: '', value: '999' },
    { kind: 'url', label: '', value: 'https://ada.io' }, { kind: 'address', label: 'home', value: '1 Main St' }] }));
});

test('removing a detail sends the shorter list', async () => {
  api.updateContact.mockResolvedValue(contact());
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Remove detail 4' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(api.updateContact).toHaveBeenCalledWith(5, { details: [
    { kind: 'email', label: 'work', value: 'ada@x.io' }, { kind: 'phone', label: '', value: '+44 20 1234' },
    { kind: 'url', label: '', value: 'https://ada.io' }] }));
});

test('Save with nothing changed sends nothing and returns to reading', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await heading('Ada Lovelace');
  expect(api.updateContact).not.toHaveBeenCalled();
});

test('a blank name sends nothing', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Name'), '   ');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('A name is needed.')).toBeTruthy();
  expect(api.updateContact).not.toHaveBeenCalled();
});

test('a 403 on Save shows its message and reloads the contact', async () => {
  api.updateContact.mockRejectedValue(new ApiError('PATCH failed', 'Only its author or a project manager may change this contact', 403));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Name'), 'X');
  api.getContact.mockClear();
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('Only its author or a project manager may change this contact')).toBeTruthy();
  await waitFor(() => expect(api.getContact).toHaveBeenCalled());
});

test('another failure shows the detail and keeps what was typed', async () => {
  api.updateContact.mockRejectedValue(new ApiError('PATCH failed', 'not an email address', 422));
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
  await fireEvent.changeText(screen.getByLabelText('Detail 1 value'), 'nope');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('not an email address')).toBeTruthy();
  expect(screen.getByLabelText('Detail 1 value').props.value).toBe('nope');
});

test('Delete contact asks, then deletes and goes back to the list', async () => {
  api.deleteContact.mockResolvedValue(undefined);
  const spy = confirm('Delete');
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete contact' }));
  expect(spy).toHaveBeenCalledWith('Delete contact', 'Delete "Ada Lovelace"?', expect.any(Array));
  await waitFor(() => expect(api.deleteContact).toHaveBeenCalledWith(5));
  await heading('Contacts');
});

test('Cancel in the confirmation deletes nothing', async () => {
  confirm('Cancel');
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete contact' }));
  expect(api.deleteContact).not.toHaveBeenCalled();
});

test('a 404 on delete also goes back', async () => {
  api.deleteContact.mockRejectedValue(new ApiError('DELETE failed', 'Contact not found', 404));
  confirm('Delete');
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete contact' }));
  await heading('Contacts');
});
