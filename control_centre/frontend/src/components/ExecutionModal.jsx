import React, { useEffect, useState } from 'react'

export default function ExecutionModal({ executionId, onClose, wsEvent }) {
  const [detail, setDetail] = useState(null)
  const [askInput, setAskInput] = useState('')
  const [askAnswer, setAskAnswer] = useState(null)
  const [askBusy, setAskBusy] = useState(false)

  const askRunQwen = async (e) => {
    e.preventDefault()
    if (!askInput.trim() || askBusy) return
    setAskBusy(true)
    try {
      const res = await fetch('/api/assistant/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: askInput.trim(), execution_id: executionId }),
      }).then((r) => r.json())
      setAskAnswer(res.answer)
    } finally {
      setAskBusy(false)
    }
  }

  const load = async () => {
    if (!executionId) return
    const d = await fetch(`/api/executions/${executionId}`).then((r) => r.json())
    setDetail(d)
  }

  useEffect(() => {
    setAskInput('')
    setAskAnswer(null)
    setAskBusy(false)
    load()
  }, [executionId])

  useEffect(() => {
    if (!wsEvent || !executionId) return
    if (wsEvent.payload?.execution_id === executionId) {
      load()
    }
  }, [wsEvent])

  if (!executionId) return null
  if (!detail) {
    return (
      <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.72)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 50 }}>
        <div className="card" style={{ padding: 24 }}>
          <div>Loading execution details...</div>
          <button className="btn" style={{ marginTop: 12 }} onClick={onClose}>Close</button>
        </div>
      </div>
    )
  }

  const act = async (action) => {
    await fetch(`/api/executions/${executionId}/${action}`, { method: 'POST' })
    load()
  }

  return (
    <div style={{
      position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.72)', display: 'flex',
      alignItems: 'center', justifyContent: 'center', zIndex: 50, padding: 20,
    }}>
      <div className="card" style={{ width: 'min(920px, 96vw)', maxHeight: '90vh', overflowY: 'auto' }}>
        <div className="card-header">
          <div>
            <h3 style={{ margin: 0 }}>{detail.automation_id}</h3>
            <div className="muted">Execution ID: {detail.id} · Trigger: {detail.trigger_type} {detail.slot ? `(${detail.slot})` : ''}</div>
          </div>
          <div className="row">
            <span className={`badge badge-${detail.status}`}>{detail.status}</span>
            <button className="btn" onClick={onClose}>Close</button>
          </div>
        </div>

        <div className="row" style={{ marginBottom: 14 }}>
          {detail.status === 'running' && (
            <>
              <button className="btn btn-warn" onClick={() => act('pause')}>Cooperative Pause</button>
              <button className="btn btn-danger" onClick={() => act('stop')}>Stop (Job Object)</button>
              <button className="btn btn-danger" title="Emergency OS process suspend - may hold GPU or file locks" onClick={() => act('force-suspend')}>
                Force Suspend (Unsafe)
              </button>
            </>
          )}
          {(detail.status === 'paused' || detail.status === 'failed') && (
            <>
              <button className="btn btn-primary" onClick={() => act('resume')}>Resume from Checkpoint</button>
              {detail.status === 'paused' && (
                <button className="btn btn-danger" onClick={() => act('stop')}>Stop</button>
              )}
            </>
          )}
        </div>

        {detail.ai_summary && (
          <div className="card" style={{ background: 'var(--panel-2)', marginBottom: 14 }}>
            <strong>Qwen AI Summary</strong>
            <div style={{ marginTop: 6, fontSize: 13.5, whiteSpace: 'pre-wrap' }}>{detail.ai_summary}</div>
          </div>
        )}

        {detail.error_message && (
          <div className="card" style={{ borderColor: 'var(--red)', marginBottom: 14 }}>
            <strong style={{ color: '#ff7b72' }}>Error:</strong> {detail.error_message}
          </div>
        )}

        <h4 style={{ margin: '10px 0 6px' }}>Stage Timeline</h4>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 14 }}>
          {(detail.stages || []).map((s) => (
            <div key={s.stage_index} style={{ display: 'flex', justifyContent: 'space-between', padding: '7px 10px', background: 'var(--panel-2)', borderRadius: 6 }}>
              <span>{s.stage_index + 1}. {s.stage_name}</span>
              <span className={`badge badge-${s.status === 'pending' ? 'idle' : s.status}`}>{s.status}</span>
            </div>
          ))}
        </div>

        {(detail.outputs || []).length > 0 && (
          <>
            <h4 style={{ margin: '10px 0 6px' }}>Generated Outputs & Uploads</h4>
            <ul>
              {detail.outputs.map((o) => (
                <li key={o.id} className="muted">
                  {o.output_type} {o.platform ? `(${o.platform})` : ''}: {o.remote_url || o.local_path}
                </li>
              ))}
            </ul>
          </>
        )}

        <h4 style={{ margin: '10px 0 6px' }}>Ask Qwen About This Run</h4>
        <form onSubmit={askRunQwen} className="row" style={{ marginBottom: 10 }}>
          <input
            style={{ flex: 1 }}
            placeholder="Ask Qwen about this execution's logs, errors, or progress..."
            value={askInput}
            onChange={(e) => setAskInput(e.target.value)}
          />
          <button className="btn btn-primary" type="submit" disabled={askBusy}>
            {askBusy ? 'Analyzing...' : 'Ask Qwen'}
          </button>
        </form>
        {askAnswer && (
          <div className="card" style={{ background: 'var(--panel-2)', marginBottom: 14, fontSize: 13.5, whiteSpace: 'pre-wrap' }}>
            {askAnswer}
          </div>
        )}

        <h4 style={{ margin: '10px 0 6px' }}>Logs</h4>
        <div className="logs-box">
          {(detail.logs || []).map((l) => `[${l.ts}] [${l.level}] ${l.message}`).join('\n') || 'No logs recorded yet.'}
        </div>
      </div>
    </div>
  )
}
