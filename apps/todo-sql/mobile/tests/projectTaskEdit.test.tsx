import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { ApiError } from '../src/http';
import * as commentsApi from '../src/commentsApi';
import * as linksApi from '../src/linksApi';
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
  jest.mocked(linksApi.listLinks).mockResolvedValue({ can_link: false, items: [], candidates: [] });
  jest.mocked(commentsApi.listComments).mockResolvedValue({ can_write: false, items: [] });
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

const edit = async () => {
  await renderRouter('./src/app', { initialUrl: '/project/4/tasks' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Edit Write docs' }));
  await heading('Edit project task');
  await screen.findByDisplayValue('Write docs');
};
const backOnList = () => heading('Project tasks');
const save = () => fireEvent.press(screen.getByRole('button', { name: 'Save' }));

test('shows the task\'s comments below the fields, and a + control for a writer', async () => {
  jest.mocked(commentsApi.listComments).mockResolvedValue({ can_write: true,
    items: [{ id: 1, author_id: 2, author_email: 'sam@example.com', body: 'Please review', created_at: '2026-12-10T09:00:00', can_delete: false }] });
  await edit();
  expect(await screen.findByRole('header', { name: 'Comments' })).toBeTruthy();
  expect(await screen.findByText('Please review')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Add comment' })).toBeTruthy();
  expect(commentsApi.listComments).toHaveBeenCalledWith({ type: 'task', projectId: 4, taskId: 10 });
});

test('shows the task\'s linked contacts below the comments', async () => {
  jest.mocked(linksApi.listLinks).mockResolvedValue({ can_link: true, candidates: [],
    items: [{ id: 1, name: 'Ada', kind: 'person', organisation: '', email: null, phone: null }] });
  await edit();
  expect(await screen.findByRole('header', { name: 'Contacts' })).toBeTruthy();
  expect(await screen.findByRole('button', { name: 'Open contact Ada' })).toBeTruthy();
  expect(linksApi.listLinks).toHaveBeenCalledWith({ type: 'task', projectId: 4, taskId: 10 });
});

test('a viewer sees the comments without the + control', async () => {
  projects.getProject.mockResolvedValue(project('viewer'));
  jest.mocked(commentsApi.listComments).mockResolvedValue({ can_write: false,
    items: [{ id: 1, author_id: 2, author_email: 'sam@example.com', body: 'Please review', created_at: '2026-12-10T09:00:00', can_delete: false }] });
  await edit();
  expect(await screen.findByText('Please review')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Add comment' })).toBeNull();
});

test('opens with the task\'s fields, assignee, milestone and tags', async () => {
  await edit();
  expect(screen.getByDisplayValue('the readme')).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Assignee sam@example.com', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Milestone Beta', selected: true })).toBeTruthy();
  expect(screen.getByLabelText('Tags').props.value).toBe('docs, v1');
  expect(pt.getProjectTask).toHaveBeenCalledWith(4, 10);
});

test('Save with no change sends nothing and goes back', async () => {
  await edit();
  await save();
  await backOnList();
  expect(pt.updateProjectTask).not.toHaveBeenCalled();
});

test('Save sends only what differs; a cleared assignee and milestone are null; tags are split and tidied', async () => {
  pt.updateProjectTask.mockResolvedValue(task());
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), '  Write more docs ');
  await fireEvent.press(screen.getByRole('radio', { name: 'Assignee: nobody' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Milestone: none' }));
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'docs, , new ,');
  await save();
  await waitFor(() => expect(pt.updateProjectTask).toHaveBeenCalledWith(4, 10, {
    title: 'Write more docs', assignee_id: null, milestone_id: null, tags: ['docs', 'new'] }));
});

test('the same tags typed differently are not a change', async () => {
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'docs,v1');
  await save();
  await backOnList();
  expect(pt.updateProjectTask).not.toHaveBeenCalled();
});

test('a blank title sends nothing and says so', async () => {
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), '   ');
  await save();
  expect(await screen.findByText('A title is needed.')).toBeTruthy();
  expect(pt.updateProjectTask).not.toHaveBeenCalled();
});

test('a viewer reads the task: no Save, Cancel goes back', async () => {
  projects.getProject.mockResolvedValue(project('viewer'));
  await edit();
  expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
  expect(screen.getByLabelText('Title').props.editable).toBe(false);
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await backOnList();
});

test('a task deleted elsewhere goes back without an error', async () => {
  await renderRouter('./src/app', { initialUrl: '/project/4/tasks' });
  const open = await screen.findByRole('button', { name: 'Edit Write docs' });
  pt.getProjectTask.mockResolvedValue(null);
  await fireEvent.press(open);
  await backOnList();
});

test('a 404 on Save goes back without an error', async () => {
  pt.updateProjectTask.mockRejectedValue(new ApiError('PATCH failed: Task not found', 'Task not found', 404));
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'x');
  await save();
  await backOnList();
});

test('a 403 on Save shows the message and reloads the role', async () => {
  pt.updateProjectTask.mockRejectedValue(new ApiError('PATCH failed: Your role (viewer) does not allow this', 'Your role (viewer) does not allow this', 403));
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'x');
  await save();
  expect(await screen.findByText('Your role (viewer) does not allow this')).toBeTruthy();
  await waitFor(() => expect(projects.getProject.mock.calls.length).toBeGreaterThan(1));
});

test('another failure shows the detail and keeps what was typed', async () => {
  pt.updateProjectTask.mockRejectedValue(new ApiError('PATCH failed: too many tags', 'too many tags', 422));
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Kept title');
  await save();
  expect(await screen.findByText('too many tags')).toBeTruthy();
  expect(screen.getByLabelText('Title').props.value).toBe('Kept title');
});

test('failing member and milestone lists leave the pickers empty but the screen works', async () => {
  team.listMembers.mockRejectedValue(new Error('boom'));
  team.listMilestones.mockRejectedValue(new Error('boom'));
  await edit();
  expect(screen.queryByText(/boom/)).toBeNull();
  expect(screen.getByRole('radio', { name: 'Assignee: nobody' })).toBeTruthy();
});
