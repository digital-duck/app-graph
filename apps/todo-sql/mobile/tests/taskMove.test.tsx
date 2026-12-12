import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import { ApiError } from '../src/http';
import * as projectsApi from '../src/projectsApi';
import * as storage from '../src/storage';
import * as api from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/tasksApi', () => ({
  ...jest.requireActual('../src/tasksApi'),
  listPersonalTasks: jest.fn(),
  getPersonalTask: jest.fn(),
  moveTaskToProject: jest.fn(),
}));
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), listProjects: jest.fn() }));

const tasks = jest.mocked(api);
const projects = jest.mocked(projectsApi);
const task = { id: 1, project_id: null, title: 'Idea: a mobile app', description: '', status: 'backlog' as const, priority: 2, due_date: null };
const project = (id: number, name: string, role: projectsApi.Role): projectsApi.Project => ({
  id, name, description: '', status: 'active', start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  tasks.listPersonalTasks.mockResolvedValue([task]);
  tasks.getPersonalTask.mockResolvedValue(task);
  projects.listProjects.mockResolvedValue([project(7, 'Alpha', 'owner'), project(8, 'Beta', 'viewer'), project(9, 'Gamma', 'member')]);
});

const edit = async () => {
  await renderRouter('./src/app');
  await fireEvent.press(await screen.findByRole('button', { name: 'Edit Idea: a mobile app' }));
  await screen.findByText('Edit task');
};
const openMove = async () => {
  await edit();
  await fireEvent.press(screen.getByRole('button', { name: 'Move to project' }));
};

test('Move to project lists only the projects where the user may add tasks', async () => {
  await openMove();
  expect(await screen.findByRole('button', { name: 'Move to Alpha' })).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Move to Gamma' })).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Move to Beta' })).toBeNull();
  expect(projects.listProjects).toHaveBeenCalledTimes(1);
});

test('with no writable project it says so', async () => {
  projects.listProjects.mockResolvedValue([project(8, 'Beta', 'viewer')]);
  await openMove();
  expect(await screen.findByText('No project where you can add tasks.')).toBeTruthy();
});

test('a failed project list shows the full message', async () => {
  projects.listProjects.mockRejectedValue(new Error('GET http://h:8000/projects failed: Network request failed'));
  await openMove();
  expect(await screen.findByText(/projects failed/)).toBeTruthy();
});

test('choosing a project moves the task and returns to the list', async () => {
  tasks.moveTaskToProject.mockResolvedValue({ ...task, project_id: 7 });
  await openMove();
  tasks.listPersonalTasks.mockResolvedValue([]);
  await fireEvent.press(await screen.findByRole('button', { name: 'Move to Alpha' }));
  await waitFor(() => expect(tasks.moveTaskToProject).toHaveBeenCalledWith(1, 7));
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(await screen.findByText('No tasks yet. Tap + to add one.')).toBeTruthy();
});

test('a refused move shows the server message and the task stays', async () => {
  tasks.moveTaskToProject.mockRejectedValue(new ApiError('PATCH /tasks/1 failed: Your role (viewer) does not allow this', 'Your role (viewer) does not allow this', 403));
  await openMove();
  await fireEvent.press(await screen.findByRole('button', { name: 'Move to Alpha' }));
  expect(await screen.findByText('Your role (viewer) does not allow this')).toBeTruthy();
  expect(screen.getByText('Edit task')).toBeTruthy();
});
