import { fireEvent, render, screen } from '@testing-library/react-native';

import { ProjectTaskFields, type ProjectTaskValue } from '../src/components/ProjectTaskFields';

jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));

const value: ProjectTaskValue = { title: 'Ship it', description: 'now', status: 'backlog', priority: 2, due_date: null,
  assignee_id: 2, milestone_id: null, tags: 'a, b' };
const members = [{ user_id: 1, email: 'owner@example.com', role: 'owner' as const }, { user_id: 2, email: 'sam@example.com', role: 'member' as const }];
const milestones = [{ id: 7, project_id: 4, name: 'Beta', due_date: null, task_count: 0, done_count: 0 }];
const setup = async (over = {}) => {
  const onChange = jest.fn();
  await render(<ProjectTaskFields value={value} onChange={onChange} members={members} milestones={milestones} {...over} />);
  return onChange;
};

test('shows the core fields, the assignee, milestone and tags', async () => {
  await setup();
  expect(screen.getByDisplayValue('Ship it')).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Assignee sam@example.com', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Assignee owner@example.com', selected: false })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Assignee: nobody', selected: false })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Milestone: none', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Milestone Beta' })).toBeTruthy();
  expect(screen.getByLabelText('Tags').props.value).toBe('a, b');
});

test('every change calls onChange with the whole value and one field replaced', async () => {
  const onChange = await setup();
  await fireEvent.changeText(screen.getByLabelText('Title'), 'Ship it now');
  expect(onChange).toHaveBeenLastCalledWith({ ...value, title: 'Ship it now' });
  await fireEvent.press(screen.getByRole('radio', { name: 'Assignee owner@example.com' }));
  expect(onChange).toHaveBeenLastCalledWith({ ...value, assignee_id: 1 });
  await fireEvent.press(screen.getByRole('radio', { name: 'Assignee: nobody' }));
  expect(onChange).toHaveBeenLastCalledWith({ ...value, assignee_id: null });
  await fireEvent.press(screen.getByRole('radio', { name: 'Milestone Beta' }));
  expect(onChange).toHaveBeenLastCalledWith({ ...value, milestone_id: 7 });
  await fireEvent.changeText(screen.getByLabelText('Tags'), 'a, b, ');
  expect(onChange).toHaveBeenLastCalledWith({ ...value, tags: 'a, b, ' });
  await fireEvent.press(screen.getByRole('radio', { name: 'In progress' }));
  expect(onChange).toHaveBeenLastCalledWith({ ...value, status: 'in_progress' });
});

test('read only changes nothing', async () => {
  const onChange = await setup({ readOnly: true });
  await fireEvent.press(screen.getByRole('radio', { name: 'Assignee owner@example.com' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Milestone Beta' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Done' }));
  expect(onChange).not.toHaveBeenCalled();
  expect(screen.getByLabelText('Tags').props.editable).toBe(false);
  expect(screen.getByLabelText('Title').props.editable).toBe(false);
});

test('with no members or milestones only the empty choices are offered', async () => {
  await setup({ members: [], milestones: [] });
  expect(screen.getByRole('radio', { name: 'Assignee: nobody' })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Milestone: none' })).toBeTruthy();
  expect(screen.queryByRole('radio', { name: /^Assignee [a-z]/ })).toBeNull();
});
