import * as SecureStore from 'expo-secure-store';

import { clearToken, getToken, loadToken, saveToken } from '../src/storage';

jest.mock('expo-secure-store', () => {
  const items = new Map<string, string>();
  return {
    getItemAsync: jest.fn(async (k: string) => items.get(k) ?? null),
    setItemAsync: jest.fn(async (k: string, v: string) => void items.set(k, v)),
    deleteItemAsync: jest.fn(async (k: string) => void items.delete(k)),
  };
});

test('saves the token to secure storage and memory', async () => {
  await saveToken('abc');
  expect(SecureStore.setItemAsync).toHaveBeenCalledWith('access_token', 'abc');
  expect(getToken()).toBe('abc');
});

test('loads a stored token into memory at start-up', async () => {
  await clearToken();
  await SecureStore.setItemAsync('access_token', 'stored');
  expect(getToken()).toBeNull();
  expect(await loadToken()).toBe('stored');
  expect(getToken()).toBe('stored');
});

test('clears the token from secure storage and memory', async () => {
  await saveToken('abc');
  await clearToken();
  expect(SecureStore.deleteItemAsync).toHaveBeenCalledWith('access_token');
  expect(getToken()).toBeNull();
  expect(await loadToken()).toBeNull();
});
