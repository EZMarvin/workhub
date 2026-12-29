import { describe, expect, it } from 'vitest'
import { asFields, compare, inView, launch, localDate, matches, type Task } from './tasks'

const task: Task = {
  id: 'one', title: '支付迁移', project: 'Payments', description: 'Review PAY-124',
  links: ['https://example.org/pull/123'], priority: 'High', status: 'Ready',
  due: '2026-10-15', version: 1, history: [],
}

describe('personal task workspace', () => {
  it('matches short Chinese words, source links and case-insensitive identifiers', () => {
    expect(matches(task, '支付 pay-124')).toBe(true)
    expect(matches(task, 'pull/123')).toBe(true)
    expect(matches(task, 'payment missing')).toBe(false)
  })

  it('separates open, upcoming and closed tasks by local calendar day', () => {
    const day = localDate(new Date(2026, 9, 15, 23, 59))
    expect(inView(task, 'Today', day)).toBe(true)
    expect(inView(task, 'Upcoming', day)).toBe(false)
    expect(inView(task, 'Upcoming', '2026-10-14')).toBe(true)
    expect(inView({...task, status: 'Done'}, 'Today', day)).toBe(false)
    expect(inView({...task, status: 'Cancelled'}, 'My tasks', day)).toBe(false)
  })

  it('orders missing due dates last and urgent tasks first', () => {
    const other: Task = {...task, due: null, priority: 'Urgent'}
    expect([other,task].sort(compare('Due date'))[0]).toBe(task)
    expect([task,other].sort(compare('Priority'))[0]).toBe(other)
  })

  it('does not send server-owned fields in updates', () => {
    expect(asFields(task)).not.toHaveProperty('version')
    expect(asFields(task)).not.toHaveProperty('history')
  })

  it('quotes the Codex launch command for each shell', () => {
    expect(launch("/opt/it's/codex", false)).toBe("WORKHUB_CODEX_BIN='/opt/it'\\''s/codex' make start")
    expect(launch("C:\\Tools\\it's\\codex.cmd", true))
      .toBe("$env:WORKHUB_CODEX_BIN='C:\\Tools\\it''s\\codex.cmd'; python make.py start")
  })
})
