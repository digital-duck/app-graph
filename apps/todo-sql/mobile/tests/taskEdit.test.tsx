import { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import { ApiError } from '../src/http';
import * as storage from '../src/storage';
import * as api from '../src/tasksApi';

jest.mock('../src/storage');
jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/tasksApi', () => ({
  ...jest.requireActual('../src/tasksApi'),
  listPersonalTasks: jest.fn(),
  getPersonalTask: jest.fn(),
  updateTask: jest.fn(),
}));

const mocked = jest.mocked(api);
const task = (over: Partial<api.Task> = {}): api.Task =>
  ({ id: 1, project_id: null, title: 'Buy milk', description: 'two litres', status: 'backlog', priority: 2, due_date: '2999-12-31', ...over });

beforeEach(() => {
  jest.resetAllMocks();
  jest.mocked(storage.loadToken).mockResolvedValue('tok');
  mocked.listPersonalTasks.mockResolvedValue([task()]);
  mocked.getPersonalTask.mockResolvedValue(task());
  mocked.updateTask.mockImplementation(async (id, changes) => task({ id, ...changes }));
});

// From the list, the way a user gets there.
const edit = async () => {
  await renderRouter('./src/app');
  await fireEvent.press(await screen.findByRole('button', { name: 'Edit Buy milk' }));
  await screen.findByText('Edit task');
  await screen.findByDisplayValue('Buy milk');
};
const save = () => fireEvent.press(screen.getByRole('button', { name: 'Save' }));

test('opens with the task\'s current title, description, status, priority and due date', async () => {
  await edit();
  expect(screen.getByDisplayValue('Buy milk')).toBeTruthy();
  expect(screen.getByDisplayValue('two litres')).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Backlog', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Normal', selected: true })).toBeTruthy();
  expect(screen.getByText('2999-12-31')).toBeTruthy();
  expect(mocked.getPersonalTask).toHaveBeenCalledWith(1);
});

test('Save sends only the changed fields, trimmed, and returns to the list showing the saved task', async () => {
  await edit();
  mocked.listPersonalTasks.mockResolvedValue([task({ title: 'Buy oat milk' })]);
  await fireEvent.changeText(screen.getByLabelText('Title'), '  Buy oat milk ');
  await save();
  await waitFor(() => expect(mocked.updateTask).toHaveBeenCalledWith(1, { title: 'Buy oat milk' }));
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(await screen.findByText('Buy oat milk')).toBeTruthy();
});

test('editing only the title keeps an in-progress status (status is not sent)', async () => {
  mocked.getPersonalTask.mockResolvedValue(task({ status: 'in_progress' }));
  await edit();
  expect(screen.getByRole('radio', { name: 'In progress', selected: true })).toBeTruthy();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Buy milk today');
  await save();
  await waitFor(() => expect(mocked.updateTask).toHaveBeenCalledTimes(1));
  expect(mocked.updateTask).toHaveBeenCalledWith(1, { title: 'Buy milk today' });
});

test('status, priority and description changes are saved', async () => {
  await edit();
  await fireEvent.press(screen.getByRole('radio', { name: 'In progress' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'High' }));
  await fireEvent.changeText(screen.getByLabelText('Description'), 'three litres');
  expect(screen.getByRole('radio', { name: 'In progress', selected: true })).toBeTruthy();
  await save();
  await waitFor(() =>
    expect(mocked.updateTask).toHaveBeenCalledWith(1, { status: 'in_progress', priority: 1, description: 'three litres' }));
});

test('a picked due date is saved as YYYY-MM-DD', async () => {
  jest.mocked(DateTimePickerAndroid.open).mockImplementation(({ onChange }) => onChange?.({ type: 'set' } as never, new Date(2026, 11, 25)));
  await edit();
  await fireEvent.press(screen.getByRole('button', { name: 'Pick due date' }));
  await save();
  await waitFor(() => expect(mocked.updateTask).toHaveBeenCalledWith(1, { due_date: '2026-12-25' }));
});

test('clearing the due date saves null', async () => {
  await edit();
  await fireEvent.press(screen.getByRole('button', { name: 'Clear due date' }));
  expect(screen.getByText('No due date')).toBeTruthy();
  await save();
  await waitFor(() => expect(mocked.updateTask).toHaveBeenCalledWith(1, { due_date: null }));
});

test('Save with nothing changed sends nothing and goes back', async () => {
  await edit();
  await save();
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(mocked.updateTask).not.toHaveBeenCalled();
});

test('Cancel goes back and sends nothing', async () => {
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Changed my mind');
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(mocked.updateTask).not.toHaveBeenCalled();
});

test('a blank title sends nothing and says a title is needed', async () => {
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), '   ');
  await save();
  expect(await screen.findByText('A title is needed.')).toBeTruthy();
  expect(mocked.updateTask).not.toHaveBeenCalled();
  expect(screen.getByText('Edit task')).toBeTruthy();
});

test('a rejected change shows the server message and keeps what was typed', async () => {
  mocked.updateTask.mockRejectedValue(new ApiError('PATCH /tasks/1 failed: title too long', 'title too long', 422));
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'x'.repeat(201));
  await save();
  expect(await screen.findByText('title too long')).toBeTruthy();
  expect(screen.getByLabelText('Title').props.value).toBe('x'.repeat(201));
  expect(screen.getByText('Edit task')).toBeTruthy();
});

test('an unreachable server shows the full message', async () => {
  mocked.updateTask.mockRejectedValue(new ApiError('PATCH http://h:8000/tasks/1 failed: Network request failed', 'Network request failed'));
  await edit();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Other');
  await save();
  expect(await screen.findByText(/PATCH http:\/\/h:8000\/tasks\/1 failed/)).toBeTruthy();
});

test('saving a task deleted elsewhere (404) goes back without an error', async () => {
  mocked.updateTask.mockRejectedValue(new ApiError('PATCH /tasks/1 failed: Task not found', 'Task not found', 404));
  await edit();
  mocked.listPersonalTasks.mockResolvedValue([]);
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Other');
  await save();
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(screen.queryByText('Task not found')).toBeNull();
  await waitFor(() => expect(screen.queryByText('Buy milk')).toBeNull());
});

test('a task that is gone when the screen opens sends the user back', async () => {
  mocked.getPersonalTask.mockResolvedValue(null);
  await renderRouter('./src/app');
  await fireEvent.press(await screen.findByRole('button', { name: 'Edit Buy milk' }));
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(screen.queryByText('Edit task')).toBeNull();
});
