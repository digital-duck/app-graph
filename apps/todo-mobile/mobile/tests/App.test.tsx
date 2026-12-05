import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import App from '../App';
import * as api from '../src/api';

jest.mock('../src/api');
jest.mock('react-native-safe-area-context', () => require('react-native-safe-area-context/jest/mock').default);

const mocked = jest.mocked(api);

beforeEach(() => {
  jest.resetAllMocks();
  mocked.listTodos.mockResolvedValue([{ id: 1, title: 'Buy milk', completed: false }]);
});

test('shows the todos from the server', async () => {
  await render(<App />);
  expect(await screen.findByText('Buy milk')).toBeTruthy();
});

test('adds a trimmed todo', async () => {
  await render(<App />);
  await fireEvent.changeText(screen.getByPlaceholderText('What needs doing?'), '  Walk dog ');
  await fireEvent.press(screen.getByText('Add'));
  await waitFor(() => expect(mocked.createTodo).toHaveBeenCalledWith('Walk dog'));
});

test('checks off and deletes a todo', async () => {
  await render(<App />);
  await fireEvent.press(await screen.findByText('Buy milk'));
  await waitFor(() => expect(mocked.setCompleted).toHaveBeenCalledWith(1, true));
  await fireEvent.press(screen.getByLabelText('Delete Buy milk'));
  await waitFor(() => expect(mocked.deleteTodo).toHaveBeenCalledWith(1));
});

test('shows an error when the server is unreachable', async () => {
  mocked.listTodos.mockRejectedValue(new Error('GET /todos failed'));
  await render(<App />);
  expect(await screen.findByText(/GET \/todos failed/)).toBeTruthy();
});
