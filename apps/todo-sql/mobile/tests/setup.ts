// Every suite: the header asks the server who is signed in; a test must never reach a real server.
jest.mock('../src/authApi', () => ({
  ...jest.requireActual('../src/authApi'),
  getMe: jest.fn().mockResolvedValue({ id: 1, email: 'me@example.com' }),
}));
