import { PRIORITIES, PRIORITY_NAMES, STATUSES, STATUS_NAMES, isOverdue, priorityName, today } from '../src/labels';

const now = new Date(2026, 11, 12, 15, 30); // 12 Dec 2026, local time

test('names cover every status and the three priorities, as on the web', () => {
  expect(STATUSES).toEqual(['backlog', 'in_progress', 'done']);
  expect(STATUSES.map((s) => STATUS_NAMES[s])).toEqual(['Backlog', 'In progress', 'Done']);
  expect(PRIORITIES).toEqual([1, 2, 3]);
  expect(PRIORITIES.map((p) => PRIORITY_NAMES[p])).toEqual(['High', 'Normal', 'Low']);
  expect(priorityName(1)).toBe('High');
  expect(priorityName(7)).toBe('7');
});

test('today is the local date, zero padded', () => {
  expect(today(now)).toBe('2026-12-12');
  expect(today(new Date(2026, 0, 5, 23, 59))).toBe('2026-01-05');
});

test('overdue: unfinished and due before today', () => {
  expect(isOverdue({ status: 'backlog', due_date: '2026-12-11' }, now)).toBe(true);
  expect(isOverdue({ status: 'in_progress', due_date: '2026-01-01' }, now)).toBe(true);
});

test('not overdue: due today or later, done, or no date', () => {
  expect(isOverdue({ status: 'backlog', due_date: '2026-12-12' }, now)).toBe(false);
  expect(isOverdue({ status: 'backlog', due_date: '2026-12-13' }, now)).toBe(false);
  expect(isOverdue({ status: 'done', due_date: '2026-01-01' }, now)).toBe(false);
  expect(isOverdue({ status: 'backlog', due_date: null }, now)).toBe(false);
});
