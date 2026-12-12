import { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { fireEvent, render, screen } from '@testing-library/react-native';

import { DueDateField } from '../src/components/DueDateField';

jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));

const open = jest.mocked(DateTimePickerAndroid.open);
beforeEach(() => open.mockReset());

test('no date: says so and offers no Clear', async () => {
  await render(<DueDateField value={null} onChange={jest.fn()} />);
  expect(screen.getByText('No due date')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Clear due date' })).toBeNull();
});

test('a date is shown with a Clear button that clears it', async () => {
  const onChange = jest.fn();
  await render(<DueDateField value="2026-12-31" onChange={onChange} />);
  expect(screen.getByText('2026-12-31')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Clear due date' }));
  expect(onChange).toHaveBeenCalledWith(null);
});

test('Pick date opens the date dialog on the current value and reports the chosen day as YYYY-MM-DD', async () => {
  const onChange = jest.fn();
  open.mockImplementation(({ onChange: picked }) => picked?.({ type: 'set' } as never, new Date(2026, 11, 25, 23, 30)));
  await render(<DueDateField value="2026-12-31" onChange={onChange} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Pick due date' }));
  expect(open).toHaveBeenCalledWith(expect.objectContaining({ mode: 'date', value: new Date(2026, 11, 31) }));
  expect(onChange).toHaveBeenCalledWith('2026-12-25');
});

test('dismissing the dialog changes nothing', async () => {
  const onChange = jest.fn();
  open.mockImplementation(({ onChange: picked }) => picked?.({ type: 'dismissed' } as never, new Date(2026, 11, 25)));
  await render(<DueDateField value={null} onChange={onChange} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Pick due date' }));
  expect(onChange).not.toHaveBeenCalled();
});

test('a label changes the words and the accessibility labels', async () => {
  const onChange = jest.fn();
  await render(<DueDateField value="2026-01-05" onChange={onChange} label="start date" />);
  await fireEvent.press(screen.getByRole('button', { name: 'Clear start date' }));
  expect(onChange).toHaveBeenCalledWith(null);
  expect(screen.getByRole('button', { name: 'Pick start date' })).toBeTruthy();
  await render(<DueDateField value={null} onChange={onChange} label="start date" />);
  expect(screen.getByText('No start date')).toBeTruthy();
});
