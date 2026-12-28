import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Clock3, ExternalLink, Trash2, X } from 'lucide-react'
import { api, asFields, failure, priorities, statuses, type Approval, type Fields, type Task } from './tasks'

export type Editing = { task?: Task; defaults?: Partial<Fields> }

type EditorProps = {
  editing: Editing
  projects: string[]
  close: () => void
  saved: (task: Task) => void
  removed: (id: string) => void
  review?: () => void
}

export function Editor({editing: {task, defaults}, projects, close, saved, removed, review}: EditorProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const titleInput = useRef<HTMLInputElement>(null)
  const [fields, setFields] = useState<Fields>(() => task ? asFields(task) : {
    title: '', description: '', priority: 'None', status: 'Backlog', project: '', ...defaults,
  })
  const [links, setLinks] = useState(fields.links?.join('\n') ?? '')
  const [dirty, setDirty] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [approval, setApproval] = useState<Approval>()
  useEffect(() => {
    const element = dialog.current!
    element.showModal()
    titleInput.current?.focus()
    return () => element.close()
  }, [])

  async function run(action: () => Promise<void>) {
    if (busy) return
    setError('')
    setBusy(true)
    try { await action() }
    catch { setError('Cannot reach Workhub. Check your local service and try again.') }
    finally { setBusy(false) }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!fields.title.trim()) { setError('Enter a task title.'); return }
    void run(async () => {
      const body = {...fields, links: links.split('\n').map(link => link.trim()).filter(Boolean)}
      const result = task
        ? await api.PUT('/api/tasks/{task_id}', {params: {path: {task_id: task.id}, query: {version: task.version}}, body})
        : await api.POST('/api/tasks', {body})
      if (result.data) saved(result.data)
      else setError(failure(result.response.status))
    })
  }

  function requestDelete(target: Task) {
    void run(async () => {
      const result = await api.POST('/api/tasks/{task_id}/deletion', {
        params: {path: {task_id: target.id}}, body: {version: target.version},
      })
      if (result.data) setApproval(result.data)
      else setError(failure(result.response.status))
    })
  }

  function decide(request: Approval, approve: boolean) {
    void run(async () => {
      const result = await api.POST('/api/tasks/{task_id}/decision', {
        params: {path: {task_id: request.task_id}},
        body: {version: request.version, request_id: request.request_id, approve},
      })
      if (approve && result.response.ok) removed(request.task_id)
      else {
        setApproval(undefined)
        if (!result.response.ok) setError(typeof result.error?.detail === 'string' ? result.error.detail : failure(result.response.status))
      }
    })
  }

  function dismiss() {
    if (busy) return
    if (approval) decide(approval, false)
    else if (!dirty || window.confirm('Discard unsaved changes?')) close()
  }

  return <dialog ref={dialog} className="editor" aria-labelledby="heading" onCancel={event => { event.preventDefault(); dismiss() }}>
    <header><h2 id="heading">{approval ? 'Delete task?' : task ? 'Task details' : 'New task'}</h2>
      <button type="button" className="icon" aria-label="Close" onClick={dismiss}><X/></button>
    </header>
    {error && <p className="error" role="alert">{error}</p>}
    {approval ? <section className="decision">
      <p>Delete <strong>{task?.title}</strong> and its history? This cannot be undone.</p>
      <footer><button className="outline" disabled={busy} onClick={dismiss}>Keep task</button>
        <button className="danger" disabled={busy} onClick={() => decide(approval, true)}>Confirm delete</button></footer>
    </section> : <form onSubmit={submit} onChange={() => setDirty(true)} onKeyDown={event => {
      if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) { event.preventDefault(); event.currentTarget.requestSubmit() }
    }}>
      <div className="formBody">
        {review && <button type="button" className="outline" disabled={dirty || busy} onClick={review}>{dirty ? 'Save changes to open review' : 'Open private review'}</button>}
        <input ref={titleInput} aria-label="Task title" className="titleInput" required maxLength={180} placeholder="Task title" value={fields.title} onChange={event => setFields({...fields, title: event.target.value})}/>
        <textarea aria-label="Description" maxLength={10000} rows={4} placeholder="Add a description…" value={fields.description} onChange={event => setFields({...fields, description: event.target.value})}/>
        <div className="pair">
          <label>Status<select value={fields.status} onChange={event => setFields({...fields,status: event.target.value as Fields['status']})}>
            {statuses.map(status => <option key={status}>{status}</option>)}</select></label>
          <label>Priority<select value={fields.priority} onChange={event => setFields({...fields,priority: event.target.value as Fields['priority']})}>
            {priorities.map(priority => <option key={priority}>{priority}</option>)}</select></label>
          <label>Due date<input type="date" min="0001-01-01" max="9999-12-31" value={fields.due ?? ''} onChange={event => setFields({...fields,due: event.target.value || null})}/></label>
          <label>Project<input list="projects" maxLength={80} placeholder="Select or create" value={fields.project} onChange={event => setFields({...fields,project: event.target.value})}/></label>
          <datalist id="projects">{projects.map(project => <option key={project} value={project}/>)}</datalist>
        </div>
        <label>Source links<textarea rows={2} placeholder="One URL per line" value={links} onChange={event => setLinks(event.target.value)}/></label>
        {task?.links?.map((link,index) => <a key={index} href={link} target="_blank" rel="noreferrer"><ExternalLink size={14}/>{link}</a>)}
        {task && <section className="history"><h3><Clock3/> History</h3>
          {[...task.history].reverse().map((change,index) => <p key={index}>{change.message}<time>{new Date(change.at).toLocaleString('en-US',{dateStyle:'medium',timeStyle:'short'})}</time></p>)}
        </section>}
      </div>
      <footer>
        {task && <button type="button" className="icon delete" aria-label="Delete task" title="Delete task" disabled={busy} onClick={() => requestDelete(task)}><Trash2/></button>}
        <button type="button" className="outline" onClick={dismiss}>Cancel</button>
        <button type="submit" className="primary" disabled={busy}>{task ? 'Save changes' : 'Create task'}</button>
      </footer>
    </form>}
  </dialog>
}
