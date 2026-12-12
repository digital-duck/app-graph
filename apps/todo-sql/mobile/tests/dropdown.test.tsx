import { fireEvent, render, screen } from '@testing-library/react-native';

import { Dropdown } from '../src/components/Dropdown';

const options = [{ value: '', label: 'All' }, { value: 'a', label: 'Alpha' }, { value: 'b', label: 'Beta' }];

test('shows the label and the current choice, with the list closed', async () => {
  await render(<Dropdown label="Status" options={options} value="a" onChange={jest.fn()} />);
  expect(screen.getByRole('button', { name: 'Status' })).toBeTruthy();
  expect(screen.getByText('Status: Alpha ▾')).toBeTruthy();
  expect(screen.queryByRole('radio')).toBeNull();
});

test('an unknown value shows the first choice', async () => {
  await render(<Dropdown label="Status" options={options} value="zzz" onChange={jest.fn()} />);
  expect(screen.getByText('Status: All ▾')).toBeTruthy();
});

test('opening lists every choice with the current one selected', async () => {
  await render(<Dropdown label="Status" options={options} value="b" onChange={jest.fn()} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Status' }));
  for (const name of ['All', 'Alpha', 'Beta']) expect(screen.getByRole('radio', { name })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Beta', selected: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'Alpha', selected: false })).toBeTruthy();
});

test('choosing reports the value and closes the list', async () => {
  const onChange = jest.fn();
  await render(<Dropdown label="Status" options={options} value="" onChange={onChange} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Status' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Alpha' }));
  expect(onChange).toHaveBeenCalledWith('a');
  expect(screen.queryByRole('radio')).toBeNull();
});

test('the backdrop closes the list and changes nothing', async () => {
  const onChange = jest.fn();
  await render(<Dropdown label="Status" options={options} value="" onChange={onChange} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Status' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Close Status' }));
  expect(screen.queryByRole('radio')).toBeNull();
  expect(onChange).not.toHaveBeenCalled();
});
