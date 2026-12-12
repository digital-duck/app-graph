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
afterEach(() => jest.useRealTimers());
const task = (id: number, title: string, status: api.Task['status'] = 'backlog', due_date: string | null = null): api.Task =>
  ({ id, project_id: null, title, description: '', status, priority: 2, due_date });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  mocked.listPersonalTasks.mockResolvedValue([task(1, 'Buy milk', 'backlog', '2999-12-31')]);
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

const pick = async (dropdown: string, option: string) => {
  await fireEvent.press(screen.getByRole('button', { name: dropdown }));
  await fireEvent.press(screen.getByRole('radio', { name: option }));
};

test('lists the personal tasks with title, priority and due date, and hides done ones', async () => {
  mocked.listPersonalTasks.mockResolvedValue([task(1, 'Buy milk', 'backlog', '2999-12-31'), task(2, 'Done thing', 'done')]);
  await open();
  expect(await screen.findByText('Buy milk')).toBeTruthy();
  expect(screen.getByText('Due 2999-12-31')).toBeTruthy();
  expect(screen.getByText('Normal priority')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Buy milk', checked: false })).toBeTruthy();
  expect(screen.queryByText('Done thing')).toBeNull();
  expect(mocked.listPersonalTasks).toHaveBeenCalledTimes(1);
  expect(mocked.listPersonalTasks).toHaveBeenLastCalledWith(expect.objectContaining({ q: '' }));
});

const showAddRow = async () => fireEvent.press(await screen.findByRole('button', { name: 'Add task' }));

test('the + control shows and hides the add row, which starts hidden', async () => {
  await open();
  await screen.findByText('Buy milk');
  expect(screen.queryByPlaceholderText('What needs doing?')).toBeNull();
  await showAddRow();
  expect(screen.getByPlaceholderText('What needs doing?')).toBeTruthy();
  await showAddRow();
  expect(screen.queryByPlaceholderText('What needs doing?')).toBeNull();
});

test('says so when there are no tasks', async () => {
  mocked.listPersonalTasks.mockResolvedValue([]);
  await open();
  expect(await screen.findByText('No tasks yet. Tap + to add one.')).toBeTruthy();
  expect(screen.queryByPlaceholderText('What needs doing?')).toBeNull();
  await showAddRow();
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

test('adds a trimmed title as a not-done task, clears the field and closes the row', async () => {
  mocked.createPersonalTask.mockResolvedValue(task(2, 'Walk dog'));
  await open();
  await showAddRow();
  await fireEvent.changeText(await screen.findByPlaceholderText('What needs doing?'), '  Walk dog ');
  await fireEvent.press(screen.getByRole('button', { name: 'Add' }));
  expect(await screen.findByText('Walk dog')).toBeTruthy();
  expect(mocked.createPersonalTask).toHaveBeenCalledWith('Walk dog');
  await waitFor(() => expect(screen.queryByPlaceholderText('What needs doing?')).toBeNull());
});

test('a blank title sends no request', async () => {
  await open();
  await showAddRow();
  await fireEvent.changeText(await screen.findByPlaceholderText('What needs doing?'), '   ');
  await fireEvent.press(screen.getByRole('button', { name: 'Add' }));
  expect(mocked.createPersonalTask).not.toHaveBeenCalled();
});

test('a rejected task shows the server message and keeps the typed title', async () => {
  mocked.createPersonalTask.mockRejectedValue(new ApiError('POST /tasks failed: title too long', 'title too long', 422));
  await open();
  await showAddRow();
  await fireEvent.changeText(await screen.findByPlaceholderText('What needs doing?'), 'x');
  await fireEvent.press(screen.getByRole('button', { name: 'Add' }));
  expect(await screen.findByText(/title too long/)).toBeTruthy();
  expect(screen.getByPlaceholderText('What needs doing?').props.value).toBe('x');
});

test('marks a task done and reopens it', async () => {
  mocked.setTaskStatus.mockImplementation(async (id, status) => task(id, 'Buy milk', status));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Show done tasks' }));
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

test('Logoff returns to the sign-in screen', async () => {
  await open();
  await fireEvent.press(screen.getByRole('button', { name: 'Logoff' }));
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
  expect(storage.clearToken).toHaveBeenCalled();
});

test('done tasks stay hidden after marking one done, until Show done tasks is on', async () => {
  mocked.setTaskStatus.mockImplementation(async (id, status) => task(id, 'Buy milk', status));
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Buy milk' }));
  await waitFor(() => expect(screen.queryByText('Buy milk')).toBeNull());
  await fireEvent.press(screen.getByRole('checkbox', { name: 'Show done tasks' }));
  expect(await screen.findByRole('checkbox', { name: 'Buy milk', checked: true })).toBeTruthy();
});

test('the Done status filter shows done tasks without Show done tasks', async () => {
  mocked.listPersonalTasks.mockImplementation(async (query) =>
    query?.status === 'done' ? [task(2, 'Done thing', 'done')] : [task(1, 'Buy milk')]);
  await open();
  await pick('Status', 'Done');
  expect(await screen.findByText('Done thing')).toBeTruthy();
  expect(mocked.listPersonalTasks).toHaveBeenLastCalledWith(expect.objectContaining({ status: 'done' }));
});

test('the status filter asks the server and shows which status is chosen', async () => {
  await open();
  await screen.findByText('Buy milk');
  expect(screen.getByText('Status: All ▾')).toBeTruthy();
  await pick('Status', 'In progress');
  await waitFor(() => expect(mocked.listPersonalTasks).toHaveBeenLastCalledWith(expect.objectContaining({ status: 'in_progress' })));
  expect(screen.getByText('Status: In progress ▾')).toBeTruthy();
  await pick('Status', 'All');
  await waitFor(() => expect(mocked.listPersonalTasks.mock.lastCall?.[0]?.status).toBeUndefined());
});

test('search is sent 300 ms after the last keystroke, not on every key', async () => {
  jest.useFakeTimers();
  await open();
  await screen.findByText('Buy milk');
  const calls = mocked.listPersonalTasks.mock.calls.length;
  const box = screen.getByPlaceholderText('Search tasks');
  await fireEvent.changeText(box, 'mi');
  await act(async () => void jest.advanceTimersByTime(200));
  await fireEvent.changeText(box, 'milk');
  await act(async () => void jest.advanceTimersByTime(200));
  expect(mocked.listPersonalTasks).toHaveBeenCalledTimes(calls);
  await act(async () => void jest.advanceTimersByTime(150));
  await waitFor(() => expect(mocked.listPersonalTasks).toHaveBeenCalledTimes(calls + 1));
  expect(mocked.listPersonalTasks).toHaveBeenLastCalledWith(expect.objectContaining({ q: 'milk' }));
});

test('nothing matches: says so and Clear filters resets the search and the status', async () => {
  jest.useFakeTimers();
  await open();
  await screen.findByText('Buy milk');
  mocked.listPersonalTasks.mockResolvedValue([]);
  await fireEvent.changeText(screen.getByPlaceholderText('Search tasks'), 'zzz');
  await act(async () => void jest.advanceTimersByTime(350));
  expect(await screen.findByText('Nothing matches.')).toBeTruthy();
  mocked.listPersonalTasks.mockResolvedValue([task(1, 'Buy milk')]);
  await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
  expect(await screen.findByText('Buy milk')).toBeTruthy();
  expect(screen.getByPlaceholderText('Search tasks').props.value).toBe('');
  expect(screen.getByText('Status: All ▾')).toBeTruthy();
});

test('only done tasks exist: says finished ones are hidden', async () => {
  mocked.listPersonalTasks.mockResolvedValue([task(2, 'Done thing', 'done')]);
  await open();
  expect(await screen.findByText('No open tasks. Turn on Show done to see finished ones.')).toBeTruthy();
  expect(screen.queryByText('No tasks yet. Tap + to add one.')).toBeNull();
});

test('an unfinished task past its due date is marked overdue; a done one and a future one are not', async () => {
  mocked.listPersonalTasks.mockResolvedValue([
    task(1, 'Late', 'backlog', '2000-01-01'),
    task(2, 'Soon', 'backlog', '2999-01-01'),
    task(3, 'Finished late', 'done', '2000-01-01'),
  ]);
  await open();
  await fireEvent.press(await screen.findByRole('checkbox', { name: 'Show done tasks' }));
  expect(await screen.findByText('Finished late')).toBeTruthy();
  expect(screen.getAllByText('Overdue')).toHaveLength(1);
  expect(screen.getAllByText('Due 2000-01-01')).toHaveLength(2);
});

test('an older response that arrives late is ignored', async () => {
  let release: (tasks: api.Task[]) => void = () => undefined;
  mocked.listPersonalTasks.mockReturnValueOnce(new Promise((resolve) => void (release = resolve)));
  mocked.listPersonalTasks.mockResolvedValue([task(2, 'Newer')]);
  await renderRouter('./src/app');
  await screen.findByText('My tasks');
  await pick('Status', 'Backlog');
  expect(await screen.findByText('Newer')).toBeTruthy();
  await act(async () => release([task(1, 'Older')]));
  expect(screen.queryByText('Older')).toBeNull();
  expect(screen.getByText('Newer')).toBeTruthy();
});
