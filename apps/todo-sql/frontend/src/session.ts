import { readonly, ref } from 'vue';

const STORAGE_KEY = 'pm.token';
const token = ref<string | null>(localStorage.getItem(STORAGE_KEY));

export const sessionToken = readonly(token);

export function startSession(value: string): void {
  localStorage.setItem(STORAGE_KEY, value);
  token.value = value;
}

export function endSession(): void {
  localStorage.removeItem(STORAGE_KEY);
  token.value = null;
}
