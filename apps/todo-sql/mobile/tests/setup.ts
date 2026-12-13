// Every suite: the header asks the server who is signed in; a test must never reach a real server.
jest.mock('../src/authApi', () => ({
  ...jest.requireActual('../src/authApi'),
  getMe: jest.fn().mockResolvedValue({ id: 1, email: 'me@example.com' }),
}));

// The comment block loads on every task and note screen; its calls are mocked here and the module's own test uses the real one.
jest.mock('../src/commentsApi', () => ({
  listComments: jest.fn().mockResolvedValue({ can_write: false, items: [] }),
  addComment: jest.fn(),
  deleteComment: jest.fn(),
}));

// Same for the contact links block.
jest.mock('../src/linksApi', () => ({
  listLinks: jest.fn().mockResolvedValue({ can_link: false, items: [], candidates: [] }),
  linkContact: jest.fn(),
  unlinkContact: jest.fn(),
}));
