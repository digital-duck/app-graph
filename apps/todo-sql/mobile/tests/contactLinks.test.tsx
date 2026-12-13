import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';
import { Alert, Text } from 'react-native';

import { ContactLinks } from '../src/components/ContactLinks';
import { ApiError } from '../src/http';
import * as api0 from '../src/linksApi';

const api = jest.mocked(api0);
const target = { type: 'note' as const, noteId: 5 };
const ref = (id: number, name: string, over: Partial<api0.ContactRef> = {}): api0.ContactRef => ({
  id, name, kind: 'person', organisation: '', email: null, phone: null, ...over });
const full = (over: Partial<api0.LinkList> = {}): api0.LinkList => ({
  can_link: true, items: [ref(1, 'Ada', { organisation: 'Engines', email: 'ada@x.io', phone: '123' })], candidates: [ref(2, 'Bo'), ref(3, 'Cy')], ...over });

beforeEach(() => {
  jest.resetAllMocks();
  api.listLinks.mockResolvedValue(full());
});
const Screen = () => <ContactLinks target={target} />;
const show = async () => {
  await renderRouter({ index: Screen, 'contact/[id]': () => <Text>Contact route</Text> }, { initialUrl: '/' });
  await screen.findByRole('header', { name: 'Contacts' });
};
const confirm = (label: string) =>
  jest.spyOn(Alert, 'alert').mockImplementation((_t, _m, b) => b?.find((x) => x.text === label)?.onPress?.());
const openPicker = async () => fireEvent.press(await screen.findByRole('button', { name: 'Link contact' }));
const choose = async (name: string) => {
  await fireEvent.press(screen.getByRole('button', { name: 'Contact' }));
  await fireEvent.press(screen.getByRole('radio', { name }));
};

test('lists the linked contacts with organisation, email and phone', async () => {
  await show();
  expect(api.listLinks).toHaveBeenCalledWith(target);
  expect(await screen.findByText('Ada')).toBeTruthy();
  expect(screen.getByText('Engines')).toBeTruthy();
  expect(screen.getByText('ada@x.io')).toBeTruthy();
  expect(screen.getByText('123')).toBeTruthy();
});

test('says so when nothing is linked', async () => {
  api.listLinks.mockResolvedValue(full({ items: [] }));
  await show();
  expect(await screen.findByText('No contacts linked.')).toBeTruthy();
});

test('a failed load shows the full message', async () => {
  api.listLinks.mockRejectedValue(new Error('GET http://h:8000/x failed: Network request failed'));
  await show();
  expect(await screen.findByText(/GET http:\/\/h:8000\/x failed/)).toBeTruthy();
});

test('tapping a linked contact opens its route', async () => {
  await show();
  await fireEvent.press(await screen.findByRole('button', { name: 'Open contact Ada' }));
  expect(await screen.findByText('Contact route')).toBeTruthy();
});

test('when linking is not allowed there is no + and no Unlink', async () => {
  api.listLinks.mockResolvedValue(full({ can_link: false, candidates: [] }));
  await show();
  expect(await screen.findByText('Ada')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Link contact' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Unlink Ada' })).toBeNull();
});

test('the + control shows and hides the picker row, which starts hidden', async () => {
  await show();
  await screen.findByText('Ada');
  expect(screen.queryByRole('button', { name: 'Link' })).toBeNull();
  await openPicker();
  expect(screen.getByText('Contact: Choose a contact ▾')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Link' })).toBeTruthy();
  await openPicker();
  expect(screen.queryByRole('button', { name: 'Link' })).toBeNull();
});

test('the picker offers the candidates; Link sends the chosen one and shows the answer', async () => {
  api.linkContact.mockResolvedValue(full({ items: [ref(1, 'Ada'), ref(2, 'Bo')], candidates: [ref(3, 'Cy')] }));
  await show();
  await openPicker();
  await fireEvent.press(screen.getByRole('button', { name: 'Contact' }));
  for (const n of ['Choose a contact', 'Bo', 'Cy']) expect(screen.getByRole('radio', { name: n })).toBeTruthy();
  await fireEvent.press(screen.getByRole('radio', { name: 'Bo' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Link' }));
  await waitFor(() => expect(api.linkContact).toHaveBeenCalledWith(target, 2));
  expect(await screen.findByRole('button', { name: 'Open contact Bo' })).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Link' })).toBeNull();
});

test('with no candidates the picker row explains why instead of offering an empty list', async () => {
  api.listLinks.mockResolvedValue(full({ candidates: [] }));
  await show();
  await openPicker();
  expect(screen.getByText('No contacts to link. Contacts must belong to the same project (or be personal, for a personal note).')).toBeTruthy();
});

test('with candidates that explanation is not shown', async () => {
  await show();
  await openPicker();
  expect(screen.queryByText(/No contacts to link/)).toBeNull();
});

test('Link with nothing chosen sends nothing', async () => {
  await show();
  await openPicker();
  await fireEvent.press(screen.getByRole('button', { name: 'Link' }));
  expect(api.linkContact).not.toHaveBeenCalled();
});

test('a 403 on Link shows its message, reloads, and the message stays', async () => {
  api.linkContact.mockRejectedValue(new ApiError('POST failed', 'Only writers can link', 403));
  await show();
  await openPicker();
  await choose('Bo');
  api.listLinks.mockClear();
  await fireEvent.press(screen.getByRole('button', { name: 'Link' }));
  await waitFor(() => expect(api.listLinks).toHaveBeenCalled());
  expect(await screen.findByText('Only writers can link')).toBeTruthy();
});

test('Unlink asks, then reloads without the contact', async () => {
  api.unlinkContact.mockResolvedValue(undefined);
  const spy = confirm('Unlink');
  await show();
  const un = await screen.findByRole('button', { name: 'Unlink Ada' });
  api.listLinks.mockResolvedValue(full({ items: [], candidates: [ref(1, 'Ada'), ref(2, 'Bo')] }));
  await fireEvent.press(un);
  expect(spy).toHaveBeenCalledWith('Unlink contact', 'Unlink "Ada"?', expect.any(Array));
  await waitFor(() => expect(api.unlinkContact).toHaveBeenCalledWith(target, 1));
  await waitFor(() => expect(screen.queryByText('Ada')).toBeNull());
});

test('Cancel in the confirmation unlinks nothing', async () => {
  confirm('Cancel');
  await show();
  await fireEvent.press(await screen.findByRole('button', { name: 'Unlink Ada' }));
  expect(api.unlinkContact).not.toHaveBeenCalled();
  expect(screen.getByText('Ada')).toBeTruthy();
});

test('a 404 on unlink shows its message and reloads', async () => {
  api.unlinkContact.mockRejectedValue(new ApiError('DELETE failed', 'That contact is not linked here', 404));
  confirm('Unlink');
  await show();
  const un = await screen.findByRole('button', { name: 'Unlink Ada' });
  api.listLinks.mockClear();
  await fireEvent.press(un);
  expect(await screen.findByText('That contact is not linked here')).toBeTruthy();
  await waitFor(() => expect(api.listLinks).toHaveBeenCalled());
});
