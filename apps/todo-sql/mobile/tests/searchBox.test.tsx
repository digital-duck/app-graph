import { fireEvent, render, screen } from '@testing-library/react-native';

import { SearchBox } from '../src/components/SearchBox';

test('shows a magnifier emoji beside the input, which has the placeholder as its label', async () => {
  await render(<SearchBox value="" onChangeText={jest.fn()} placeholder="Search tasks" />);
  expect(screen.getByText('🔍')).toBeTruthy();
  expect(screen.getByPlaceholderText('Search tasks')).toBeTruthy();
  expect(screen.getByLabelText('Search tasks')).toBeTruthy();
});

test('is controlled: shows the value and reports typing', async () => {
  const onChangeText = jest.fn();
  await render(<SearchBox value="milk" onChangeText={onChangeText} placeholder="Search tasks" />);
  expect(screen.getByLabelText('Search tasks').props.value).toBe('milk');
  await fireEvent.changeText(screen.getByLabelText('Search tasks'), 'bread');
  expect(onChangeText).toHaveBeenCalledWith('bread');
});

test('does not capitalise or autocorrect', async () => {
  await render(<SearchBox value="" onChangeText={jest.fn()} placeholder="Search notes" />);
  const input = screen.getByLabelText('Search notes');
  expect(input.props.autoCapitalize).toBe('none');
  expect(input.props.autoCorrect).toBe(false);
});

test('the magnifier comes after the input, at its right', async () => {
  await render(<SearchBox value="" onChangeText={jest.fn()} placeholder="Search tasks" />);
  const tree = JSON.stringify(screen.toJSON());
  expect(tree.indexOf('Search tasks')).toBeGreaterThan(-1);
  expect(tree.indexOf('Search tasks')).toBeLessThan(tree.indexOf('🔍'));
});
