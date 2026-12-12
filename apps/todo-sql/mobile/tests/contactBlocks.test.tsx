import { fireEvent, render, screen } from '@testing-library/react-native';
import { useState } from 'react';

import { ContactFields, type ContactValue } from '../src/components/ContactFields';
import { ContactRow } from '../src/components/ContactRow';
import type { Contact } from '../src/contactsApi';

const contact = (over: Partial<Contact> = {}): Contact => ({
  id: 1, owner_id: 1, project_id: null, project_name: null, kind: 'person', name: 'Ada Lovelace', organisation: '', job_title: '',
  notes: '', details: [], tags: [], tasks: [], linked_notes: [], created_at: '', updated_at: '', can_edit: true, ...over });

describe('ContactRow', () => {
  test('shows name, kind and Personal, and opens on press', async () => {
    const onOpen = jest.fn();
    await render(<ContactRow contact={contact()} onOpen={onOpen} />);
    expect(screen.getByText('Ada Lovelace')).toBeTruthy();
    expect(screen.getByText('Kind: person')).toBeTruthy();
    expect(screen.getByText('Personal')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Open Ada Lovelace' }));
    expect(onOpen).toHaveBeenCalled();
  });

  test('shows organisation, job title, project and tags when there are some', async () => {
    await render(<ContactRow contact={contact({ organisation: 'Analytical Engines', job_title: 'Programmer', project_id: 2,
      project_name: 'Alpha', tags: ['vip', 'uk'] })} onOpen={jest.fn()} />);
    expect(screen.getByText('Analytical Engines')).toBeTruthy();
    expect(screen.getByText('Programmer')).toBeTruthy();
    expect(screen.getByText('Alpha')).toBeTruthy();
    expect(screen.queryByText('Personal')).toBeNull();
    expect(screen.getByText('Tags: vip, uk')).toBeTruthy();
  });

  test('no tags text without tags', async () => {
    await render(<ContactRow contact={contact()} onOpen={jest.fn()} />);
    expect(screen.queryByText(/^Tags:/)).toBeNull();
  });
});

describe('ContactFields', () => {
  const empty: ContactValue = { kind: 'person', name: '', organisation: '', job_title: '', notes: '', tags: '', details: [] };
  const Harness = ({ start = empty, onValue }: { start?: ContactValue; onValue?: (v: ContactValue) => void }) => {
    const [v, setV] = useState(start);
    return <ContactFields value={v} onChange={(n) => { setV(n); onValue?.(n); }} />;
  };

  test('two kind radios; pressing one changes the kind', async () => {
    const seen: ContactValue[] = [];
    await render(<Harness onValue={(v) => seen.push(v)} />);
    expect(screen.getByRole('radio', { name: 'Kind person', selected: true })).toBeTruthy();
    await fireEvent.press(screen.getByRole('radio', { name: 'Kind organisation' }));
    expect(seen.at(-1)?.kind).toBe('organisation');
  });

  test('each text input changes only its own field', async () => {
    const seen: ContactValue[] = [];
    await render(<Harness onValue={(v) => seen.push(v)} />);
    await fireEvent.changeText(screen.getByLabelText('Name'), 'N');
    await fireEvent.changeText(screen.getByLabelText('Organisation'), 'O');
    await fireEvent.changeText(screen.getByLabelText('Job title'), 'J');
    await fireEvent.changeText(screen.getByLabelText('Notes'), 'Z');
    await fireEvent.changeText(screen.getByLabelText('Tags'), 'a, b');
    expect(seen.at(-1)).toEqual({ kind: 'person', name: 'N', organisation: 'O', job_title: 'J', notes: 'Z', tags: 'a, b', details: [] });
  });

  test('Add detail appends an empty email detail', async () => {
    const seen: ContactValue[] = [];
    await render(<Harness onValue={(v) => seen.push(v)} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Add detail' }));
    expect(seen.at(-1)?.details).toEqual([{ kind: 'email', label: '', value: '' }]);
    expect(screen.getByRole('radio', { name: 'Detail 1 kind email', selected: true })).toBeTruthy();
  });

  test('a detail row edits its kind, label and value, and can be removed', async () => {
    const start = { ...empty, details: [{ kind: 'email' as const, label: 'work', value: 'a@x.io' }, { kind: 'phone' as const, label: '', value: '123' }] };
    const seen: ContactValue[] = [];
    await render(<Harness start={start} onValue={(v) => seen.push(v)} />);
    expect(screen.getAllByRole('radio', { name: /^Detail 2 kind/ })).toHaveLength(4);
    await fireEvent.press(screen.getByRole('radio', { name: 'Detail 2 kind address' }));
    await fireEvent.changeText(screen.getByLabelText('Detail 2 label'), 'home');
    await fireEvent.changeText(screen.getByLabelText('Detail 2 value'), '1 Main St');
    expect(seen.at(-1)?.details).toEqual([
      { kind: 'email', label: 'work', value: 'a@x.io' }, { kind: 'address', label: 'home', value: '1 Main St' }]);
    await fireEvent.press(screen.getByRole('button', { name: 'Remove detail 1' }));
    expect(seen.at(-1)?.details).toEqual([{ kind: 'address', label: 'home', value: '1 Main St' }]);
  });
});
