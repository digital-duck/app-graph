import { act, fireEvent, screen } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import * as authApi from '../src/authApi';
import { ApiError } from '../src/http';
import { listPersonalTasks } from '../src/tasksApi';
import { SESSION_ENDED } from '../src/auth';
import * as storage from '../src/storage';

jest.mock('../src/storage');
jest.mock('../src/authApi', () => ({ login: jest.fn(), getMe: jest.fn().mockResolvedValue({ id: 1, email: 'me@example.com' }) }));

const store = jest.mocked(storage);
const login = jest.mocked(authApi.login);

beforeEach(() => {
  jest.resetAllMocks();
  store.loadToken.mockResolvedValue(null);
  store.saveToken.mockResolvedValue();
  store.clearToken.mockResolvedValue();
});

const start = () => renderRouter('./src/app');

test('with no stored token the app opens on the sign-in screen', async () => {
  await start();
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
  expect(screen.queryByText('My tasks')).toBeNull();
});

test('a restart with a stored token lands on the tasks screen', async () => {
  store.loadToken.mockResolvedValue('stored');
  await start();
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(screen.queryByPlaceholderText('Email')).toBeNull();
});

async function signIn(email = ' me@x.co ', password = 'secret12') {
  await fireEvent.changeText(await screen.findByPlaceholderText('Email'), email);
  await fireEvent.changeText(screen.getByPlaceholderText('Password'), password);
  await fireEvent.press(screen.getByRole('button', { name: 'Sign in' }));
}

test('correct credentials store the token and show the tasks screen', async () => {
  login.mockResolvedValue('new-token');
  await start();
  await signIn();
  expect(await screen.findByText('My tasks')).toBeTruthy();
  expect(login).toHaveBeenCalledWith('me@x.co', 'secret12');
  expect(store.saveToken).toHaveBeenCalledWith('new-token');
});

test('wrong credentials show the server message, stay on sign-in and store nothing', async () => {
  login.mockRejectedValue(new ApiError('POST ... failed: Wrong email or password', 'Wrong email or password', 401));
  await start();
  await signIn();
  expect(await screen.findByText('Wrong email or password')).toBeTruthy();
  expect(screen.getByPlaceholderText('Email')).toBeTruthy();
  expect(store.saveToken).not.toHaveBeenCalled();
});

test('an unreachable server shows the address that was tried', async () => {
  login.mockRejectedValue(new ApiError('POST http://10.0.0.5:8000/auth/login failed: Network request failed', 'Network request failed'));
  await start();
  await signIn();
  expect(await screen.findByText(/http:\/\/10\.0\.0\.5:8000\/auth\/login/)).toBeTruthy();
});

test('an empty email or password sends no request', async () => {
  await start();
  await signIn('', 'secret12');
  expect(await screen.findByText('Enter your email and password.')).toBeTruthy();
  await signIn('me@x.co', '');
  expect(login).not.toHaveBeenCalled();
});

test('signing out (Logoff) removes the token and shows the sign-in screen', async () => {
  store.loadToken.mockResolvedValue('stored');
  await start();
  await fireEvent.press(await screen.findByText('Logoff'));
  expect(await screen.findByPlaceholderText('Email')).toBeTruthy();
  expect(store.clearToken).toHaveBeenCalled();
});

test('a 401 on a signed-in call returns to sign-in with the session-ended message', async () => {
  store.loadToken.mockResolvedValue('stored');
  // the tasks screen's own first load succeeds; the next call is the one the server rejects
  globalThis.fetch = jest
    .fn()
    .mockResolvedValueOnce({ ok: true, status: 200, json: async () => [] })
    .mockResolvedValue({ ok: false, status: 401, json: async () => ({ detail: 'Not authenticated' }) }) as unknown as typeof fetch;
  await start();
  await screen.findByText('My tasks');
  await act(async () => void (await listPersonalTasks().catch(() => undefined)));
  expect(await screen.findByText(SESSION_ENDED)).toBeTruthy();
  expect(store.clearToken).toHaveBeenCalled();
});
