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

const openNew = async () => {
  await renderRouter('./src/app', { initialUrl: '/project/4/tasks' });
  await fireEvent.press(await screen.findByRole('button', { name: 'Add task' }));
  await heading('New project task');
};
const backOnList = () => heading('Project tasks');
const create = () => fireEvent.press(screen.getByRole('button', { name: 'Create task' }));

test('starts empty with backlog, normal priority, nobody and no milestone chosen', async () => {
  await openNew();
  expect(screen.getByLabelText('Title').props.value).toBe('');
  expect(screen.getByRole('radio', { name: 'Backlog', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Normal', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Assignee: nobody', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Milestone: none', selected: true })).toBeTruthy();
});

test('creates the task with the chosen fields and goes back', async () => {
  pt.createProjectTask.mockResolvedValue(task());
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), '  Write docs ');
  await fireEvent.changeText(screen.getByLabelText('Description'), ' the readme ');
  await fireEvent.press(screen.getByRole('radio', { name: 'High' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Assignee sam@example.com' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Milestone Beta' }));
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'docs, , v1');
  await create();
  await waitFor(() => expect(pt.createProjectTask).toHaveBeenCalledWith(4, {
    title: 'Write docs', description: 'the readme', status: 'backlog', priority: 1, due_date: null,
    assignee_id: 2, milestone_id: 7, tags: ['docs', 'v1'] }));
  await backOnList();
});

test('a blank title sends nothing', async () => {
  await openNew();
  await create();
  expect(await screen.findByText('A title is needed.')).toBeTruthy();
  expect(pt.createProjectTask).not.toHaveBeenCalled();
});

test('a rejected task shows the server message and keeps what was typed', async () => {
  pt.createProjectTask.mockRejectedValue(new ApiError('POST failed: milestone not in project', 'milestone not in project', 422));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Kept');
  await create();
  expect(await screen.findByText('milestone not in project')).toBeTruthy();
  expect(screen.getByLabelText('Title').props.value).toBe('Kept');
});

test('an unreachable server shows the full message', async () => {
  pt.createProjectTask.mockRejectedValue(new Error('POST http://h:8000/projects/4/tasks failed: Network request failed'));
  await openNew();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'x');
  await create();
  expect(await screen.findByText(/POST http:\/\/h:8000\/projects\/4\/tasks failed/)).toBeTruthy();
});

test('Cancel goes back and sends nothing', async () => {
  await openNew();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  await backOnList();
  expect(pt.createProjectTask).not.toHaveBeenCalled();
});
