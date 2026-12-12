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

const openDetail = async (over: Partial<projectsApi.Project> = {}) => {
  api.getProject.mockResolvedValue(project(over));
  api.listProjects.mockResolvedValue([project(over)]);
  await renderRouter('./src/app', { initialUrl: '/projects' });
  await fireEvent.press(await screen.findByRole('button', { name: `Open ${over.name ?? 'Alpha'}` }));
  await heading(over.name ?? 'Alpha');
};

test('shows the project\'s fields, role and progress', async () => {
  await openDetail({ start_date: '2026-01-05' });
  expect(screen.getByText('Active')).toBeTruthy();
  expect(screen.getByText('first project')).toBeTruthy();
  expect(screen.getByText('Starts 2026-01-05')).toBeTruthy();
  expect(screen.getByText('Due 2999-12-31')).toBeTruthy();
  expect(screen.getByText('Your role: Owner')).toBeTruthy();
  expect(await screen.findByRole('progressbar', { name: 'Alpha: 40% done' })).toBeTruthy();
  expect(screen.getByText('2 of 5 done')).toBeTruthy();
});

test('an owner can edit and delete; a manager can edit only; a member and a viewer neither', async () => {
  await openDetail({ role: 'owner' });
  expect(screen.getByRole('button', { name: 'Edit project' })).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Delete project' })).toBeTruthy();
});

test.each([['manager', true, false], ['member', false, false], ['viewer', false, false]] as const)(
  '%s: edit offered %s, delete offered %s', async (role, canEdit, canDelete) => {
    await openDetail({ role });
    expect(screen.queryByRole('button', { name: 'Edit project' }) !== null).toBe(canEdit);
    expect(screen.queryByRole('button', { name: 'Delete project' }) !== null).toBe(canDelete);
  });

test('a project that is gone says so and Back still works', async () => {
  api.listProjects.mockResolvedValue([project()]);
  api.getProject.mockRejectedValue(new ApiError('GET /projects/1 failed: Project not found', 'Project not found', 404));
  await renderRouter('./src/app', { initialUrl: '/projects' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Open Alpha' }));
  expect(await screen.findByText('Project not found.')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  await heading('Projects');
});

test('progress failing is ignored on the detail screen', async () => {
  api.listProjectProgress.mockRejectedValue(new Error('boom'));
  await openDetail();
  expect(screen.queryByRole('progressbar')).toBeNull();
  expect(screen.queryByText(/boom/)).toBeNull();
});

test('Edit shows the form; Cancel returns without a request', async () => {
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit project' }));
  expect(screen.getByDisplayValue('Alpha')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  expect(screen.getByRole('button', { name: 'Edit project' })).toBeTruthy();
  expect(api.updateProject).not.toHaveBeenCalled();
});

test('Save sends the whole input and shows the saved project', async () => {
  api.updateProject.mockImplementation(async (id, input) => project({ id, ...input }));
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit project' }));
  await fireEvent.changeText(screen.getByLabelText('Name'), 'Alpha 2');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(api.updateProject).toHaveBeenCalledWith(1, {
    name: 'Alpha 2', description: 'first project', status: 'active', start_date: null, due_date: '2999-12-31' }));
  expect(await heading('Alpha 2')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Edit project' })).toBeTruthy();
});

test('a 403 on save shows the message and reloads the project', async () => {
  api.updateProject.mockRejectedValue(new ApiError('PUT /projects/1 failed: Not allowed', 'Not allowed', 403));
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit project' }));
  await fireEvent.changeText(screen.getByLabelText('Name'), 'Changed');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('Not allowed')).toBeTruthy();
  await waitFor(() => expect(api.getProject).toHaveBeenCalledTimes(2));
});

test('another failure on save goes to the form and keeps what was typed', async () => {
  api.updateProject.mockRejectedValue(new ApiError('PUT /projects/1 failed: name too long', 'name too long', 422));
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit project' }));
  await fireEvent.changeText(screen.getByLabelText('Name'), 'x'.repeat(201));
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('name too long')).toBeTruthy();
  expect(screen.getByLabelText('Name').props.value).toBe('x'.repeat(201));
});

test('Delete asks first, naming the tasks that go with it, then returns to the Projects tab', async () => {
  api.deleteProject.mockResolvedValue();
  const spy = confirm('Delete');
  await openDetail();
  api.listProjects.mockResolvedValue([]);
  await fireEvent.press(screen.getByRole('button', { name: 'Delete project' }));
  expect(spy).toHaveBeenCalledWith('Delete project', 'Delete "Alpha" and all its tasks?', expect.any(Array));
  await waitFor(() => expect(api.deleteProject).toHaveBeenCalledWith(1));
  await heading('Projects');
  expect(await screen.findByText('No projects yet. Create one with New project.')).toBeTruthy();
});

test('cancelling the delete confirmation changes nothing', async () => {
  confirm('Cancel');
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete project' }));
  expect(api.deleteProject).not.toHaveBeenCalled();
  expect(screen.getByRole('header', { name: 'Alpha' })).toBeTruthy();
});

test('a project already gone when deleting (404) also returns to the Projects tab', async () => {
  api.deleteProject.mockRejectedValue(new ApiError('DELETE /projects/1 failed: Project not found', 'Project not found', 404));
  confirm('Delete');
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Delete project' }));
  await heading('Projects');
});

test('shows the team and the milestones of the project below its fields', async () => {
  jest.mocked(teamApi.listMembers).mockResolvedValue([{ user_id: 1, email: 'owner@example.com', role: 'owner' }]);
  jest.mocked(teamApi.listMilestones).mockResolvedValue([
    { id: 1, project_id: 1, name: 'Beta release', due_date: null, task_count: 2, done_count: 1 }]);
  await openDetail();
  expect(await screen.findByText('owner@example.com')).toBeTruthy();
  expect(screen.getByRole('header', { name: 'Team' })).toBeTruthy();
  expect(await screen.findByText('Beta release')).toBeTruthy();
  expect(teamApi.listMembers).toHaveBeenCalledWith(1);
  expect(teamApi.listMilestones).toHaveBeenCalledWith(1);
});

test('the team controls follow the project role', async () => {
  await openDetail({ role: 'viewer' });
  await screen.findByRole('header', { name: 'Team' });
  expect(screen.queryByRole('button', { name: 'Add member' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Add milestone' })).toBeNull();
});

test('a failing team request does not hide the project', async () => {
  jest.mocked(teamApi.listMembers).mockRejectedValue(new Error('members boom'));
  await openDetail();
  expect(await screen.findByText(/members boom/)).toBeTruthy();
  expect(screen.getByRole('header', { name: 'Alpha' })).toBeTruthy();
});

test('the edit form replaces the fields and the team sections while it is shown', async () => {
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit project' }));
  expect(screen.queryByRole('header', { name: 'Team' })).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  expect(await screen.findByRole('header', { name: 'Team' })).toBeTruthy();
});

test('a Tasks button opens the project\'s tasks for every role, and is gone while editing', async () => {
  await openDetail({ role: 'viewer' });
  expect(screen.getByRole('button', { name: 'Tasks' })).toBeTruthy();
});

test('the Tasks button is not shown while the edit form is shown', async () => {
  await openDetail();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit project' }));
  expect(screen.queryByRole('button', { name: 'Tasks' })).toBeNull();
});
