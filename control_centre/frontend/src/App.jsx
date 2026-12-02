import React, { useEffect, useState } from 'react'
import ExecutionModal from './components/ExecutionModal.jsx'
import MarkdownCode from './components/MarkdownCode.jsx'
import QwenChatPage from './components/QwenChatPage.jsx'

export default function App() {
  const [tab, setTab] = useState('dashboard')
  const [automations, setAutomations] = useState([])
  const [queue, setQueue] = useState([])
  const [executions, setExecutions] = useState([])
  const [activity, setActivity] = useState([])
  const [metrics, setMetrics] = useState(null)
  const [settings, setSettings] = useState({})
  const [creds, setCreds] = useState(null)
  const [wsConnected, setWsConnected] = useState(false)
  const [lastWsEvent, setLastWsEvent] = useState(null)
  const [selectedExecId, setSelectedExecId] = useState(null)
  const [toast, setToast] = useState(null)
  const [pendingActions, setPendingActions] = useState([])
  const [recentUploads, setRecentUploads] = useState([])

  // Ask Qwen About Executions state
  const [askInput, setAskInput] = useState('')
  const [askAnswer, setAskAnswer] = useState(null)
  const [askBusy, setAskBusy] = useState(false)

  const refreshAll = async () => {
    const [a, q, e, act, s, c, pAct, ru] = await Promise.all([
      fetch('/api/automations').then((r) => r.json()),
      fetch('/api/queue').then((r) => r.json()),
      fetch('/api/executions?limit=50').then((r) => r.json()),
      fetch('/api/activity?limit=40').then((r) => r.json()),
      fetch('/api/settings').then((r) => r.json()),
      fetch('/api/credentials/health').then((r) => r.json()),
      fetch('/api/actions?status=pending').then((r) => r.json()),
      fetch('/api/recent-uploads?hours=24').then((r) => r.json()),
    ])
    setAutomations(a.automations || [])
    setQueue(q.items || [])
    setExecutions(e.executions || [])
    setActivity(act.items || [])
    setSettings(s || {})
    setCreds(c || null)
    setPendingActions(pAct.actions || [])
    setRecentUploads(ru.uploads || [])
  }

  useEffect(() => {
    refreshAll()
    let ws
    let alive = true
    const connect = () => {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:'
      ws = new WebSocket(`${proto}//${location.host}/ws/live`)
      ws.onopen = () => setWsConnected(true)
      ws.onclose = () => {
        setWsConnected(false)
        if (alive) setTimeout(connect, 2500)
      }
      ws.onmessage = (evt) => {
        const msg = JSON.parse(evt.data)
        if (msg.type === 'metrics.tick') {
          setMetrics(msg.payload)
          return
        }
        setLastWsEvent(msg)
        if (msg.type === 'execution.completed' || msg.type === 'execution.failed' || msg.type === 'execution.stopped') {
          setToast(msg.type === 'execution.completed'
            ? `${msg.payload.automation_id} completed in ${msg.payload.duration_sec}s`
            : `${msg.payload.execution_id} ${msg.type.split('.')[1]}`)
          setTimeout(() => setToast(null), 6000)
        }
        refreshAll()
      }
    }
    connect()
    return () => {
      alive = false
      ws?.close()
    }
  }, [])

  const toggleAutomation = async (a) => {
    await fetch(`/api/automations/${a.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: !a.enabled }),
    })
    refreshAll()
  }

  const toggleGroup = async (group, enabled) => {
    await fetch(`/api/automations/group/${encodeURIComponent(group)}/toggle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    })
    refreshAll()
  }

  const runAutomation = async (id, dryRun = false) => {
    const r = await fetch(`/api/automations/${id}/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dry_run: dryRun, skip_publish: dryRun }),
    })
    if (r.status === 409) {
      const err = await r.json()
      setToast(err.detail)
      setTimeout(() => setToast(null), 4000)
      return
    }
    const ex = await r.json()
    setSelectedExecId(ex.id)
    refreshAll()
  }

  const execAction = async (eid, action) => {
    await fetch(`/api/executions/${eid}/${action}`, { method: 'POST' })
    refreshAll()
  }

  const askQwen = async (e) => {
    e.preventDefault()
    if (!askInput.trim() || askBusy) return
    setAskBusy(true)
    try {
      const res = await fetch('/api/assistant/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: askInput.trim() }),
      }).then((r) => r.json())
      setAskAnswer(res)
    } finally {
      setAskBusy(false)
    }
  }

  const saveSettings = async (e) => {
    e.preventDefault()
    const updated = await fetch('/api/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings),
    }).then((r) => r.json())
    setSettings(updated)
    setToast('Settings saved')
    setTimeout(() => setToast(null), 3000)
  }

  const resolveAction = async (actionId, option) => {
    const isDismiss = option.toLowerCase().includes('dismiss')
    await fetch(`/api/actions/${actionId}/resolve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision: isDismiss ? 'rejected' : 'approved', chosen_option: option }),
    })
    refreshAll()
  }

  const dismissAllActions = async () => {
    await Promise.all(
      pendingActions.map((act) =>
        fetch(`/api/actions/${act.id}/resolve`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ decision: 'rejected', chosen_option: 'Dismiss' }),
        })
      )
    )
    refreshAll()
  }

  const groups = [...new Set(automations.map((a) => a.group_name))]

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">Control Centre · Local</div>
        <button className={`nav-btn ${tab === 'dashboard' ? 'active' : ''}`} onClick={() => setTab('dashboard')}>
          <span>Dashboard</span><span className="muted">{automations.length}</span>
        </button>
        <button className={`nav-btn ${tab === 'queue' ? 'active' : ''}`} onClick={() => setTab('queue')}>
          <span>Queue & Schedule</span><span className="muted">{queue.length}</span>
        </button>
        <button className={`nav-btn ${tab === 'history' ? 'active' : ''}`} onClick={() => setTab('history')}>
          <span>Execution History</span><span className="muted">{executions.length}</span>
        </button>
        <button className={`nav-btn ${tab === 'ask' ? 'active' : ''}`} onClick={() => setTab('ask')}>
          <span>Ask Qwen (Runs)</span>
        </button>
        <button className={`nav-btn ${tab === 'chat' ? 'active' : ''}`} onClick={() => setTab('chat')}>
          <span>Qwen Chat</span>
        </button>
        <button className={`nav-btn ${tab === 'settings' ? 'active' : ''}`} onClick={() => setTab('settings')}>
          <span>Settings & Creds</span>
        </button>
      </aside>

      <div className="main-col">
        <header className="resource-bar">
          <span className={`badge ${wsConnected ? 'badge-completed' : 'badge-failed'}`}>
            {wsConnected ? 'Live WS' : 'Reconnecting'}
          </span>
          {metrics && (
            <>
              <span className="metric-pill">CPU: {metrics.cpu_pct}%</span>
              <span className="metric-pill">RAM: {metrics.ram_used_gb} / {metrics.ram_total_gb} GB</span>
              {metrics.gpu?.available && (
                <span className="metric-pill">
                  RTX 4060: {metrics.gpu.gpu_util_pct}% · VRAM {metrics.gpu.vram_used_mb}/{metrics.gpu.vram_total_mb} MB · {metrics.gpu.gpu_temp_c}°C
                </span>
              )}
              <span className="metric-pill">
                Ollama: {metrics.ollama?.loaded_models?.length ? metrics.ollama.loaded_models.map((m) => m.name).join(', ') : 'Idle'}
              </span>
            </>
          )}
          {toast && <span className="badge badge-paused" style={{ marginLeft: 'auto' }}>{toast}</span>}
        </header>

        <main className="content">
          {pendingActions.length > 0 && (
            <div className="card" style={{ borderColor: 'var(--yellow)', marginBottom: 16, background: 'rgba(210,153,34,0.08)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <strong style={{ color: '#e3b341' }}>Needs Attention · Qwen Advisor ({pendingActions.length})</strong>
                <button className="btn" onClick={dismissAllActions}>Dismiss All</button>
              </div>
              {pendingActions.map((act) => (
                <div key={act.id} style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid var(--border)' }}>
                  <div style={{ fontWeight: 600 }}>{act.title} <span className="muted">({act.automation_id})</span></div>
                  <div className="muted" style={{ margin: '4px 0 8px' }}>{act.qwen_diagnosis}</div>
                  <div className="row">
                    {(act.options || []).map((opt) => (
                      <button
                        key={opt}
                        className={`btn ${opt.toLowerCase().includes('dismiss') ? '' : 'btn-primary'}`}
                        onClick={() => resolveAction(act.id, opt)}
                      >
                        {opt}
                      </button>
                    ))}
                    <button className="btn" onClick={() => setSelectedExecId(act.execution_id)}>Inspect Run</button>
                  </div>
                </div>
              ))}
            </div>
          )}
          {tab === 'dashboard' && (
            <>
              {recentUploads.length > 0 && (
                <div className="card" style={{ marginBottom: 16 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                    <strong>Recent Uploads (Last 24h)</strong>
                    <span className="muted" style={{ fontSize: 12 }}>Auto-clears after 24h</span>
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {recentUploads.slice(0, 8).map((u) => (
                      <div key={u.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8, paddingTop: 6, borderTop: '1px solid var(--border)' }}>
                        <div>
                          <strong>{u.channel_id}</strong>{' '}
                          <span className="muted" style={{ fontSize: 12 }}>({u.episode_id}{u.slot ? ` · ${u.slot}` : ''})</span>
                        </div>
                        <div className="row" style={{ gap: 8 }}>
                          {u.links.youtube && (
                            <a className="btn btn-primary" href={u.links.youtube.url} target="_blank" rel="noreferrer">YouTube Shorts</a>
                          )}
                          {u.links.facebook && (
                            <a className="btn" href={u.links.facebook.url} target="_blank" rel="noreferrer">Facebook Reel</a>
                          )}
                          {u.links.instagram && (
                            <a className="btn" href={u.links.instagram.url} target="_blank" rel="noreferrer">Instagram ({u.links.instagram.remote_id})</a>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <div className="grid-2">
              <div>
                <div className="row" style={{ marginBottom: 14 }}>
                  <h2 style={{ margin: 0, marginRight: 'auto' }}>Automations ({automations.length})</h2>
                  {groups.map((g) => (
                    <div key={g} className="row" style={{ background: 'var(--panel)', padding: '4px 8px', borderRadius: 8, border: '1px solid var(--border)' }}>
                      <span className="muted">{g}:</span>
                      <button className="btn" style={{ padding: '2px 7px' }} onClick={() => toggleGroup(g, true)}>On</button>
                      <button className="btn" style={{ padding: '2px 7px' }} onClick={() => toggleGroup(g, false)}>Off</button>
                    </div>
                  ))}
                </div>

                <div className="cards-grid">
                  {automations.map((a) => {
                    const latest = a.latest_execution
                    let st = !a.enabled ? 'disabled' : (latest?.status || 'idle')
                    if (st === 'completed' && latest?.finished_at) {
                      const ageMs = Date.now() - Date.parse(latest.finished_at)
                      if (ageMs > 3600 * 1000) st = 'idle'
                    }
                    const lastSuccess = a.last_success_at ? a.last_success_at.slice(0, 16).replace('T', ' ') : 'Never'
                    return (
                      <div key={a.id} className="card">
                        <div className="card-header">
                          <div>
                            <strong>{a.name}</strong>
                            <div className="muted">{a.id} · {a.group_name}</div>
                          </div>
                          <span className={`badge badge-${st}`}>{st}</span>
                        </div>
                        <p className="muted" style={{ minHeight: 36 }}>{a.description}</p>
                        <div className="muted" style={{ marginBottom: 10 }}>
                          Next (IST): {a.next_run_at ? a.next_run_at.slice(0, 16).replace('T', ' ') : '—'}<br />
                          Last success: {lastSuccess}
                          {latest?.status === 'completed' && latest?.duration_sec ? ` (${latest.duration_sec}s)` : ''}
                        </div>
                        <div className="row">
                          <label className="row" style={{ cursor: 'pointer', fontSize: 12.5 }}>
                            <input type="checkbox" checked={a.enabled} onChange={() => toggleAutomation(a)} />
                            Enabled
                          </label>
                          <button className="btn btn-primary" onClick={() => runAutomation(a.id, false)}>Run</button>
                          <button className="btn" onClick={() => runAutomation(a.id, true)}>Dry Run</button>
                          {latest && <button className="btn" onClick={() => setSelectedExecId(latest.id)}>Details</button>}
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div className="card">
                  <h3 style={{ margin: '0 0 10px' }}>Active & Queued ({queue.length})</h3>
                  {queue.length === 0 && <div className="muted">No active executions.</div>}
                  {queue.map((q) => (
                    <div key={q.id} style={{ padding: 8, background: 'var(--panel-2)', borderRadius: 8, marginBottom: 8 }}>
                      <div className="row" style={{ justifyContent: 'space-between' }}>
                        <strong>{q.automation_id}</strong>
                        <span className={`badge badge-${q.status}`}>{q.status}</span>
                      </div>
                      {q.queue_reason && <div className="muted" style={{ marginTop: 4 }}>{q.queue_reason}</div>}
                      <div className="row" style={{ marginTop: 8 }}>
                        {q.status === 'running' && <button className="btn btn-warn" onClick={() => execAction(q.id, 'pause')}>Pause</button>}
                        {q.status === 'paused' && <button className="btn btn-primary" onClick={() => execAction(q.id, 'resume')}>Resume</button>}
                        <button className="btn btn-danger" onClick={() => execAction(q.id, 'stop')}>Stop</button>
                        <button className="btn" onClick={() => setSelectedExecId(q.id)}>Logs</button>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="card" style={{ flex: 1 }}>
                  <h3 style={{ margin: '0 0 10px' }}>Live Activity Feed</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 420, overflowY: 'auto' }}>
                    {activity.map((item) => (
                      <div key={item.id} style={{ fontSize: 12.5, borderBottom: '1px solid var(--border)', paddingBottom: 6 }}>
                        <div className="muted">{item.ts?.slice(11, 19)} · {item.event_type}</div>
                        <div>{item.summary}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
            </>
          )}

          {tab === 'queue' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div className="card">
                <h2 style={{ marginTop: 0 }}>Execution Queue ({queue.length})</h2>
                {queue.length === 0 ? (
                  <div className="muted">No running, queued, or paused executions right now.</div>
                ) : (
                  <table>
                    <thead>
                      <tr><th>Automation</th><th>Status</th><th>Slot</th><th>Priority</th><th>Queue Reason</th><th>Actions</th></tr>
                    </thead>
                    <tbody>
                      {queue.map((q) => (
                        <tr key={q.id}>
                          <td><strong>{q.name || q.automation_id}</strong><div className="muted">{q.automation_id}</div></td>
                          <td><span className={`badge badge-${q.status}`}>{q.status}</span></td>
                          <td>{q.slot || 'manual'}</td>
                          <td>{q.priority}</td>
                          <td className="muted">{q.queue_reason || '—'}</td>
                          <td>
                            <div className="row">
                              {q.status === 'running' && <button className="btn btn-warn" onClick={() => execAction(q.id, 'pause')}>Pause</button>}
                              {q.status === 'paused' && <button className="btn btn-primary" onClick={() => execAction(q.id, 'resume')}>Resume</button>}
                              <button className="btn btn-danger" onClick={() => execAction(q.id, 'stop')}>Stop</button>
                              <button className="btn" onClick={() => setSelectedExecId(q.id)}>Logs</button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>

              <div className="card">
                <h2 style={{ marginTop: 0 }}>Staggered Daily Schedule (Asia/Kolkata)</h2>
                <table>
                  <thead>
                    <tr><th>Channel</th><th>Group</th><th>Scheduled Slots (IST)</th><th>Priority</th><th>GPU Heavy</th><th>Next Run</th></tr>
                  </thead>
                  <tbody>
                    {automations.map((a) => (
                      <tr key={a.id}>
                        <td><strong>{a.name}</strong><div className="muted">{a.id}</div></td>
                        <td>{a.group_name}</td>
                        <td>{(a.schedule || []).map((s) => `${s.time} (${s.slot})`).join(', ')}</td>
                        <td>{a.priority}</td>
                        <td>{a.requires_gpu ? 'Yes' : 'Light'}</td>
                        <td>{a.next_run_at || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === 'history' && (
            <div className="card">
              <div className="row" style={{ marginBottom: 12, justifyContent: 'space-between' }}>
                <h2 style={{ margin: 0 }}>Execution History</h2>
                <div className="row">
                  <a className="btn" href="/api/executions/export?format=json" download="executions.json">Export JSON</a>
                  <a className="btn" href="/api/executions/export?format=csv" download="executions.csv">Export CSV</a>
                </div>
              </div>
              <table>
                <thead>
                  <tr><th>Automation</th><th>Trigger / Slot</th><th>Status</th><th>Started</th><th>Duration</th><th>Action</th></tr>
                </thead>
                <tbody>
                  {executions.map((ex) => (
                    <tr key={ex.id}>
                      <td><strong>{ex.automation_id}</strong></td>
                      <td>{ex.trigger_type} {ex.slot ? `(${ex.slot})` : ''}</td>
                      <td><span className={`badge badge-${ex.status}`}>{ex.status}</span></td>
                      <td className="muted">{ex.started_at?.slice(0, 19).replace('T', ' ')}</td>
                      <td>{ex.duration_sec ? `${ex.duration_sec}s` : '—'}</td>
                      <td><button className="btn" onClick={() => setSelectedExecId(ex.id)}>Inspect</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {tab === 'ask' && (
            <div className="card" style={{ maxWidth: 820 }}>
              <h2 style={{ marginTop: 0 }}>Ask Qwen About Executions</h2>
              <p className="muted">Grounded strictly in SQLite execution history, stages, and logs (separate from general Qwen Chat).</p>
              <form onSubmit={askQwen} className="row" style={{ marginBottom: 14 }}>
                <input
                  style={{ flex: 1 }}
                  placeholder="e.g., Why did my Instagram upload fail? or What completed today?"
                  value={askInput}
                  onChange={(e) => setAskInput(e.target.value)}
                />
                <button className="btn btn-primary" type="submit" disabled={askBusy}>
                  {askBusy ? 'Analyzing...' : 'Ask Qwen'}
                </button>
              </form>
              {askAnswer && (
                <div className="card" style={{ background: 'var(--panel-2)' }}>
                  <div className="muted" style={{ marginBottom: 8 }}>
                    Model: {askAnswer.model} · Inspected {askAnswer.executions_inspected} executions
                  </div>
                  <MarkdownCode text={askAnswer.answer} />
                </div>
              )}
            </div>
          )}

          {tab === 'chat' && <QwenChatPage />}

          {tab === 'settings' && (
            <div className="grid-2">
              <form className="card" onSubmit={saveSettings}>
                <h2 style={{ marginTop: 0 }}>Settings (Ollama, GPU Thresholds & Retention)</h2>
                {Object.entries(settings).map(([k, v]) => (
                  <div key={k} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, gap: 12 }}>
                    <label style={{ fontSize: 13 }}>{k}</label>
                    {typeof v === 'boolean' ? (
                      <input type="checkbox" checked={v} onChange={(e) => setSettings({ ...settings, [k]: e.target.checked })} />
                    ) : (
                      <input
                        style={{ width: 220 }}
                        value={String(v)}
                        onChange={(e) => setSettings({ ...settings, [k]: isNaN(Number(e.target.value)) || e.target.value === '' ? e.target.value : Number(e.target.value) })}
                      />
                    )}
                  </div>
                ))}
                <button className="btn btn-primary" type="submit">Save Settings</button>
              </form>

              <div className="card">
                <h2 style={{ marginTop: 0 }}>Credential Health (Read-Only)</h2>
                <p className="muted">Secrets stay strictly in backend `.env` and are never exposed to the browser.</p>
                {creds && (
                  <table>
                    <thead><tr><th>Channel</th><th>YT</th><th>IG</th><th>FB</th></tr></thead>
                    <tbody>
                      {Object.entries(creds.channels || {}).map(([cid, st]) => (
                        <tr key={cid}>
                          <td>{cid}</td>
                          <td>{st.youtube_ready ? '✅' : '⚠️'}</td>
                          <td>{st.instagram_ready ? '✅' : '⚠️'}</td>
                          <td>{st.facebook_ready ? '✅' : '⚠️'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          )}
        </main>
      </div>

      <ExecutionModal
        executionId={selectedExecId}
        onClose={() => setSelectedExecId(null)}
        wsEvent={lastWsEvent}
      />
    </div>
  )
}
