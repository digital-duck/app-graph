import Constants from 'expo-constants';
import { getToken } from './storage';

export type RequestOptions = {
  method?: string;
  body?: unknown;
  signedIn?: boolean;
};

export class ApiError extends Error {
  readonly detail: string;
  readonly status?: number;

  constructor(message: string, detail: string, status?: number) {
    super(message);
    this.name = 'ApiError';
    this.detail = detail;
    this.status = status;
  }
}

const TIMEOUT_MS = 8000;

function resolveBaseUrl(): string {
  const configured = process.env.EXPO_PUBLIC_API_URL;
  let base: string;
  if (configured && configured.trim().length > 0) {
    base = configured.trim();
  } else {
    const hostUri = Constants.expoConfig?.hostUri;
    const host = hostUri ? hostUri.split(':')[0] : '';
    base = host ? `http://${host}:8000` : 'http://localhost:8000';
  }
  return base.replace(/\/+$/, '');
}

export const API_URL: string = resolveBaseUrl();

export const HTTPS_REQUIRED = 'Release builds require an https:// API URL';

let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(hook: (() => void) | null): void {
  unauthorizedHandler = hook;
}

function describeFailure(error: unknown): string {
  if (error instanceof Error) {
    if (error.name === 'AbortError') {
      return `timed out after ${TIMEOUT_MS / 1000} seconds`;
    }
    return error.message;
  }
  return String(error);
}

async function readDetail(response: Response): Promise<string> {
  const fallback = `Server returned ${response.status}`;
  try {
    const data: unknown = await response.json();
    if (data && typeof data === 'object' && 'detail' in data) {
      const detail = (data as { detail: unknown }).detail;
      if (typeof detail === 'string' && detail.length > 0) {
        return detail;
      }
      if (Array.isArray(detail)) {
        const messages = detail
          .map((item: unknown) =>
            item && typeof item === 'object' && 'msg' in item
              ? String((item as { msg: unknown }).msg)
              : '',
          )
          .filter((msg) => msg.length > 0);
        if (messages.length > 0) {
          return messages.join('; ');
        }
      }
    }
  } catch {
    return fallback;
  }
  return fallback;
}

export async function request(
  path: string,
  options: RequestOptions = {},
): Promise<Response> {
  const method = (options.method ?? 'GET').toUpperCase();
  const signedIn = options.signedIn !== false;

  if (!__DEV__ && !API_URL.startsWith('https://')) {
    throw new ApiError(HTTPS_REQUIRED, HTTPS_REQUIRED);
  }

  const headers: Record<string, string> = {};
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (signedIn) {
    const token = getToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  const prefix = `${method} ${API_URL}${path} failed: `;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
  } catch (error) {
    const reason = describeFailure(error);
    throw new ApiError(`${prefix}${reason}`, reason);
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    const detail = await readDetail(response);
    if (response.status === 401 && signedIn && unauthorizedHandler) {
      unauthorizedHandler();
    }
    throw new ApiError(`${prefix}${detail}`, detail, response.status);
  }

  return response;
}