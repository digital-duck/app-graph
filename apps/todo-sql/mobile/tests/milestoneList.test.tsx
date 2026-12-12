import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { Alert } from 'react-native';

import { MilestoneList } from '../src/components/MilestoneList';
import { ApiError } from '../src/http';
import * as teamApi from '../src/teamApi';

jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));
jest.mock('../src/teamApi');
const api = jest.mocked(teamApi);
const ms = (over: Partial<teamApi.Milestone> = {}): teamApi.Milestone => ({
  id: 1, project_id: 4, name: 'Beta release', due_date: '2026-12-31', task_count: 5, done_count: 2, ...over,
});

beforeEach(() => {
  jest.resetAllMocks();
  api.listMilestones.mockResolvedValue([ms()]);
});

const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, buttons) => buttons?.find((b) => b.text === label)?.onPress?.());

test('lists milestones with date and task counts for everybody', async () => {
  await render(<MilestoneList projectId={4} role="viewer" />);
  expect(await screen.findByText('Beta release')).toBeTruthy();
  expect(screen.getByRole('header', { name: 'Milestones' })).toBeTruthy();
  expect(screen.getByText('Due 2026-12-31')).toBeTruthy();
  expect(screen.getByText('2 of 5 tasks')).toBeTruthy();
  expect(api.listMilestones).toHaveBeenCalledWith(4);
});

test('says so when there are none', async () => {
  api.listMilestones.mockResolvedValue([]);
  await render(<MilestoneList projectId={4} role="owner" />);
  expect(await screen.findByText('No milestones yet.')).toBeTruthy();
});

test('a failed load shows the full message', async () => {
  api.listMilestones.mockRejectedValue(new Error('GET /projects/4/milestones failed: Network request failed'));
  await render(<MilestoneList projectId={4} role="owner" />);
  expect(await screen.findByText(/milestones failed/)).toBeTruthy();
});

test.each(['member', 'viewer'] as const)('a %s sees no controls', async (role) => {
  await render(<MilestoneList projectId={4} role={role} />);
  await screen.findByText('Beta release');
  expect(screen.queryByLabelText('New milestone')).toBeNull();
  expect(screen.queryByRole('button', { name: 'Add milestone' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Edit Beta release' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Delete Beta release' })).toBeNull();
});

test('a manager adds a milestone', async () => {
  api.createMilestone.mockResolvedValue(ms({ id: 2, name: 'Launch', due_date: null, task_count: 0, done_count: 0 }));
  await render(<MilestoneList projectId={4} role="manager" />);
  await screen.findByText('Beta release');
  await fireEvent.changeText(screen.getByLabelText('New milestone'), '  Launch ');
  await fireEvent.press(screen.getByRole('button', { name: 'Add milestone' }));
  await waitFor(() => expect(api.createMilestone).toHaveBeenCalledWith(4, { name: 'Launch', due_date: null }));
  expect(await screen.findByText('Launch')).toBeTruthy();
  expect(screen.getByLabelText('New milestone').props.value).toBe('');
});

test('a blank name adds nothing', async () => {
  await render(<MilestoneList projectId={4} role="owner" />);
  await screen.findByText('Beta release');
  await fireEvent.press(screen.getByRole('button', { name: 'Add milestone' }));
  expect(await screen.findByText('A milestone name is needed.')).toBeTruthy();
  expect(api.createMilestone).not.toHaveBeenCalled();
});

test('a rejected add shows the server message', async () => {
  api.createMilestone.mockRejectedValue(new ApiError('POST failed: name too long', 'name too long', 422));
  await render(<MilestoneList projectId={4} role="owner" />);
  await screen.findByText('Beta release');
  await fireEvent.changeText(screen.getByLabelText('New milestone'), 'x');
  await fireEvent.press(screen.getByRole('button', { name: 'Add milestone' }));
  expect(await screen.findByText('name too long')).toBeTruthy();
});

test('editing a milestone sends the whole input and updates the row; Cancel sends nothing', async () => {
  api.updateMilestone.mockImplementation(async (_p, id, input) => ms({ id, ...input }));
  await render(<MilestoneList projectId={4} role="owner" />);
  await screen.findByText('Beta release');
  await fireEvent.press(screen.getByRole('button', { name: 'Edit Beta release' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel milestone edit' }));
  expect(api.updateMilestone).not.toHaveBeenCalled();
  await fireEvent.press(screen.getByRole('button', { name: 'Edit Beta release' }));
  await fireEvent.changeText(screen.getByLabelText('Milestone name'), 'Beta 2');
  await fireEvent.press(screen.getByRole('button', { name: 'Save milestone' }));
  await waitFor(() => expect(api.updateMilestone).toHaveBeenCalledWith(4, 1, { name: 'Beta 2', due_date: '2026-12-31' }));
  expect(await screen.findByText('Beta 2')).toBeTruthy();
});

test('delete asks first; only Delete removes the row', async () => {
  api.deleteMilestone.mockResolvedValue();
  const spy = confirm('Cancel');
  await render(<MilestoneList projectId={4} role="owner" />);
  await screen.findByText('Beta release');
  await fireEvent.press(screen.getByRole('button', { name: 'Delete Beta release' }));
  expect(spy).toHaveBeenCalledWith('Delete milestone', 'Delete "Beta release"?', expect.any(Array));
  expect(api.deleteMilestone).not.toHaveBeenCalled();
  spy.mockRestore();
  confirm('Delete');
  await fireEvent.press(screen.getByRole('button', { name: 'Delete Beta release' }));
  await waitFor(() => expect(api.deleteMilestone).toHaveBeenCalledWith(4, 1));
  await waitFor(() => expect(screen.queryByText('Beta release')).toBeNull());
});
