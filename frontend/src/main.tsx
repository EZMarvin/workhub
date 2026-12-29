import { useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowDownWideNarrow, CalendarCheck, CalendarDays, CalendarRange, Check, CheckCheck,
  ChevronRight, Circle, CircleCheck, CircleDashed, CircleDot, CircleX, CloudOff,
  Folder, GitPullRequest, HardDrive, Keyboard, Link2, ListChecks, Moon, PanelLeft, Plus, Search,
  SlidersHorizontal, Sun, X,
} from 'lucide-react'
import '@fontsource-variable/inter/index.css'
import { Editor, type Editing } from './Editor'
import { Reviews, type Review, type Workspace } from './Reviews'
import {
  api, asFields, compare, failure, inView, isOpen, localDate, matches, modifier, priorities,
  projectColor, sorts, views, type Task, type Sort, type View,
} from './tasks'
import './style.css'

const icons = [ListChecks, CalendarCheck, CalendarRange, CircleCheck, CircleX]
const shortcuts = [['C','Create task'],[`${modifier} K`,'Search tasks'],[`${modifier} Enter`,'Save task'],['Esc','Close panel'],['?','Show shortcuts']]

function SidebarLogo() {
  return <div className="brand"><img src="/mark.svg" alt=""/>Workhub</div>
}

function TaskRow({task, today, busy, toggle, open}: {
  task: Task; today: string; busy: boolean; toggle: () => void; open: () => void
}) {
  const due = task.due
  const date = due && new Date(`${due}T12:00:00`)
  const label = due === today ? 'Today' : date && date.toLocaleDateString('en-US', {month:'short',day:'numeric', year: due?.slice(0,4) !== today.slice(0,4) ? 'numeric' : undefined})
  return <div className={`row ${!isOpen(task) ? 'closed' : ''}`}>
    <button className="icon complete" disabled={busy} aria-label={`${isOpen(task) ? 'Complete' : 'Reopen'} ${task.title}`} onClick={toggle}>
      {isOpen(task) ? <><Circle className="unchecked"/><CircleCheck className="checked"/></> : <CircleCheck/>}
    </button>
    <button className="rowContent" onClick={open}>
      <span className="taskName"><span>{task.title}</span>{!!task.links?.length && <Link2 size={14}/>}</span>
      <span className="meta">
        {task.project && <span className="tag"><i style={{background: projectColor(task.project)}}/>{task.project}</span>}
        {task.priority !== 'None' && <span className="priority" data-value={task.priority}>{task.priority}</span>}
        {label && <span className={`due ${due && due < today && isOpen(task) ? 'late' : ''}`}><CalendarDays/>{label}</span>}
        <span className="state" data-value={task.status}><CircleDot/>{task.status}</span>
      </span>
      <ChevronRight className="caret"/>
    </button>
  </div>
}

function App() {
  const [tasks, setTasks] = useState<Task[]>([])
  const [workspace, setWorkspace] = useState<Workspace>({demo:false, reviews:[]})
  const [route, setRoute] = useState(location.hash)
  const [view, setView] = useState<View>('My tasks')
  const [project, setProject] = useState('')
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState<Sort>('Newest')
  const [priority, setPriority] = useState('')
  const [editing, setEditing] = useState<Editing>()
  const [busy, setBusy] = useState(false)
  const [now, setNow] = useState(new Date())
  const [connection, setConnection] = useState<'loading'|'online'|'offline'>('loading')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  const [sidebar, setSidebar] = useState(() => window.innerWidth > 800)
  const help = useRef<HTMLDialogElement>(null)
  const search = useRef<HTMLInputElement>(null)
  const today = localDate(now)
  const tomorrow = localDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1))
  const projects = [...new Set(tasks.map(task => task.project).filter(Boolean))].sort()
  const currentProject = projects.includes(project) ? project : ''
  const searching = !!query.trim()
  const reviewing = route.startsWith('#reviews') && !searching
  const heading = reviewing ? 'GitHub reviews' : searching ? 'Search results' : currentProject || view
  const linked = workspace.reviews.find(review => review.task_id === editing?.task?.id)
  const updateReview = useCallback((updated: Review) => {
    setWorkspace(previous => {
      const prior = previous.reviews.find(item => item.task_id === updated.task_id)
      if (prior && prior.sequence >= updated.sequence) return previous
      const reviews = prior ? previous.reviews.map(item => item === prior ? updated : item) : [updated,...previous.reviews]
      return {...previous, reviews}
    })
  }, [])

  function openReviews(id = '') {
    setQuery('')
    location.hash = id ? `reviews/${id}` : 'reviews'
    if (window.innerWidth <= 800) setSidebar(false)
  }
  const visible = tasks.filter(task => {
    if (priority && task.priority !== priority) return false
    if (searching) return matches(task, query)
    if (currentProject) return task.project === currentProject
    return inView(task,view,today)
  }).sort(compare(sort))
  const dueToday = tasks.filter(task => inView(task,'Today',today)).length
  const overdue = tasks.filter(task => isOpen(task) && task.due && task.due < today).length
  const greeting = now.getHours() < 12 ? 'morning' : now.getHours() < 18 ? 'afternoon' : 'evening'

  const refresh = useCallback(async () => {
    try {
      const [result, local] = await Promise.all([api.GET('/api/tasks'),api.GET('/api/reviews')])
      if (!result.data || !local.data) { setConnection('offline'); return }
      setWorkspace(local.data)
      setTasks(result.data)
      setConnection('online')
      setError('')
    } catch { setConnection('offline') }
  }, [])

  useEffect(() => {
    void refresh()
    const tick = setInterval(() => setNow(new Date()), 30000)
    const viewport = matchMedia('(min-width: 801px)')
    const resize = () => setSidebar(viewport.matches)
    viewport.addEventListener('change', resize)
    const routeChanged = () => setRoute(location.hash)
    const refreshOnFocus = () => { void refresh() }
    window.addEventListener('focus', refreshOnFocus)
    window.addEventListener('hashchange', routeChanged)
    return () => {
      clearInterval(tick)
      viewport.removeEventListener('change', resize)
      window.removeEventListener('hashchange',routeChanged)
      window.removeEventListener('focus',refreshOnFocus)
    }
  }, [refresh])

  useEffect(() => {
    if (!notice) return
    const timeout = setTimeout(() => setNotice(''), 2600)
    return () => clearTimeout(timeout)
  }, [notice])

  useEffect(() => {
    function keys(event: KeyboardEvent) {
      if (editing || help.current?.open) return
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault(); search.current?.select(); return
      }
      if (event.key === 'Escape') {
        setQuery(''); search.current?.blur()
        if (window.innerWidth <= 800) setSidebar(false)
      }
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement || event.target instanceof HTMLSelectElement || event.ctrlKey || event.metaKey || event.altKey) return
      if (event.key === '?') help.current?.showModal()
      if (event.key.toLowerCase() === 'c' && !event.repeat && connection === 'online') {
        event.preventDefault(); create()
      }
    }
    window.addEventListener('keydown',keys)
    return () => window.removeEventListener('keydown',keys)
  })

  function navigate(next: View, name = '') {
    if (location.hash) location.hash = ''
    setView(next); setProject(name); setPriority(''); setQuery('')
    if (window.innerWidth <= 800) setSidebar(false)
  }

  function create() {
    setEditing({ defaults: {
      project: currentProject,
      due: view === 'Today' ? today : view === 'Upcoming' ? tomorrow : null,
      priority: (priority || 'None') as Task['priority'],
    } })
    if (window.innerWidth <= 800) setSidebar(false)
  }

  function saved(updated: Task) {
    setTasks(previous => [updated, ...previous.filter(task => task.id !== updated.id)])
    if (!editing?.task) {
      if (updated.status === 'Done') navigate('Completed')
      else if (updated.status === 'Cancelled') navigate('Cancelled')
      else if (reviewing || searching || !inView(updated, view, today) || currentProject !== updated.project || (priority && updated.priority !== priority)) navigate('My tasks')
    }
    setNotice(editing?.task ? 'Changes saved' : 'Task created')
    setEditing(undefined)
  }

  async function toggle(task: Task) {
    setBusy(true)
    try {
      const result = await api.PUT('/api/tasks/{task_id}', {
        params: {path:{task_id:task.id},query:{version:task.version}},
        body: {...asFields(task), status: isOpen(task) ? 'Done' : 'Ready'},
      })
      const changed = result.data
      if (changed) {
        setTasks(previous => previous.map(item => item.id === changed.id ? changed : item))
        setNotice(isOpen(task) ? 'Task completed' : 'Task reopened')
      } else setError(failure(result.response.status))
    } catch { setConnection('offline') }
    finally { setBusy(false) }
  }

  const online = connection === 'online'
  const empty = !tasks.length && !searching && !priority && view === 'My tasks'
  return <div className={`app ${sidebar ? 'expanded' : ''}`} data-theme={dark ? 'dark' : 'light'}>
    {sidebar && <>
      <button className="scrim" aria-label="Hide sidebar" onClick={() => setSidebar(false)}/>
      <aside>
        <SidebarLogo/>
        <button className="primary newTask" onClick={create} disabled={!online}><Plus/>New task<kbd>C</kbd></button>
        <nav aria-label="Workspace">
          <h3>Workspace</h3>
          {views.map((name,index) => {
            const Icon = icons[index]
            const count = tasks.filter(task => inView(task,name,today)).length
            if (name === 'Cancelled' && !count && view !== name) return null
            return <button key={name} aria-current={!reviewing && !currentProject && !searching && name === view ? 'page' : undefined} onClick={() => navigate(name)}>
              <Icon/>{name}<span className="count">{count}</span>
            </button>
          })}
          <button aria-current={reviewing ? 'page' : undefined} onClick={() => openReviews()}><GitPullRequest/>GitHub reviews</button>
          <h3>Projects</h3>
          {projects.map(name => <button key={name} aria-current={!reviewing && !searching && currentProject === name ? 'page' : undefined} onClick={() => navigate('My tasks', name)}>
            <i style={{background:projectColor(name)}}/><span className="ellipsis">{name}</span></button>)}
          {!projects.length && <p className="hint">Projects appear here when you assign them to tasks.</p>}
        </nav>
        <div className="bottom">
          <button className="muted" onClick={() => help.current?.showModal()}><Keyboard/>Keyboard shortcuts<kbd>?</kbd></button>
          <div className="profile"><span className="avatar">MZ</span><div>Marvin Zhang<small>Personal workspace</small></div></div>
        </div>
      </aside>
    </>}
    <main>
      <div className="topbar">
        <button className="icon" title="Toggle sidebar" aria-label="Toggle sidebar" aria-expanded={sidebar} onClick={() => setSidebar(!sidebar)}><PanelLeft/></button>
        {workspace.demo && <span className="demoBadge">Demo</span>}
        <span className="crumb"><span>Workspace</span><ChevronRight/>{currentProject && <Folder/>}<span className="ellipsis">{heading}</span></span>
        <div className="search"><Search/><input ref={search} type="search" placeholder="Search tasks" aria-label="Search tasks" value={query} onChange={event => setQuery(event.target.value)}/><kbd>{modifier} K</kbd></div>
        <button aria-label="Toggle theme" className="icon" title="Toggle theme" onClick={() => {localStorage.setItem('theme', dark ? 'light' : 'dark');setDark(!dark)}}>{dark ? <Sun/> : <Moon/>}</button>
      </div>
      <div className="content">
        {reviewing && online ? <Reviews workspace={workspace} selected={route.split('/')[1]} select={openReviews}
          update={updateReview} refreshTasks={refresh} edit={id => setEditing({task:tasks.find(task => task.id === id)})}/> : <>
        {!searching && !currentProject && view === 'My tasks' && <section className="hero">
          <div className="date"><CalendarDays/>{now.toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'})}</div>
          <h1>Good {greeting}, Marvin</h1>
          <div className="summary">{!online ? 'Your personal workspace' : <>{dueToday ? `${dueToday} ${dueToday === 1 ? 'task' : 'tasks'} due today` : 'No tasks due today'}{overdue > 0 && <span> · {overdue} overdue</span>}</>}</div>
        </section>}
        <div className="toolbar">
          <h2 className="ellipsis">{heading}</h2><span className="badge">{visible.length}</span>
          <div className="controls">
            <label className={`choice ${priority ? 'active' : ''}`}><SlidersHorizontal/>{priority || 'Filter'}
              <select aria-label="Filter by priority" value={priority} onChange={event => setPriority(event.target.value)}>
                <option value="">All priorities</option>{priorities.map(level => <option key={level} value={level}>{level === 'None' ? 'No priority' : level}</option>)}
              </select></label>
            <label className={`choice ${sort !== 'Newest' ? 'active' : ''}`}><ArrowDownWideNarrow/>{sort === 'Newest' ? 'Sort' : sort}
              <select aria-label="Sort tasks" value={sort} onChange={event => setSort(event.target.value as Sort)}>
                {sorts.map(name => <option key={name}>{name}</option>)}
              </select></label>
            <button className="primary compact" onClick={create} aria-label="Add task" title="Add task" disabled={!online}><Plus/></button>
          </div>
        </div>
        {(!online || error) && <div className="message" role="status">
          {connection === 'loading' ? 'Loading workspace…' : <><CloudOff/>{error || 'Local service unavailable.'}<button className="outline" onClick={() => void refresh()}>Retry</button></>}
        </div>}
        {online && visible.length === 0 && <div className="empty">
          {empty ? <img src="/paper.svg" alt=""/> : view === 'Completed' ? <CheckCheck/> : <CircleDashed/>}
          <h3>{empty ? 'Your first task starts here' : searching || priority ? 'No matching tasks' : view === 'Completed' ? 'No completed tasks yet' : 'Nothing here right now'}</h3>
          <p>{empty ? 'Add a task to start planning your day.' : searching || priority ? 'Try another search or clear your filters.' : `No tasks in ${heading.toLowerCase()}.`}</p>
          {searching || priority ? <button className="outline" onClick={() => {setQuery('');setPriority('')}}>Clear filters</button> : <button className="primary" onClick={create}><Plus/>Add a task</button>}
        </div>}
        {visible.map(task => <TaskRow key={task.id} task={task} today={today} busy={busy || !online} open={() => setEditing({task})} toggle={() => void toggle(task)}/>)}
        {!!visible.length && <button className="addLine" onClick={create} disabled={!online}><Plus/>Add a task</button>}
        </>}
      </div>
      <div className="foot"><HardDrive/>{online ? 'Local workspace' : connection === 'loading' ? 'Connecting' : 'Disconnected'}<span className={online ? 'dot' : ''}/></div>
    </main>
    {notice && <div className="toast" role="status"><Check/>{notice}</div>}
    {editing && <Editor editing={editing} projects={projects} close={() => setEditing(undefined)} saved={saved}
      review={linked ? () => {setEditing(undefined); openReviews(linked.task_id)} : undefined} removed={id => {
      setWorkspace(previous => ({...previous, reviews: previous.reviews.filter(item => item.task_id !== id)}))
      setTasks(previous => previous.filter(task => task.id !== id)); setEditing(undefined); setNotice('Task deleted')
    }}/>}
    <dialog className="shortcuts" ref={help} aria-label="Keyboard shortcuts"><header><h2>Keyboard shortcuts</h2><button className="icon" aria-label="Close" onClick={() => help.current?.close()}><X/></button></header>
      {shortcuts.map(([key,action]) => <p key={key}>{action}<kbd>{key}</kbd></p>)}</dialog>
  </div>
}

createRoot(document.getElementById('root')!).render(<App/>)
