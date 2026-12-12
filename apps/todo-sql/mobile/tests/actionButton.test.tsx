import { fireEvent, render, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { ActionButton } from '../src/components/ActionButton';

test('a button named by its label that calls onPress', async () => {
  const onPress = jest.fn();
  await render(<ActionButton label="Back" onPress={onPress} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
  expect(onPress).toHaveBeenCalledTimes(1);
});

test('has a blue background', async () => {
  await render(<ActionButton label="Tasks" onPress={jest.fn()} />);
  const style = StyleSheet.flatten(screen.getByRole('button', { name: 'Tasks' }).props.style);
  expect(style.backgroundColor).toBe('#2563eb');
});
