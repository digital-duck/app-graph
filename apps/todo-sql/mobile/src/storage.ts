import * as SecureStore from 'expo-secure-store';

const TOKEN_KEY = 'access_token';

let cachedToken: string | null = null;

export async function loadToken(): Promise<string | null> {
  cachedToken = await SecureStore.getItemAsync(TOKEN_KEY);
  return cachedToken;
}

export function getToken(): string | null {
  return cachedToken;
}

export async function saveToken(token: string): Promise<void> {
  await SecureStore.setItemAsync(TOKEN_KEY, token);
  cachedToken = token;
}

export async function clearToken(): Promise<void> {
  cachedToken = null;
  await SecureStore.deleteItemAsync(TOKEN_KEY);
}