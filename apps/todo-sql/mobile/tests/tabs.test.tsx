import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { ApiError } from '../src/http';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as tasksApi from '../src/tasksApi';
import * as teamApi from '../src/teamApi';

jest.mock('../src/storage');
jest.mock('../src/teamApi');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/tasksApi', () => ({ ...jest.requireActual('../src/tasksApi'), listPersonalTasks: jest.fn() }));
jest.mock('../src/projectsApi', () => ({
  ...jest.requireActual('../src/projectsApi'),
  listProjects: jest.fn(),
  getProject: jest.fn(),
  createProject: jest.fn(),
  updateProject: jest.fn(),
  deleteProject: jest.fn(),
  listProjectProgress: jest.fn(),
}));

const api = jest.mocked(projectsApi);
const project = (over: Partial<projectsApi.Project> = {}): projectsApi.Project => ({
  id: 1, name: 'Alpha', description: 'first project', status: 'active', start_date: null, due_date: '2999-12-31',
  role: 'owner', task_count: 5, open_task_count: 3, ...over,
});
const progress = (over: Partial<projectsApi.ProjectProgress> = {}): projectsApi.ProjectProgress => ({
  project_id: 1, name: 'Alpha', status: 'active', total: 5, done: 2, overdue: 0, percent_done: 40, ...over,
});

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  jest.mocked(tasksApi.listPersonalTasks).mockResolvedValue([]);
  api.listProjects.mockResolvedValue([project()]);
  api.listProjectProgress.mockResolvedValue([progress()]);
  api.getProject.mockResolvedValue(project());
  jest.mocked(teamApi.listMembers).mockResolvedValue([]);
  jest.mocked(teamApi.listMilestones).mockResolvedValue([]);
});

const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, buttons) => buttons?.find((b) => b.text === label)?.onPress?.());
const heading = (name: string) => screen.findByRole('header', { name });

const openProjects = async () => {
  await renderRouter('./src/app', { initialUrl: '/projects' });
  await heading('Projects');
};

test('signed in, the app opens on the Tasks tab and offers Tasks, Projects, Notes and Contacts tabs', async () => {
  await renderRouter('./src/app');
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(screen.getByLabelText('Tasks tab')).toBeTruthy();
  expect(screen.getByLabelText('Projects tab')).toBeTruthy();
  expect(screen.getByLabelText('Notes tab')).toBeTruthy();
  expect(screen.getByLabelText('Contacts tab')).toBeTruthy();
});

test('each tab has an emoji icon instead of the default glyph', async () => {
  await renderRouter('./src/app');
  await screen.findByText('My tasks');
  for (const icon of ['✅', '📁', '📝', '👤']) expect(screen.getAllByText(icon).length).toBeGreaterThan(0);
});

test('tapping Projects shows the projects list', async () => {
  await renderRouter('./src/app');
  await screen.findByText('My tasks');
  await fireEvent.press(screen.getByLabelText('Projects tab'));
  await heading('Projects');
  expect(await screen.findByText('Alpha')).toBeTruthy();
});

test('signed out, there is no tab bar, only the sign-in screen', async () => {
  jest.mocked(storage.loadToken).mockResolvedValue(null);
  await renderRouter('./src/app');
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
  expect(screen.queryByLabelText('Tasks tab')).toBeNull();
  expect(screen.queryByLabelText('Projects tab')).toBeNull();
});

test('going back from a project returns to the Projects tab', async () => {
  await openProjects();
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Alpha' }));
  await heading('Alpha');
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  await heading('Projects');
  expect(screen.getByRole('button', { name: 'Open Alpha' })).toBeTruthy();
});

test('Logoff on the Projects tab removes the token and shows sign-in', async () => {
  await openProjects();
  await fireEvent.press(screen.getByRole('button', { name: 'Logoff' }));
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
  expect(storage.clearToken).toHaveBeenCalled();
});

test('Logoff is also on the Tasks tab', async () => {
  await renderRouter('./src/app');
  await screen.findByText('My tasks');
  expect(screen.getByRole('button', { name: 'Logoff' })).toBeTruthy();
});
