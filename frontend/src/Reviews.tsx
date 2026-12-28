import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowUpRight, Check, CircleStop, Cpu, FileCode2, GitPullRequest, LockKeyhole, RefreshCw, ShieldCheck } from 'lucide-react'
import type { components } from './generated/api'
import { api } from './tasks'
import './reviews.css'

type Schema = components['schemas']
type Request = Schema['PullRequest']
type Codex = Schema['CodexStatus']
export type Review = Schema['Review']
export type Workspace = Schema['Workspace']
const active = (item: Review) => ['Running','Queued','Cancelling'].includes(item.state)
const github = (target: Request) => `https://github.com/${target.repository}/pull/${target.number}`
const clock = (at: string) => new Date(at).toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'})
const launch = (path: string) => `WORKHUB_CODEX_BIN='${path.replaceAll("'", "'\\''")}' make start`

function sameRevision(left: Request, right: Request) {
  return left.account === right.account && github(left) === github(right) && left.head === right.head && left.base === right.base
}

async function result<Data>(request: Promise<{ data?: Data; error?: unknown }>): Promise<Data> {
  const {data, error} = await request
  if (data) return data
  if (error && typeof error === 'object' && 'detail' in error && typeof error.detail === 'string') {
    throw new Error(error.detail)
  }
  throw new Error('Review unavailable. Refresh the workspace and try again.')
}

type Props = {
  workspace: Workspace
  selected: string
  select: (id: string) => void
  update: (review: Review) => void
  refreshTasks: () => Promise<void>
  edit: (id: string) => void
}

export function Reviews({workspace, selected, select, update, refreshTasks, edit}: Props) {
  const [account, setAccount] = useState('')
  const [inbox, setInbox] = useState<Request[]>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [codex, setCodex] = useState<Codex>()
  const [testing, setTesting] = useState(false)
  const { demo, reviews } = workspace
  const item = reviews.find(review => review.task_id === selected) ?? reviews[0]
  const pending = inbox?.filter(target => !reviews.some(review => sameRevision(review.target, target)))
  const loadCodex = useCallback(() => {
    void api.GET('/api/agents/codex').then(({data}) => { if (data) setCodex(data) })
  }, [])

  useEffect(loadCodex, [loadCodex, item?.state])

  async function run(action: () => Promise<void>) {
    setError('')
    setBusy(true)
    try { await action() }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Local request failed.') }
    finally { setBusy(false) }
  }

  function connect() {
    void run(async () => {
      const login = await result(api.POST('/api/reviews/account'))
      setAccount(login.login)
    })
  }

  function loadInbox() {
    void run(async () => {
      const data = await result(api.POST('/api/reviews/inbox', {body: {login: account}}))
      setInbox(data.requests)
    })
  }

  function attach(target: Request) {
    void run(async () => {
      const review = await result(api.POST('/api/reviews/import', {body: target}))
      update(review)
      select(review.task_id)
      await refreshTasks()
    })
  }

  function testCodex() {
    setTesting(true)
    void run(async () => {
      setCodex(await result(api.POST('/api/agents/codex/test', {body: {confirmed: true}})))
    }).finally(() => setTesting(false))
  }

  return <section className="reviews">
    <div className="reviewHeader">
      <div><h1>GitHub reviews</h1><p>Turn a review request into a private draft.</p></div>
      <span className="readMode"><LockKeyhole/> {demo ? 'Demo · Simulated' : 'Read-only'}</span>
    </div>
    {error && <div role="alert" className="error">{error}</div>}
    <section className="requestBox">
      <div className="accountBar">
        <GitPullRequest/>
        <div><h3>Review requests</h3>
          <p>{account ? `@${account} · Up to 30 recent requests` : demo ? 'Offline examples only. No GitHub or model calls.' : 'Check the account signed in to GitHub CLI on this Mac.'}</p></div>
        <div className="accountButtons">
          {account && <button className="outline" onClick={() => {setAccount('');setInbox(undefined);setError('')}} disabled={busy}>Reset</button>}
          <button className="primary" disabled={busy} onClick={account ? loadInbox : connect}>
            {inbox && <RefreshCw/>}{busy ? 'Working…' : !account ? demo ? 'Try demo' : 'Check account' : inbox ? 'Refresh' : 'Load requests'}
          </button>
        </div>
      </div>
      {pending?.length === 0 && <p className="inboxNote">{inbox?.length ? 'All listed revisions have tasks.' : 'No open review requests for this account.'}</p>}
      {pending?.map(target => <div className="request" key={github(target)}>
        <div><strong>{target.title}</strong>
          <p>{target.repository} #{target.number} · @{target.author} · <code>{target.head.slice(0,8)}</code></p>
          {!demo && <a href={github(target)} target="_blank" rel="noreferrer">Open PR <ArrowUpRight/></a>}
        </div>
        <button className="outline" disabled={busy} onClick={() => attach(target)}>Create review task</button>
      </div>)}
    </section>
    {codex && <CodexPanel codex={codex} busy={busy} testing={testing} test={testCodex}/>}
    {item ? <div className="reviewGrid">
      <nav aria-label="Review tasks">
        <h3>Review tasks · {reviews.length}</h3>
        {reviews.map(review => <button key={review.task_id} aria-current={item.task_id === review.task_id ? 'page' : undefined}
          onClick={() => {select(review.task_id); setError('')}}>
          <strong>#{review.target.number} · {review.target.title}</strong>
          <span>{review.state} · {review.target.head.slice(0,8)}</span>
        </button>)}
      </nav>
      <Detail key={item.task_id} item={item} demo={demo} edit={edit} update={update} run={run} busy={busy} refreshTasks={refreshTasks}
        ready={Boolean(codex?.check?.passed)}/>
    </div> : <div className="reviewIntro">
      <ShieldCheck/><h2>Private by default</h2>
      <p>Importing a PR creates a local task. You choose when to share the patch with Codex. Nothing is posted to GitHub.</p>
    </div>}
  </section>
}

function CodexPanel({codex, busy, testing, test}: {codex: Codex, busy: boolean, testing: boolean, test: () => void}) {
  const [copied, setCopied] = useState('')
  const {simulated, selected, problem, check, candidates} = codex
  const others = candidates.filter(cli => cli.path !== selected?.path)
  const status = !check ? simulated ? 'Not tested. The demo test is simulated.'
    : 'Not tested. The test sends a small synthetic patch, never repository code. Model usage may incur costs.'
    : check.passed ? `Test passed · ${clock(check.checked_at)}` : `Test failed · ${check.message}`

  return <section className="requestBox codexBox">
    <div className="accountBar">
      <Cpu/>
      <div><h3>Codex CLI</h3>
        <p>{simulated ? 'Simulated agent. No model calls.' : selected ? <><code>{selected.version}</code> {selected.path}</> : problem}</p>
        <p className={check ? check.passed ? 'passed' : 'failed' : ''}>{status}</p></div>
      <div className="accountButtons">
        <button className="outline" disabled={busy || !selected} onClick={test}>
          {testing ? 'Testing…' : check?.passed ? 'Test again' : 'Test Codex'}
        </button>
      </div>
    </div>
    {others.length > 0 && <details className="builds">
      <summary>Other installed builds · {others.length}</summary>
      <p>Workhub never switches builds automatically. Restart it with one of these commands, then test again.</p>
      {others.map(cli => <div key={cli.path}>
        <p><code>{cli.version}</code> {cli.path}</p>
        <code className="launch">{launch(cli.path)}</code>
        <button className="outline" onClick={() => void navigator.clipboard.writeText(launch(cli.path)).then(() => setCopied(cli.path))}>
          {copied === cli.path ? 'Copied' : 'Copy'}
        </button>
      </div>)}
    </details>}
  </section>
}

type DetailProps = Pick<Props,'edit'|'update'|'refreshTasks'> & {
  item: Review
  demo: boolean
  busy: boolean
  ready: boolean
  run: (action: () => Promise<void>) => Promise<void>
}

function Detail({item, demo, edit, update, run, busy, ready, refreshTasks}: DetailProps) {
  const [answer, setAnswer] = useState('')
  const [confirmed, setConfirmed] = useState(false)
  const [offline, setOffline] = useState(false)
  const {target, state, draft, task_id, sequence} = item
  const watching = active(item)
  const cursor = useRef(sequence)
  const waiting = state === 'Needs input'
  const params = {path: {task_id}}

  useEffect(() => {
    if (!watching) return
    const stream = new EventSource(`/api/reviews/${task_id}/events?cursor=${cursor.current}`)
    const receive = (event: MessageEvent<string>) => {
      const current: Review = JSON.parse(event.data)
      cursor.current = current.sequence
      update(current)
      if (!active(current)) stream.close()
    }
    stream.onopen = () => setOffline(false)
    stream.onerror = () => setOffline(true)
    stream.addEventListener('snapshot', receive)
    stream.addEventListener('progress', receive)
    stream.addEventListener('removed', () => { stream.close(); void refreshTasks() })
    return () => stream.close()
  }, [task_id, watching, update, refreshTasks])

  function start() {
    void run(async () => {
      const next = await result(api.POST('/api/reviews/{task_id}/start', {
        params, body: {confirmed, head: target.head, sequence, answer},
      }))
      update(next)
      setAnswer('')
      setConfirmed(false)
    })
  }

  function cancel() {
    const run_id = item.run_id
    if (!run_id) return
    void run(async () => {
      update(await result(api.POST('/api/reviews/{task_id}/cancel/{run_id}', {params:{path:{task_id, run_id}}})))
    })
  }

  return <article className="detail">
    <div className="detailMeta"><span>{target.repository} #{target.number}</span>
      <button className="outline" onClick={() => edit(task_id)}>Task details</button></div>
    <h2>{target.title}</h2>
    <p>By @{target.author} · {target.files} {target.files === 1 ? 'file' : 'files'} · Review as @{target.account}</p>
    <div className="revision"><code title={target.base}>{target.base.slice(0,8)}</code> → <code title={target.head}>{target.head.slice(0,8)}</code>
      {!demo && <a href={github(target)} target="_blank" rel="noreferrer">Open PR <ArrowUpRight/></a>}</div>
    <section className="timeline" aria-live="polite">
      <strong className={state === 'Failed' ? 'failed' : ''}>{state}</strong>
      {item.events?.slice(-5).map(event => <p key={event.sequence}><time>{clock(event.at)}</time>{event.message}</p>)}
      {watching && offline && <p>Connection lost. Reconnecting without restarting the review…</p>}
    </section>
    {draft && (waiting || state === 'Succeeded') && <section className="draft">
      <h3><FileCode2/>{waiting ? 'Clarification' : 'Private draft'}</h3>
      <p>{draft.summary}</p>
      {draft.findings.map((finding,index) => <div key={index}>
        {demo ? <code>{finding.path}:{finding.line}</code> : <a target="_blank" rel="noreferrer"
          href={`https://github.com/${target.repository}/blob/${target.head}/${finding.path.split('/').map(encodeURIComponent).join('/')}#L${finding.line}`}>
          {finding.path}:{finding.line}<ArrowUpRight/></a>}
        <p>{finding.detail}</p>
      </div>)}
      {waiting && <label>{draft.question}<textarea maxLength={1500} rows={3} value={answer} onChange={event => {setAnswer(event.target.value);setConfirmed(false)}}/></label>}
    </section>}
    {state === 'Succeeded' ? <p className="private"><Check/>Saved locally. Nothing posted.</p> : <>
      {!watching && <label className="consent">
        <input type="checkbox" checked={confirmed} onChange={event => setConfirmed(event.target.checked)}/>
        {demo ? 'Run a simulated review. No data leaves this demo.' : `Send this revision’s text patches${waiting ? ' and answer' : ''} to Codex via the local CLI. I have permission to share this code and have checked it for sensitive data. Model usage may incur costs.`}
      </label>}
      {!watching && !ready && <p className="gate">Test the Codex CLI above before starting a review.</p>}
      <div className="runActions">
        {!watching && <button className="primary" disabled={busy || !ready || !confirmed || (waiting && !answer.trim())} onClick={start}>
          {waiting ? 'Send clarification' : demo ? 'Start simulated review' : 'Start private review'}
        </button>}
        {(watching || waiting) && <button className="outline" disabled={busy || state === 'Cancelling'} onClick={cancel}><CircleStop/>Cancel review</button>}
      </div>
    </>}
  </article>
}
