// today as YYYY-MM-DD in the viewer's own time zone, comparable with the API's dates
export function today(now: Date = new Date()): string {
  const two = (n: number) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

export function isOverdue(task: { due_date: string | null; status: string }, on: string = today()): boolean {
  return task.status !== 'done' && task.due_date !== null && task.due_date < on;
}

// the API's "YYYY-MM-DD HH:MM:SS" times are UTC: show them as "YYYY-MM-DD HH:MM" in the viewer's own time zone
export function localTime(utc: string): string {
  const at = new Date(`${utc.replace(' ', 'T')}Z`);
  if (Number.isNaN(at.getTime())) return utc;
  const two = (n: number) => String(n).padStart(2, '0');
  return `${today(at)} ${two(at.getHours())}:${two(at.getMinutes())}`;
}
