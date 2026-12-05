import { API_URL, createTodo, deleteTodo, listTodos, setCompleted } from '../src/api';

const fetchMock = jest.fn();

beforeEach(() => {
  fetchMock.mockReset();
  fetchMock.mockResolvedValue({ ok: true, status: 200, json: async () => [] });
  globalThis.fetch = fetchMock;
});

const lastCall = () => {
  const [url, options] = fetchMock.mock.calls[0];
  return { url, method: options.method, body: options.body };
};

test('lists todos', async () => {
  await listTodos();
  expect(lastCall()).toEqual({ url: `${API_URL}/todos`, method: 'GET', body: undefined });
});

test('creates a todo', async () => {
  await createTodo('milk');
  expect(lastCall()).toEqual({ url: `${API_URL}/todos`, method: 'POST', body: '{"title":"milk"}' });
});

test('sets completed with PUT', async () => {
  await setCompleted(3, true);
  expect(lastCall()).toEqual({ url: `${API_URL}/todos/3`, method: 'PUT', body: '{"completed":true}' });
});

test('deletes a todo', async () => {
  await deleteTodo(3);
  expect(lastCall()).toEqual({ url: `${API_URL}/todos/3`, method: 'DELETE', body: undefined });
});

test('throws on a non-2xx reply', async () => {
  fetchMock.mockResolvedValue({ ok: false, status: 500 });
  await expect(listTodos()).rejects.toThrow('Server returned 500');
});
