import type { TaskStatus } from './tasksApi'

export const STATUSES: TaskStatus[] = ['backlog', 'in_progress', 'done']

export const STATUS_NAMES: Record<TaskStatus, string> = {
  backlog: 'Backlog',
  in_progress: 'In progress',
  done: 'Done',
}

export const PRIORITIES: number[] = [1, 2, 3]

export const PRIORITY_NAMES: Record<number, string> = {
  1: 'High',
  2: 'Normal',
  3: 'Low',
}

export function priorityName(priority: number): string {
  return PRIORITY_NAMES[priority] ?? String(priority)
}

export function today(now: Date = new Date()): string {
  const year = String(now.getFullYear()).padStart(4, '0')
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function isOverdue(
  task: { status: TaskStatus; due_date: string | null },
  now: Date = new Date(),
): boolean {
  if (task.status === 'done' || !task.due_date) return false
  return task.due_date < today(now)
}