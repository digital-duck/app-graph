import { fireEvent, render, screen } from '@testing-library/react-native';

import { TagFilter } from '../src/components/ListFilters';

describe('TagFilter', () => {
  test('renders nothing without tags', async () => {
    await render(<TagFilter tags={[]} value={null} onChange={jest.fn()} />);
    expect(screen.queryAllByRole('radio')).toHaveLength(0);
  });

  test('All tags and one radio per tag; pressing reports the tag or null', async () => {
    const onChange = jest.fn();
    await render(<TagFilter tags={['ideas', 'rust']} value="rust" onChange={onChange} />);
    expect(screen.getByRole('radio', { name: 'Tag: rust', selected: true })).toBeTruthy();
    await fireEvent.press(screen.getByRole('radio', { name: 'Tag: ideas' }));
    expect(onChange).toHaveBeenLastCalledWith('ideas');
    await fireEvent.press(screen.getByRole('radio', { name: 'Tag: all' }));
    expect(onChange).toHaveBeenLastCalledWith(null);
  });

  test('All tags is selected when there is no tag', async () => {
    await render(<TagFilter tags={['ideas']} value={null} onChange={jest.fn()} />);
    expect(screen.getByRole('radio', { name: 'Tag: all', selected: true })).toBeTruthy();
  });
});
