import { fireEvent, screen, waitFor, within } from '@testing-library/react-native';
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

const open = async () => {
  await renderRouter('./src/app', { initialUrl: '/projects' });
  await heading('Projects');
};
const three = () => {
  api.listProjects.mockResolvedValue([
    project({ id: 1, name: 'Alpha', description: 'first project', status: 'active', role: 'owner' }),
    project({ id: 2, name: 'Beta', description: 'second one', status: 'planned', role: 'viewer', due_date: null, task_count: 1, open_task_count: 1 }),
    project({ id: 3, name: 'Gamma', description: 'first of many', status: 'done', role: 'member' }),
  ]);
  api.listProjectProgress.mockResolvedValue([
    progress({ project_id: 1, overdue: 0 }), progress({ project_id: 2, name: 'Beta', total: 1, done: 0, percent_done: 0, overdue: 2 }),
    progress({ project_id: 3, name: 'Gamma', overdue: 0 }),
  ]);
};

const pick = async (dropdown: string, option: string) => {
  await fireEvent.press(screen.getByRole('button', { name: dropdown }));
  await fireEvent.press(screen.getByRole('radio', { name: option }));
};

test('lists each project with counts, due date, status, role and progress', async () => {
  await open();
  expect(await screen.findByText('Alpha')).toBeTruthy();
  expect(screen.getByText('3 open of 5 tasks')).toBeTruthy();
  expect(screen.getByText('Due 2999-12-31')).toBeTruthy();
  const list = within(screen.getByTestId('project-list'));
  expect(list.getByText('Active')).toBeTruthy();
  expect(list.getByText('Owner')).toBeTruthy();
  expect(screen.getByText('2 of 5 done')).toBeTruthy();
  const bar = screen.getByRole('progressbar', { name: 'Alpha: 40% done' });
  expect(bar.props.accessibilityValue.now).toBe(40);
  expect(screen.getByText('1 project')).toBeTruthy();
});

test('says so when there are no projects, and the New project control is offered', async () => {
  api.listProjects.mockResolvedValue([]);
  await open();
  expect(await screen.findByText('No projects yet. Tap + to create one.')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'New project' })).toBeTruthy();
});

test('a failed progress request lists the projects without bars and without an error', async () => {
  api.listProjectProgress.mockRejectedValue(new Error('GET /reports/projects failed'));
  await open();
  expect(await screen.findByText('Alpha')).toBeTruthy();
  expect(screen.queryByRole('progressbar')).toBeNull();
  expect(screen.queryByText(/failed/)).toBeNull();
});

test('a failed project list shows the full message', async () => {
  api.listProjects.mockRejectedValue(new Error('GET http://h:8000/projects failed: Network request failed'));
  await open();
  expect(await screen.findByText(/GET http:\/\/h:8000\/projects failed/)).toBeTruthy();
});

test('pulling the list down loads projects and progress again', async () => {
  await open();
  await screen.findByText('Alpha');
  api.listProjects.mockResolvedValue([project({ id: 1, name: 'Alpha' }), project({ id: 4, name: 'Delta' })]);
  await fireEvent(screen.getByTestId('project-list'), 'refresh');
  expect(await screen.findByText('Delta')).toBeTruthy();
  expect(api.listProjects).toHaveBeenCalledTimes(2);
  expect(api.listProjectProgress).toHaveBeenCalledTimes(2);
});

test('words must all appear in the name or description', async () => {
  three();
  await open();
  await screen.findByText('Alpha');
  await fireEvent.changeText(screen.getByLabelText('Search projects'), 'FIRST');
  expect(screen.getByText('Alpha')).toBeTruthy();
  expect(screen.getByText('Gamma')).toBeTruthy();
  expect(screen.queryByText('Beta')).toBeNull();
  expect(screen.getByText('2 projects')).toBeTruthy();
  await fireEvent.changeText(screen.getByLabelText('Search projects'), 'first many');
  expect(screen.queryByText('Alpha')).toBeNull();
  expect(screen.getByText('Gamma')).toBeTruthy();
});

test('status and role filters narrow the list and show what is chosen', async () => {
  three();
  await open();
  await screen.findByText('Alpha');
  expect(screen.getByText('Status: Any ▾')).toBeTruthy();
  expect(screen.getByText('Role: Any ▾')).toBeTruthy();
  await pick('Status', 'Planned');
  expect(screen.getByText('Status: Planned ▾')).toBeTruthy();
  expect(screen.getByText('Beta')).toBeTruthy();
  expect(screen.queryByText('Alpha')).toBeNull();
  await pick('Status', 'Any');
  await pick('Role', 'Member');
  expect(screen.getByText('Gamma')).toBeTruthy();
  expect(screen.queryByText('Beta')).toBeNull();
});

test('Overdue only keeps projects with an overdue task', async () => {
  three();
  await open();
  await screen.findByText('Alpha');
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Overdue only' }));
  expect(screen.getByRole('checkbox', { name: 'Overdue only', checked: true })).toBeTruthy();
  expect(screen.getByText('Beta')).toBeTruthy();
  expect(screen.queryByText('Alpha')).toBeNull();
});

test('nothing matches: says so and Clear filters resets everything', async () => {
  three();
  await open();
  await screen.findByText('Alpha');
  await fireEvent.changeText(screen.getByLabelText('Search projects'), 'zzz');
  expect(await screen.findByText('Nothing matches.')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
  expect(await screen.findByText('Alpha')).toBeTruthy();
  expect(screen.getByLabelText('Search projects').props.value).toBe('');
  expect(screen.getByText('Status: Any ▾')).toBeTruthy();
  expect(screen.getByText('Role: Any ▾')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Overdue only', checked: false })).toBeTruthy();
});

test('opens the project that is tapped', async () => {
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Alpha' }));
  await waitFor(() => expect(api.getProject).toHaveBeenCalledWith(1));
  expect(await heading('Alpha')).toBeTruthy();
});

test('New project opens the create screen', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'New project' }));
  expect(await heading('New project')).toBeTruthy();
});

test('reloads when the screen regains focus', async () => {
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Alpha' }));
  await heading('Alpha');
  api.listProjects.mockResolvedValue([project({ name: 'Alpha renamed' })]);
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  expect(await screen.findByText('Alpha renamed')).toBeTruthy();
});
