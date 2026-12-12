import { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { fireEvent, render, screen } from '@testing-library/react-native';

import { ProjectForm } from '../src/components/ProjectForm';

jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));

const initial = { name: 'Alpha', description: 'first', status: 'on_hold' as const, start_date: '2026-01-05', due_date: null };
const setup = async (props: Partial<React.ComponentProps<typeof ProjectForm>> = {}) => {
  const onSave = jest.fn();
  const onCancel = jest.fn();
  await render(<ProjectForm submitLabel="Create project" onSave={onSave} onCancel={onCancel} {...props} />);
  return { onSave, onCancel };
};
const submit = (name = 'Create project') => fireEvent.press(screen.getByRole('button', { name }));

test('starts empty with Active chosen when there is no initial project', async () => {
  await setup();
  expect(screen.getByLabelText('Name').props.value).toBe('');
  expect(screen.getByRole('radio', { name: 'Active', selected: true })).toBeTruthy();
  expect(screen.getByText('No start date')).toBeTruthy();
  expect(screen.getByText('No due date')).toBeTruthy();
});

test('starts from the initial project', async () => {
  await setup({ initial, submitLabel: 'Save' });
  expect(screen.getByDisplayValue('Alpha')).toBeTruthy();
  expect(screen.getByDisplayValue('first')).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'On hold', selected: true })).toBeTruthy();
  expect(screen.getByText('2026-01-05')).toBeTruthy();
  expect(screen.getByText('No due date')).toBeTruthy();
});

test('a blank name calls nothing and says a name is needed', async () => {
  const { onSave } = await setup();
  await fireEvent.changeText(screen.getByLabelText('Name'), '   ');
  await submit();
  expect(onSave).not.toHaveBeenCalled();
  expect(screen.getByText('A name is needed.')).toBeTruthy();
});

test('saves the trimmed fields, the chosen status and the picked dates', async () => {
  jest.mocked(DateTimePickerAndroid.open).mockImplementation(({ onChange }) => onChange?.({ type: 'set' } as never, new Date(2026, 5, 1)));
  const { onSave } = await setup();
  await fireEvent.changeText(screen.getByLabelText('Name'), '  Beta ');
  await fireEvent.changeText(screen.getByLabelText('Description'), ' second ');
  await fireEvent.press(screen.getByRole('radio', { name: 'Planned' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Pick start date' }));
  await submit();
  expect(onSave).toHaveBeenCalledTimes(1);
  expect(onSave).toHaveBeenCalledWith({ name: 'Beta', description: 'second', status: 'planned', start_date: '2026-06-01', due_date: null });
});

test('a date can be cleared', async () => {
  const { onSave } = await setup({ initial, submitLabel: 'Save' });
  await fireEvent.press(screen.getByRole('button', { name: 'Clear start date' }));
  await submit('Save');
  expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ start_date: null }));
});

test('shows an error given to it and keeps what was typed', async () => {
  await setup({ error: 'name too long', initial });
  expect(screen.getByText('name too long')).toBeTruthy();
  expect(screen.getByDisplayValue('Alpha')).toBeTruthy();
});

test('Cancel calls onCancel and nothing else', async () => {
  const { onSave, onCancel } = await setup();
  await fireEvent.press(screen.getByRole('button', { name: 'Cancel' }));
  expect(onCancel).toHaveBeenCalledTimes(1);
  expect(onSave).not.toHaveBeenCalled();
});
