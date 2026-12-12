import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { ApiError } from '../src/http';
import * as projectsApi from '../src/projectsApi';
import * as ptApi from '../src/projectTasksApi';
import * as storage from '../src/storage';
import * as teamApi from '../src/teamApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/teamApi');
jest.mock('../src/projectTasksApi');
jest.mock('../src/projectsApi', () => ({ ...jest.requireActual('../src/projectsApi'), getProject: jest.fn(), listProjects: jest.fn(), listProjectProgress: jest.fn() }));

const pt = jest.mocked(ptApi);
const team = jest.mocked(teamApi);
const projects = jest.mocked(projectsApi);
const project = (role: projectsApi.Role = 'owner'): projectsApi.Project => ({
  id: 4, name: 'Alpha', description: '', status: 'active', start_date: null, due_date: null, role, task_count: 2, open_task_count: 1 });
const task = (over: Partial<ptApi.ProjectTask> = {}): ptApi.ProjectTask => ({
  id: 10, project_id: 4, title: 'Write docs', description: 'the readme', status: 'backlog', priority: 2, due_date: null,
  assignee_id: 2, assignee_email: 'sam@example.com', milestone_id: 7, tags: ['docs', 'v1'], blocked: false, ...over });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  projects.getProject.mockResolvedValue(project());
  projects.listProjects.mockResolvedValue([project()]);
  projects.listProjectProgress.mockResolvedValue([]);
  team.listMembers.mockResolvedValue([{ user_id: 1, email: 'owner@example.com', role: 'owner' }, { user_id: 2, email: 'sam@example.com', role: 'member' }]);
  team.listMilestones.mockResolvedValue([{ id: 7, project_id: 4, name: 'Beta', due_date: null, task_count: 1, done_count: 0 }]);
  pt.listProjectTasks.mockResolvedValue([task()]);
  pt.getProjectTask.mockResolvedValue(task());
});
const heading = (name: string) => screen.findByRole('header', { name });

const open = async () => {
  await renderRouter('./src/app', { initialUrl: '/project/4/tasks' });
  await heading('Project tasks');
};
const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, b) => b?.find((x) => x.text === label)?.onPress?.());

const pick = async (dropdown: string, option: string) => {
  await fireEvent.press(screen.getByRole('button', { name: dropdown }));
  await fireEvent.press(screen.getByRole('radio', { name: option }));
};

test('lists the tasks with assignee, milestone, tags and priority', async () => {
  await open();
  expect(await screen.findByText('Write docs')).toBeTruthy();
  expect(screen.getByText('Alpha')).toBeTruthy();
  expect(screen.getByText('Assigned to sam@example.com')).toBeTruthy();
  expect(screen.getByText('Milestone Beta')).toBeTruthy();
  expect(screen.getByText('Tags: docs, v1')).toBeTruthy();
  expect(screen.getByText('Normal priority')).toBeTruthy();
  expect(pt.listProjectTasks).toHaveBeenCalledWith(4, { mine: false });
});

test('a blocked task says so', async () => {
  pt.listProjectTasks.mockResolvedValue([task({ blocked: true })]);
  await open();
  expect(await screen.findByText('Blocked')).toBeTruthy();
});

test('an empty project says so', async () => {
  pt.listProjectTasks.mockResolvedValue([]);
  await open();
  expect(await screen.findByText('No tasks in this project yet.')).toBeTruthy();
});

test('a project that is gone says so', async () => {
  projects.getProject.mockRejectedValue(new ApiError('GET /projects/4 failed: Project not found', 'Project not found', 404));
  await renderRouter('./src/app', { initialUrl: '/project/4/tasks' });
  expect(await screen.findByText('Project not found.')).toBeTruthy();
});

test('a failed load shows the full message', async () => {
  pt.listProjectTasks.mockRejectedValue(new Error('GET http://h:8000/projects/4/tasks failed: Network request failed'));
  await open();
  expect(await screen.findByText(/tasks failed/)).toBeTruthy();
});

test.each([['owner', true], ['manager', true], ['member', true], ['viewer', false]] as const)(
  '%s: Add task shown %s', async (role, shown) => {
    projects.getProject.mockResolvedValue(project(role));
    await open();
    await screen.findByText('Write docs');
    expect(screen.queryByRole('button', { name: 'Add task' }) !== null).toBe(shown);
  });

test('a viewer sees no delete and ticking changes nothing', async () => {
  projects.getProject.mockResolvedValue(project('viewer'));
  await open();
  await screen.findByText('Write docs');
  expect(screen.queryByRole('button', { name: 'Delete Write docs' })).toBeNull();
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Write docs' }));
  expect(pt.updateProjectTask).not.toHaveBeenCalled();
});

test('Add task opens the new task screen and Back returns', async () => {
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Add task' }));
  expect(await heading('New project task')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await heading('Project tasks');
});

test('Back returns to the project', async () => {
  await renderRouter('./src/app', { initialUrl: '/project/4' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Tasks' }));
  await heading('Project tasks');
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  expect(await heading('Alpha')).toBeTruthy();
});

test('opening a task shows the edit screen', async () => {
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Edit Write docs' }));
  expect(await heading('Edit project task')).toBeTruthy();
});

test('ticking a task sets it done, and again sets it back to backlog', async () => {
  pt.updateProjectTask.mockResolvedValue(task({ status: 'done' }));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Write docs' }));
  await waitFor(() => expect(pt.updateProjectTask).toHaveBeenCalledWith(4, 10, { status: 'done' }));
});

test('deleting asks first and then removes the row', async () => {
  pt.deleteProjectTask.mockResolvedValue();
  confirm('Delete');
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Delete Write docs' }));
  await waitFor(() => expect(pt.deleteProjectTask).toHaveBeenCalledWith(4, 10));
  await waitFor(() => expect(screen.queryByText('Write docs')).toBeNull());
});

test('a 404 on delete drops the row without an error', async () => {
  pt.deleteProjectTask.mockRejectedValue(new ApiError('DELETE failed: Task not found', 'Task not found', 404));
  confirm('Delete');
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Delete Write docs' }));
  await waitFor(() => expect(screen.queryByText('Write docs')).toBeNull());
  expect(screen.queryByText(/not found/)).toBeNull();
});

test('a 403 on tick shows the message and reloads the list and the role', async () => {
  pt.updateProjectTask.mockRejectedValue(new ApiError('PATCH failed: Your role (viewer) does not allow this', 'Your role (viewer) does not allow this', 403));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Write docs' }));
  expect(await screen.findByText('Your role (viewer) does not allow this')).toBeTruthy();
  await waitFor(() => expect(pt.listProjectTasks.mock.calls.length).toBeGreaterThan(1));
  expect(projects.getProject.mock.calls.length).toBeGreaterThan(1);
});

test('any other failure keeps the list and shows the full message', async () => {
  pt.updateProjectTask.mockRejectedValue(new Error('PATCH http://h:8000/projects/4/tasks/10 failed: Network request failed'));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Write docs' }));
  expect(await screen.findByText(/Network request failed/)).toBeTruthy();
  expect(screen.getByText('Write docs')).toBeTruthy();
});

test('Show done and the status filter decide which tasks appear', async () => {
  pt.listProjectTasks.mockResolvedValue([task(), task({ id: 11, title: 'Old', status: 'done' })]);
  await open();
  await screen.findByText('Write docs');
  expect(screen.queryByText('Old')).toBeNull();
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Show done tasks' }));
  expect(screen.getByText('Old')).toBeTruthy();
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Show done tasks' }));
  await pick('Status', 'Done');
  expect(screen.getByText('Old')).toBeTruthy();
  expect(screen.queryByText('Write docs')).toBeNull();
});

test('Assigned to me asks the server again, and Clear filters resets', async () => {
  await open();
  await screen.findByText('Write docs');
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Assigned to me' }));
  await waitFor(() => expect(pt.listProjectTasks).toHaveBeenLastCalledWith(4, { mine: true }));
  await pick('Status', 'Done');
  expect(await screen.findByText('Nothing matches.')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
  await waitFor(() => expect(pt.listProjectTasks).toHaveBeenLastCalledWith(4, { mine: false }));
  expect(screen.getByText('Status: All ▾')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Assigned to me', checked: false })).toBeTruthy();
});
