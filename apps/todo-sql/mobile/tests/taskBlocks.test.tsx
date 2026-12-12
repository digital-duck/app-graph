import { fireEvent, render, screen } from '@testing-library/react-native';
import { Text } from 'react-native';
import { Alert } from 'react-native';

import { TaskCoreFields } from '../src/components/TaskCoreFields';
import { TaskFilters } from '../src/components/TaskFilters';
import { TaskRow } from '../src/components/TaskRow';

jest.mock('@react-native-community/datetimepicker', () => ({ DateTimePickerAndroid: { open: jest.fn() } }));

const row = (over = {}) => ({ id: 1, title: 'Buy milk', status: 'backlog' as const, priority: 2, due_date: null as string | null, ...over });
const handlers = () => ({ onToggle: jest.fn(), onOpen: jest.fn(), onDelete: jest.fn() });

const pick = async (dropdown: string, option: string) => {
  await fireEvent.press(screen.getByRole('button', { name: dropdown }));
  await fireEvent.press(screen.getByRole('radio', { name: option }));
};

describe('TaskRow', () => {
  test('shows title, priority and, when set, the due date', async () => {
    await render(<TaskRow task={row({ priority: 1, due_date: '2999-12-31' })} {...handlers()} />);
    expect(screen.getByText('Buy milk')).toBeTruthy();
    expect(screen.getByText('High priority')).toBeTruthy();
    expect(screen.getByText('Due 2999-12-31')).toBeTruthy();
    expect(screen.queryByText('Overdue')).toBeNull();
  });

  test('says Overdue for an unfinished task past its date', async () => {
    await render(<TaskRow task={row({ due_date: '2000-01-01' })} {...handlers()} />);
    expect(screen.getByText('Overdue')).toBeTruthy();
  });

  test('a done task is never overdue', async () => {
    await render(<TaskRow task={row({ status: 'done', due_date: '2000-01-01' })} {...handlers()} />);
    expect(screen.queryByText('Overdue')).toBeNull();
  });

  test('the checkbox shows done and toggles', async () => {
    const h = handlers();
    await render(<TaskRow task={row({ status: 'done' })} {...h} />);
    const box = screen.getByRole('checkbox', { name: 'Buy milk', checked: true });
    await fireEvent.press(box);
    expect(h.onToggle).toHaveBeenCalledWith(expect.objectContaining({ id: 1 }));
  });

  test('Edit opens the task', async () => {
    const h = handlers();
    await render(<TaskRow task={row()} {...h} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Edit Buy milk' }));
    expect(h.onOpen).toHaveBeenCalledTimes(1);
  });

  test('delete asks first and deletes only on Delete', async () => {
    const h = handlers();
    const spy = jest.spyOn(Alert, 'alert').mockImplementation(() => {});
    await render(<TaskRow task={row()} {...h} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Delete Buy milk' }));
    expect(spy).toHaveBeenCalledWith('Delete task', 'Delete "Buy milk"?', expect.any(Array));
    expect(h.onDelete).not.toHaveBeenCalled();
    spy.mock.calls[0][2]?.find((b) => b.text === 'Delete')?.onPress?.();
    expect(h.onDelete).toHaveBeenCalledTimes(1);
    spy.mockRestore();
  });

  test('read only: no delete, the checkbox changes nothing, Edit stays; extra is shown', async () => {
    const h = handlers();
    await render(<TaskRow task={row()} readOnly extra={<Text>Assigned to Sam</Text>} {...h} />);
    expect(screen.queryByRole('button', { name: 'Delete Buy milk' })).toBeNull();
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Buy milk' }));
    expect(h.onToggle).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Edit Buy milk' })).toBeTruthy();
    expect(screen.getByText('Assigned to Sam')).toBeTruthy();
  });
});

describe('TaskCoreFields', () => {
  const value = { title: 'Buy milk', description: 'two litres', status: 'in_progress' as const, priority: 3, due_date: '2026-01-05' };

  test('shows every field', async () => {
    await render(<TaskCoreFields value={value} onChange={jest.fn()} />);
    expect(screen.getByDisplayValue('Buy milk')).toBeTruthy();
    expect(screen.getByDisplayValue('two litres')).toBeTruthy();
    expect(screen.getByRole('radio', { name: 'In progress', selected: true })).toBeTruthy();
    expect(screen.getByRole('radio', { name: 'Low', selected: true })).toBeTruthy();
    expect(screen.getByText('2026-01-05')).toBeTruthy();
  });

  test('every change calls onChange with the whole value and one field replaced', async () => {
    const onChange = jest.fn();
    await render(<TaskCoreFields value={value} onChange={onChange} />);
    await fireEvent.changeText(screen.getByLabelText('Title'), 'Buy oat milk');
    expect(onChange).toHaveBeenLastCalledWith({ ...value, title: 'Buy oat milk' });
    await fireEvent.changeText(screen.getByLabelText('Description'), 'one litre');
    expect(onChange).toHaveBeenLastCalledWith({ ...value, description: 'one litre' });
    await fireEvent.press(screen.getByRole('radio', { name: 'Done' }));
    expect(onChange).toHaveBeenLastCalledWith({ ...value, status: 'done' });
    await fireEvent.press(screen.getByRole('radio', { name: 'High' }));
    expect(onChange).toHaveBeenLastCalledWith({ ...value, priority: 1 });
    await fireEvent.press(screen.getByRole('button', { name: 'Clear due date' }));
    expect(onChange).toHaveBeenLastCalledWith({ ...value, due_date: null });
  });

  test('read only: the inputs are not editable and nothing changes', async () => {
    const onChange = jest.fn();
    await render(<TaskCoreFields value={value} onChange={onChange} readOnly />);
    expect(screen.getByLabelText('Title').props.editable).toBe(false);
    expect(screen.getByLabelText('Description').props.editable).toBe(false);
    await fireEvent.press(screen.getByRole('radio', { name: 'Done' }));
    expect(onChange).not.toHaveBeenCalled();
  });
});

describe('TaskFilters', () => {
  test('shows the status choice and the switch', async () => {
    await render(<TaskFilters status={undefined} onStatusChange={jest.fn()} showDone={false} onShowDoneChange={jest.fn()} />);
    expect(screen.getByText('Status: All ▾')).toBeTruthy();
    expect(screen.queryByRole('radio', { name: 'Backlog' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Status' }));
    for (const name of ['All', 'Backlog', 'In progress', 'Done']) expect(screen.getByRole('radio', { name })).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Show done tasks', checked: false })).toBeTruthy();
  });

  test('choosing calls back; All means undefined; the switch flips', async () => {
    const onStatusChange = jest.fn();
    const onShowDoneChange = jest.fn();
    await render(<TaskFilters status="done" onStatusChange={onStatusChange} showDone onShowDoneChange={onShowDoneChange} />);
    expect(screen.getByText('Status: Done ▾')).toBeTruthy();
    await pick('Status', 'In progress');
    expect(onStatusChange).toHaveBeenLastCalledWith('in_progress');
    await pick('Status', 'All');
    expect(onStatusChange).toHaveBeenLastCalledWith(undefined);
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Show done tasks' }));
    expect(onShowDoneChange).toHaveBeenCalledWith(false);
  });

  test('renders its children after the standard controls', async () => {
    await render(<TaskFilters status={undefined} onStatusChange={jest.fn()} showDone={false} onShowDoneChange={jest.fn()}><Text>Assigned to me</Text></TaskFilters>);
    expect(screen.getByText('Assigned to me')).toBeTruthy();
  });
});
