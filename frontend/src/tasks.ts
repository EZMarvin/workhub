import createClient from 'openapi-fetch'
import type { components, paths } from './generated/api'

export type Task = components['schemas']['Task']
export type Fields = components['schemas']['TaskFields']
export type Approval = components['schemas']['ApprovalRequest']
export const api = createClient<paths>()
export const priorities: Task['priority'][] = ['Urgent', 'High', 'Medium', 'Low', 'None']
export const statuses: Task['status'][] = ['Backlog', 'Ready', 'In progress', 'Blocked', 'Needs review', 'Done', 'Cancelled']
export const views = ['My tasks', 'Today', 'Upcoming', 'Completed', 'Cancelled'] as const
export type View = typeof views[number]
export const sorts = ['Newest', 'Due date', 'Priority', 'Last updated'] as const
export type Sort = typeof sorts[number]
// The browser and the service share one machine, so the browser's platform is the service's.
const agent = typeof navigator === 'undefined' ? '' : navigator.userAgent
export const windows = agent.includes('Windows')
export const modifier = /Mac|iPhone|iPad/.test(agent) ? '⌘' : 'Ctrl'
export const launch = (path: string, powershell = windows) => powershell
  ? `$env:WORKHUB_CODEX_BIN='${path.replaceAll("'", "''")}'; python make.py start`
  : `WORKHUB_CODEX_BIN='${path.replaceAll("'", "'\\''")}' make start`

export function localDate(date = new Date()) {
  return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`
}

export function isOpen(task: Task) {
  return task.status !== 'Done' && task.status !== 'Cancelled'
}

export function inView(task: Task, view: View, today: string) {
  switch (view) {
    case 'Today': return isOpen(task) && task.due === today
    case 'Upcoming': return isOpen(task) && !!task.due && task.due > today
    case 'Completed': return task.status === 'Done'
    case 'Cancelled': return task.status === 'Cancelled'
    case 'My tasks': return isOpen(task)
  }
}

export function matches(task: Task, query: string) {
  const searchable = [task.title, task.description, task.project, task.status, task.priority, ...(task.links ?? [])].join(' ').toLowerCase()
  return query.toLowerCase().trim().split(/\s+/).every(word => searchable.includes(word))
}

export function compare(sort: Sort) {
  return (left: Task, right: Task) => {
    if (sort === 'Priority') return priorities.indexOf(left.priority) - priorities.indexOf(right.priority)
    if (sort === 'Due date') return (left.due ?? 'z').localeCompare(right.due ?? 'z')
    const index = sort === 'Newest' ? 0 : -1
    return (right.history.at(index)?.at ?? '').localeCompare(left.history.at(index)?.at ?? '')
  }
}

export function asFields(task: Task): Fields {
  const {title, status, priority, due, project, description, links} = task
  return {title, status, priority, due, project, description, links}
}

export function failure(status: number) {
  if (status === 409 || status === 404) return 'This task changed elsewhere. Refresh the page before editing again.'
  if (status === 403) return 'Request denied or expired. Reopen the task to try again.'
  if (status === 422) return 'Check the fields. Use up to 10 HTTP or HTTPS links without credentials.'
  return 'Could not save this change. Check that Workhub is running.'
}

export function projectColor(name: string) {
  return ['#7167e8', '#ec9551', '#29a495', '#598ada', '#d670a2'][[...name].reduce((value, letter) => value + letter.charCodeAt(0), 0) % 5]
}
