import { fireEvent, render, screen } from '@testing-library/react-native';

import { TagFilter } from '../src/components/ListFilters';

test('renders nothing without tags', async () => {
  await render(<TagFilter tags={[]} value={null} onChange={jest.fn()} />);
  expect(screen.queryByRole('button', { name: 'Tag' })).toBeNull();
});

test('a Tag dropdown showing All tags, or the chosen tag', async () => {
  const { rerender } = await render(<TagFilter tags={['ideas', 'rust']} value={null} onChange={jest.fn()} />);
  expect(screen.getByText('Tag: All tags ▾')).toBeTruthy();
  await rerender(<TagFilter tags={['ideas', 'rust']} value="rust" onChange={jest.fn()} />);
  expect(screen.getByText('Tag: rust ▾')).toBeTruthy();
});

test('choosing a tag reports it, All tags reports null', async () => {
  const onChange = jest.fn();
  await render(<TagFilter tags={['ideas', 'rust']} value="rust" onChange={onChange} />);
  await fireEvent.press(screen.getByRole('button', { name: 'Tag' }));
  for (const name of ['All tags', 'ideas', 'rust']) expect(screen.getByRole('radio', { name })).toBeTruthy();
  await fireEvent.press(screen.getByRole('radio', { name: 'ideas' }));
  expect(onChange).toHaveBeenLastCalledWith('ideas');
  await fireEvent.press(screen.getByRole('button', { name: 'Tag' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'All tags' }));
  expect(onChange).toHaveBeenLastCalledWith(null);
});
