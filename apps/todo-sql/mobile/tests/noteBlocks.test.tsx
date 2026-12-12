import { fireEvent, render, screen } from '@testing-library/react-native';
import { useState } from 'react';

import { NoteFields, type NoteValue } from '../src/components/NoteFields';
import { NoteRow } from '../src/components/NoteRow';
import type { Note } from '../src/notesApi';

const note = (over: Partial<Note> = {}): Note => ({
  id: 1, owner_id: 1, owner_email: 'o@example.com', project_id: null, project_name: null, kind: 'article', title: 'Rust ownership',
  body: 'short body', url: null, author: '', tags: [], created_at: '', updated_at: '', can_edit: true, ...over });

describe('NoteRow', () => {
  test('shows title, kind and Personal, and opens on press', async () => {
    const onOpen = jest.fn();
    await render(<NoteRow note={note()} onOpen={onOpen} />);
    expect(screen.getByText('Rust ownership')).toBeTruthy();
    expect(screen.getByText('Kind: article')).toBeTruthy();
    expect(screen.getByText('Personal')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Open Rust ownership' }));
    expect(onOpen).toHaveBeenCalled();
  });

  test('shows the project name and the tags when there are some', async () => {
    await render(<NoteRow note={note({ project_id: 2, project_name: 'Alpha', tags: ['rust', 'mem'] })} onOpen={jest.fn()} />);
    expect(screen.getByText('Alpha')).toBeTruthy();
    expect(screen.queryByText('Personal')).toBeNull();
    expect(screen.getByText('Tags: rust, mem')).toBeTruthy();
  });

  test('no tags text without tags; a long body is cut to 120 characters with dots', async () => {
    await render(<NoteRow note={note({ body: 'x'.repeat(200) })} onOpen={jest.fn()} />);
    expect(screen.queryByText(/^Tags:/)).toBeNull();
    expect(screen.getByText('x'.repeat(120) + '...')).toBeTruthy();
  });
});

describe('NoteFields', () => {
  const empty: NoteValue = { kind: 'note', title: '', body: '', url: '', author: '', tags: '' };
  const Harness = ({ onValue }: { onValue?: (v: NoteValue) => void }) => {
    const [v, setV] = useState(empty);
    return <NoteFields value={v} onChange={(n) => { setV(n); onValue?.(n); }} />;
  };

  test('five kind radios, the current one selected, pressing one changes it', async () => {
    const seen: NoteValue[] = [];
    await render(<Harness onValue={(v) => seen.push(v)} />);
    expect(screen.getAllByRole('radio')).toHaveLength(5);
    expect(screen.getByRole('radio', { name: 'Kind note', selected: true })).toBeTruthy();
    await fireEvent.press(screen.getByRole('radio', { name: 'Kind video' }));
    expect(seen.at(-1)?.kind).toBe('video');
    expect(screen.getByRole('radio', { name: 'Kind video', selected: true })).toBeTruthy();
  });

  test('each text input changes only its own field', async () => {
    const seen: NoteValue[] = [];
    await render(<Harness onValue={(v) => seen.push(v)} />);
    await fireEvent.changeText(screen.getByLabelText('Title'), 'T');
    await fireEvent.changeText(screen.getByLabelText('Body'), 'B');
    await fireEvent.changeText(screen.getByLabelText('Url'), 'https://x.io');
    await fireEvent.changeText(screen.getByLabelText('Author'), 'Me');
    await fireEvent.changeText(screen.getByLabelText('Tags'), 'a, b');
    expect(seen.at(-1)).toEqual({ kind: 'note', title: 'T', body: 'B', url: 'https://x.io', author: 'Me', tags: 'a, b' });
  });
});
