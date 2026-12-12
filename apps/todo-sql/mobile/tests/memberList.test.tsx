import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { MemberList } from '../src/components/MemberList';
import { ApiError } from '../src/http';
import * as teamApi from '../src/teamApi';

jest.mock('../src/teamApi');
const api = jest.mocked(teamApi);
const members = [
  { user_id: 1, email: 'owner@example.com', role: 'owner' as const },
  { user_id: 2, email: 'view@example.com', role: 'viewer' as const },
];

beforeEach(() => {
  jest.resetAllMocks();
  api.listMembers.mockResolvedValue(members);
});

test('lists members with their roles for everybody', async () => {
  await render(<MemberList projectId={4} role="viewer" />);
  expect(await screen.findByText('owner@example.com')).toBeTruthy();
  expect(screen.getByRole('header', { name: 'Team' })).toBeTruthy();
  expect(screen.getByText('Owner')).toBeTruthy();
  expect(screen.getByText('Viewer')).toBeTruthy();
  expect(api.listMembers).toHaveBeenCalledWith(4);
});

test.each(['member', 'viewer'] as const)('a %s sees no controls', async (role) => {
  await render(<MemberList projectId={4} role={role} />);
  await screen.findByText('owner@example.com');
  expect(screen.queryByLabelText('Member email')).toBeNull();
  expect(screen.queryByRole('button', { name: 'Add member' })).toBeNull();
  expect(screen.queryByRole('button', { name: /^Remove / })).toBeNull();
  expect(screen.queryByRole('radio')).toBeNull();
});

test('a failed load shows the full message', async () => {
  api.listMembers.mockRejectedValue(new Error('GET http://h:8000/projects/4/members failed: Network request failed'));
  await render(<MemberList projectId={4} role="owner" />);
  expect(await screen.findByText(/members failed/)).toBeTruthy();
});

test('a manager adds a member with a role; Owner is not offered', async () => {
  api.addMember.mockResolvedValue({ user_id: 3, email: 'new@example.com', role: 'viewer' });
  await render(<MemberList projectId={4} role="manager" />);
  await screen.findByText('owner@example.com');
  expect(screen.queryByRole('radio', { name: 'Owner' })).toBeNull();
  expect(screen.getByRole('radio', { name: 'Member', selected: true })).toBeTruthy();
  await fireEvent.changeText(screen.getByLabelText('Member email'), '  new@example.com ');
  await fireEvent.press(screen.getByRole('radio', { name: 'Viewer' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Add member' }));
  await waitFor(() => expect(api.addMember).toHaveBeenCalledWith(4, 'new@example.com', 'viewer'));
  expect(await screen.findByText('new@example.com')).toBeTruthy();
  expect(screen.getByLabelText('Member email').props.value).toBe('');
});

test('an owner can offer the Owner role', async () => {
  await render(<MemberList projectId={4} role="owner" />);
  await screen.findByText('owner@example.com');
  expect(screen.getByRole('radio', { name: 'Owner' })).toBeTruthy();
});

test('a blank email adds nothing', async () => {
  await render(<MemberList projectId={4} role="owner" />);
  await screen.findByText('owner@example.com');
  await fireEvent.press(screen.getByRole('button', { name: 'Add member' }));
  expect(await screen.findByText('An email is needed.')).toBeTruthy();
  expect(api.addMember).not.toHaveBeenCalled();
});

test('a rejected add shows the server message and keeps the email', async () => {
  api.addMember.mockRejectedValue(new ApiError('POST /projects/4/members failed: No such user', 'No such user', 404));
  await render(<MemberList projectId={4} role="owner" />);
  await screen.findByText('owner@example.com');
  await fireEvent.changeText(screen.getByLabelText('Member email'), 'nobody@example.com');
  await fireEvent.press(screen.getByRole('button', { name: 'Add member' }));
  expect(await screen.findByText('No such user')).toBeTruthy();
  expect(screen.getByLabelText('Member email').props.value).toBe('nobody@example.com');
});

test('changing a role calls the server and shows the new choice', async () => {
  api.setMemberRole.mockResolvedValue({ user_id: 2, email: 'view@example.com', role: 'manager' });
  await render(<MemberList projectId={4} role="owner" />);
  await screen.findByText('view@example.com');
  await fireEvent.press(screen.getByRole('radio', { name: 'Manager view@example.com' }));
  await waitFor(() => expect(api.setMemberRole).toHaveBeenCalledWith(4, 2, 'manager'));
  expect(await screen.findByRole('radio', { name: 'Manager view@example.com', selected: true })).toBeTruthy();
});

test('removing a member calls the server and drops the row', async () => {
  api.removeMember.mockResolvedValue();
  await render(<MemberList projectId={4} role="owner" />);
  await screen.findByText('view@example.com');
  await fireEvent.press(screen.getByRole('button', { name: 'Remove view@example.com' }));
  await waitFor(() => expect(api.removeMember).toHaveBeenCalledWith(4, 2));
  await waitFor(() => expect(screen.queryByText('view@example.com')).toBeNull());
});

test('a refused remove shows the message and keeps the row', async () => {
  api.removeMember.mockRejectedValue(new ApiError('DELETE failed: A project needs an owner', 'A project needs an owner', 409));
  await render(<MemberList projectId={4} role="owner" />);
  await screen.findByText('owner@example.com');
  await fireEvent.press(screen.getByRole('button', { name: 'Remove owner@example.com' }));
  expect(await screen.findByText('A project needs an owner')).toBeTruthy();
  expect(screen.getByText('owner@example.com')).toBeTruthy();
});
