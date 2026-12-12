import { act, fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { ApiError } from '../src/http';
import * as api from '../src/tasksApi';
import * as storage from '../src/storage';

jest.mock('../src/storage');
jest.mock('../src/tasksApi', () => ({
  ...jest.requireActual('../src/tasksApi'),
  listPersonalTasks: jest.fn(),
  createPersonalTask: jest.fn(),
  setTaskStatus: jest.fn(),
  deletePersonalTask: jest.fn(),
}));

const mocked = jest.mocked(api);
const task = (id: number, title: string, status: api.Task['status'] = 'backlog', due_date: string | null = null): api.Task =>
  ({ id, project_id: null, title, description: '', status, priority: 2, due_date });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  mocked.listPersonalTasks.mockResolvedValue([task(1, 'Buy milk', 'backlog', '2026-12-31')]);
});

const open = async () => {
  await renderRouter('./src/app');
  await screen.findByText('My tasks');
};

// Alert.alert is a native dialog; press one of its buttons the way a user would.
const confirm = (label: string) => {
  const spy = jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, buttons) => buttons?.find((b) => b.text === label)?.onPress?.());
  return spy;
};

test('lists the personal tasks with title, status and due date', async () => {
  mocked.listPersonalTasks.mockResolvedValue([task(1, 'Buy milk', 'backlog', '2026-12-31'), task(2, 'Done thing', 'done')]);
  await open();
  expect(await screen.findByText('Buy milk')).toBeTruthy();
  expect(screen.getByText('Due 2026-12-31')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Buy milk', checked: false })).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Done thing', checked: true })).toBeTruthy();
  expect(mocked.listPersonalTasks).toHaveBeenCalledTimes(1);
});

test('says so when there are no tasks', async () => {
  mocked.listPersonalTasks.mockResolvedValue([]);
  await open();
  expect(await screen.findByText('No tasks yet. Add one above.')).toBeTruthy();
  expect(screen.getByPlaceholderText('What needs doing?')).toBeTruthy();
});

test('shows the error when the list cannot be loaded', async () => {
  mocked.listPersonalTasks.mockRejectedValue(new Error('GET http://h:8000/tasks failed: Network request failed'));
  await open();
  expect(await screen.findByText(/GET http:\/\/h:8000\/tasks failed/)).toBeTruthy();
});

test('pulling the list down loads it again', async () => {
  await open();
  await screen.findByText('Buy milk');
  mocked.listPersonalTasks.mockResolvedValue([task(1, 'Buy milk'), task(3, 'New from elsewhere')]);
  await act(async () => screen.getByTestId('task-list').props.refreshControl.props.onRefresh());
  expect(await screen.findByText('New from elsewhere')).toBeTruthy();
  expect(mocked.listPersonalTasks).toHaveBeenCalledTimes(2);
});

test('adds a trimmed title as a not-done task and clears the field', async () => {
  mocked.createPersonalTask.mockResolvedValue(task(2, 'Walk dog'));
  await open();
  await fireEvent.changeText(await screen.findByPlaceholderText('What needs doing?'), '  Walk dog ');
  await fireEvent.press(screen.getByRole('button', { name: 'Add' }));
  expect(await screen.findByText('Walk dog')).toBeTruthy();
  expect(mocked.createPersonalTask).toHaveBeenCalledWith('Walk dog');
  expect(screen.getByPlaceholderText('What needs doing?').props.value).toBe('');
});

test('a blank title sends no request', async () => {
  await open();
  await fireEvent.changeText(await screen.findByPlaceholderText('What needs doing?'), '   ');
  await fireEvent.press(screen.getByRole('button', { name: 'Add' }));
  expect(mocked.createPersonalTask).not.toHaveBeenCalled();
});

test('a rejected task shows the server message and keeps the typed title', async () => {
  mocked.createPersonalTask.mockRejectedValue(new ApiError('POST /tasks failed: title too long', 'title too long', 422));
  await open();
  await fireEvent.changeText(await screen.findByPlaceholderText('What needs doing?'), 'x');
  await fireEvent.press(screen.getByRole('button', { name: 'Add' }));
  expect(await screen.findByText(/title too long/)).toBeTruthy();
  expect(screen.getByPlaceholderText('What needs doing?').props.value).toBe('x');
});

test('marks a task done and reopens it', async () => {
  mocked.setTaskStatus.mockImplementation(async (id, status) => task(id, 'Buy milk', status));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Buy milk' }));
  await waitFor(() => expect(mocked.setTaskStatus).toHaveBeenLastCalledWith(1, 'done'));
  expect(await screen.findByRole('checkbox', { name: 'Buy milk', checked: true })).toBeTruthy();
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Buy milk' }));
  await waitFor(() => expect(mocked.setTaskStatus).toHaveBeenLastCalledWith(1, 'backlog'));
  expect(await screen.findByRole('checkbox', { name: 'Buy milk', checked: false })).toBeTruthy();
});

test('a failed change leaves the task as it was and names the failure', async () => {
  mocked.setTaskStatus.mockRejectedValue(new Error('PATCH http://h:8000/tasks/1 failed: Network request failed'));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Buy milk' }));
  expect(await screen.findByText(/PATCH http:\/\/h:8000\/tasks\/1 failed/)).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Buy milk', checked: false })).toBeTruthy();
});

test('deleting asks first and removes the task once confirmed', async () => {
  mocked.deletePersonalTask.mockResolvedValue();
  const spy = confirm('Delete');
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Delete Buy milk' }));
  expect(spy).toHaveBeenCalled();
  await waitFor(() => expect(mocked.deletePersonalTask).toHaveBeenCalledWith(1));
  await waitFor(() => expect(screen.queryByText('Buy milk')).toBeNull());
});

test('cancelling the confirmation changes nothing', async () => {
  confirm('Cancel');
  await open();
  await fireEvent.press(await screen.findByRole('button', { name: 'Delete Buy milk' }));
  expect(mocked.deletePersonalTask).not.toHaveBeenCalled();
  expect(screen.getByText('Buy milk')).toBeTruthy();
});

test('a task already deleted elsewhere (404) leaves the list', async () => {
  mocked.setTaskStatus.mockRejectedValue(new ApiError('PATCH /tasks/1 failed: Task not found', 'Task not found', 404));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Buy milk' }));
  await waitFor(() => expect(screen.queryByText('Buy milk')).toBeNull());
});

test('Sign out returns to the sign-in screen', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Sign out' }));
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
  expect(storage.clearToken).toHaveBeenCalled();
});
