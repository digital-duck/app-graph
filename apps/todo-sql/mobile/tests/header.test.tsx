import { fireEvent, screen } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import * as authApi from '../src/authApi';
import * as contactsApi from '../src/contactsApi';
import * as notesApi from '../src/notesApi';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/notesApi', () => ({ ...jest.requireActual('../src/notesApi'), listNotes: jest.fn(), listNoteTags: jest.fn() }));
jest.mock('../src/contactsApi', () => ({ ...jest.requireActual('../src/contactsApi'), listContacts: jest.fn(), listContactTags: jest.fn() }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const getMe = jest.mocked(authApi.getMe);

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  getMe.mockResolvedValue({ id: 1, email: 'ada@example.com' });
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjects).mockResolvedValue([]);
  jest.mocked(projectsApi.listProjectProgress).mockResolvedValue([]);
  jest.mocked(notesApi.listNotes).mockResolvedValue({ total: 0, items: [] });
  jest.mocked(notesApi.listNoteTags).mockResolvedValue([]);
  jest.mocked(contactsApi.listContacts).mockResolvedValue({ total: 0, items: [] });
  jest.mocked(contactsApi.listContactTags).mockResolvedValue([]);
});

const tabs: [string, string, string, string][] = [
  ['/', 'My tasks', 'Add task', ''],
  ['/projects', 'Projects', 'New project', 'New project'],
  ['/notes', 'Notes', 'Add note', 'New note'],
  ['/contacts', 'Contacts', 'Add contact', 'New contact'],
];

test.each(tabs)('%s shows the signed-in email and Logoff, and no Sign out', async (url, title) => {
  await renderRouter('./src/app', { initialUrl: url });
  await screen.findByRole('header', { name: title });
  expect(await screen.findByText('ada@example.com')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Logoff' })).toBeTruthy();
  expect(screen.queryByText('Sign out')).toBeNull();
});

test.each(tabs.slice(1))('%s has a + control that opens the new screen', async (url, title, label, newHeading) => {
  await renderRouter('./src/app', { initialUrl: url });
  await screen.findByRole('header', { name: title });
  const add = screen.getByRole('button', { name: label });
  expect(add).toBeTruthy();
  expect(screen.getAllByText('+').length).toBeGreaterThan(0);
  await fireEvent.press(add);
  expect(await screen.findByRole('header', { name: newHeading })).toBeTruthy();
});

test('the Tasks tab has a + control too', async () => {
  await renderRouter('./src/app', { initialUrl: '/' });
  await screen.findByRole('header', { name: 'My tasks' });
  expect(screen.getByRole('button', { name: 'Add task' })).toBeTruthy();
});

test('when the user cannot be loaded no email is shown, and Logoff still works', async () => {
  getMe.mockRejectedValue(new Error('GET http://h:8000/auth/me failed: Network request failed'));
  await renderRouter('./src/app', { initialUrl: '/notes' });
  await screen.findByRole('header', { name: 'Notes' });
  expect(screen.queryByText('ada@example.com')).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Logoff' }));
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
});

test('the email is asked for once after sign-in, not on every tab change', async () => {
  await renderRouter('./src/app', { initialUrl: '/notes' });
  await screen.findByText('ada@example.com');
  await fireEvent.press(screen.getByLabelText('Contacts tab'));
  await screen.findByRole('header', { name: 'Contacts' });
  expect(getMe).toHaveBeenCalledTimes(1);
});

test.each(tabs.filter((t) => t[1] !== 'My tasks').concat([['/', 'My tasks', '', '']]))('%s has the same search box with a magnifier', async (url, title) => {
  await renderRouter('./src/app', { initialUrl: url });
  await screen.findByRole('header', { name: title });
  expect(screen.getByText('🔍')).toBeTruthy();
});
