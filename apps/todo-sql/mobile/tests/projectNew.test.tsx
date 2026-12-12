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

const openNew = async () => {
  await renderRouter('./src/app', { initialUrl: '/projects' });
  await fireEvent.press(await screen.findByRole('button', { name: 'New project' }));
  await heading('New project');
};

test('creating sends the trimmed fields and opens the new project', async () => {
  api.createProject.mockImplementation(async (input) => project({ id: 7, ...input }));
  api.getProject.mockImplementation(async (id) => project({ id, name: 'Beta' }));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), '  Beta ');
  await fireEvent.press(screen.getByRole('button', { name: 'Create project' }));
  await waitFor(() => expect(api.createProject).toHaveBeenCalledWith(
    { name: 'Beta', description: '', status: 'active', start_date: null, due_date: null }));
  await waitFor(() => expect(api.getProject).toHaveBeenCalledWith(7));
  expect(await heading('Beta')).toBeTruthy();
});

test('a blank name sends nothing', async () => {
  await openNew();
  await fireEvent.press(screen.getByRole('button', { name: 'Create project' }));
  expect(await screen.findByText('A name is needed.')).toBeTruthy();
  expect(api.createProject).not.toHaveBeenCalled();
});

test('a rejected project shows the server message and keeps what was typed', async () => {
  api.createProject.mockRejectedValue(new ApiError('POST /projects failed: name too long', 'name too long', 422));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), 'x'.repeat(201));
  await fireEvent.press(screen.getByRole('button', { name: 'Create project' }));
  expect(await screen.findByText('name too long')).toBeTruthy();
  expect(screen.getByLabelText('Name').props.value).toBe('x'.repeat(201));
});

test('an unreachable server shows the full message', async () => {
  api.createProject.mockRejectedValue(new ApiError('POST http://h:8000/projects failed: Network request failed', 'Network request failed'));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Name'), 'Beta');
  await fireEvent.press(screen.getByRole('button', { name: 'Create project' }));
  expect(await screen.findByText(/POST http:\/\/h:8000\/projects failed/)).toBeTruthy();
});

test('Cancel goes back to the Projects tab and sends nothing', async () => {
  await openNew();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await heading('Projects');
  expect(api.createProject).not.toHaveBeenCalled();
});
