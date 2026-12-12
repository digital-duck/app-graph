import { fireEvent, render, screen } from '@testing-library/react-native';

import { ScopeFilter, TagFilter, scopeQuery } from '../src/components/ListFilters';

test('scopeQuery maps each scope to its query', () => {
  expect(scopeQuery({ type: 'all' })).toEqual({});
  expect(scopeQuery({ type: 'personal' })).toEqual({ personal: true });
  expect(scopeQuery({ type: 'project', id: 4 })).toEqual({ project_id: 4 });
});

describe('ScopeFilter', () => {
  const projects = [{ id: 4, name: 'Alpha' }, { id: 5, name: 'Beta' }];

  test('All, Personal and one radio per project, the current one selected', async () => {
    await render(<ScopeFilter projects={projects} value={{ type: 'project', id: 5 }} onChange={jest.fn()} />);
    expect(screen.getAllByRole('radio')).toHaveLength(4);
    expect(screen.getByRole('radio', { name: 'Scope: Beta', selected: true })).toBeTruthy();
    expect(screen.getByRole('radio', { name: 'Scope: All', selected: false })).toBeTruthy();
  });

  test('pressing a choice reports its scope', async () => {
    const onChange = jest.fn();
    await render(<ScopeFilter projects={projects} value={{ type: 'all' }} onChange={onChange} />);
    await fireEvent.press(screen.getByRole('radio', { name: 'Scope: Personal' }));
    expect(onChange).toHaveBeenLastCalledWith({ type: 'personal' });
    await fireEvent.press(screen.getByRole('radio', { name: 'Scope: Alpha' }));
    expect(onChange).toHaveBeenLastCalledWith({ type: 'project', id: 4 });
    await fireEvent.press(screen.getByRole('radio', { name: 'Scope: All' }));
    expect(onChange).toHaveBeenLastCalledWith({ type: 'all' });
  });
});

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
