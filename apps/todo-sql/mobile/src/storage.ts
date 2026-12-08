// The access token: kept in the device's secure storage, mirrored in memory so the API client can read it at once.
import * as SecureStore from 'expo-secure-store';

const KEY = 'access_token';
let current: string | null = null;

/** Read the stored token into memory. Call once at start-up. */
export async function loadToken(): Promise<string | null> {
  current = await SecureStore.getItemAsync(KEY);
  return current;
}

export const getToken = (): string | null => current;

export async function saveToken(token: string): Promise<void> {
  await SecureStore.setItemAsync(KEY, token);
  current = token;
}

export async function clearToken(): Promise<void> {
  current = null;
  await SecureStore.deleteItemAsync(KEY);
}
