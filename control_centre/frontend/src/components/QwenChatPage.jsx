import React, { useEffect, useRef, useState } from 'react'
import MarkdownCode from './MarkdownCode.jsx'

export default function QwenChatPage() {
  const [models, setModels] = useState([])
  const [convs, setConvs] = useState([])
  const [activeConv, setActiveConv] = useState(null)
  const [input, setInput] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [streamText, setStreamText] = useState('')
  const bottomRef = useRef(null)

  const loadConvs = async () => {
    const r = await fetch('/api/chat/conversations').then((x) => x.json())
    setConvs(r.conversations || [])
    return r.conversations || []
  }

  const selectConv = async (id) => {
    const c = await fetch(`/api/chat/conversations/${id}`).then((x) => x.json())
    setActiveConv(c)
  }

  useEffect(() => {
    fetch('/api/ollama/tags')
      .then((x) => x.json())
      .then((d) => setModels(d.models || []))
    loadConvs().then((list) => {
      if (list.length > 0) selectConv(list[0].id)
    })
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [activeConv?.messages?.length, streamText])

  const createNewChat = async () => {
    const c = await fetch('/api/chat/conversations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: models[0]?.name || 'qwen3.5:9b', language_mode: 'en' }),
    }).then((x) => x.json())
    await loadConvs()
    setActiveConv(c)
  }

  const deleteConv = async (id, e) => {
    e.stopPropagation()
    await fetch(`/api/chat/conversations/${id}`, { method: 'DELETE' })
    const list = await loadConvs()
    if (activeConv?.id === id) {
      setActiveConv(null)
      if (list.length > 0) selectConv(list[0].id)
    }
  }

  const updateActiveSettings = async (patch) => {
    if (!activeConv) return
    const updated = await fetch(`/api/chat/conversations/${activeConv.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }).then((x) => x.json())
    setActiveConv(updated)
    loadConvs()
  }

  const sendMessage = async (e) => {
    e.preventDefault()
    if (!input.trim() || streaming) return
    let target = activeConv
    if (!target) {
      target = await fetch('/api/chat/conversations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: models[0]?.name || 'qwen3.5:9b' }),
      }).then((x) => x.json())
      setActiveConv(target)
    }
    const text = input.trim()
    setInput('')
    setStreaming(true)
    setStreamText('')
    setActiveConv((prev) => ({
      ...prev,
      messages: [...(prev?.messages || []), { role: 'user', content: text }],
    }))

    try {
      const resp = await fetch(`/api/chat/conversations/${target.id}/messages/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: text }),
      })
      const reader = resp.body.getReader()
      const dec = new TextDecoder()
      let buf = ''
      let acc = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buf += dec.decode(value, { stream: true })
        const lines = buf.split('\n')
        buf = lines.pop() || ''
        for (const ln of lines) {
          if (ln.startsWith('data: ')) {
            const payload = JSON.parse(ln.slice(6))
            if (payload.delta) {
              acc += payload.delta
              setStreamText(acc)
            }
          }
        }
      }
      await selectConv(target.id)
      await loadConvs()
    } finally {
      setStreaming(false)
      setStreamText('')
    }
  }

  return (
    <div className="chat-wrap">
      <div className="chat-list">
        <button className="btn btn-primary" onClick={createNewChat}>+ New Qwen Chat</button>
        {convs.map((c) => (
          <div
            key={c.id}
            onClick={() => selectConv(c.id)}
            style={{
              padding: '8px 10px',
              borderRadius: 8,
              cursor: 'pointer',
              background: activeConv?.id === c.id ? 'rgba(79,140,255,0.18)' : 'transparent',
              border: '1px solid ' + (activeConv?.id === c.id ? 'rgba(79,140,255,0.4)' : 'transparent'),
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <span style={{ fontSize: 13, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{c.title}</span>
            <button className="btn btn-danger" style={{ padding: '2px 6px', fontSize: 11 }} onClick={(e) => deleteConv(c.id, e)}>×</button>
          </div>
        ))}
      </div>

      <div className="chat-main">
        <div style={{ padding: '10px 14px', borderBottom: '1px solid var(--border)', display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          <strong style={{ fontSize: 14 }}>Local Qwen Chat</strong>
          <select
            value={activeConv?.model || 'qwen3.5:9b'}
            disabled={!activeConv || streaming}
            onChange={(e) => updateActiveSettings({ model: e.target.value })}
          >
            {models.map((m) => (
              <option key={m.name} value={m.name}>{m.name} ({m.size_gb} GB)</option>
            ))}
          </select>
          <select
            value={activeConv?.language_mode || 'en'}
            disabled={!activeConv || streaming}
            onChange={(e) => updateActiveSettings({ language_mode: e.target.value })}
          >
            <option value="en">English Mode</option>
            <option value="hinglish">Hinglish Mode</option>
          </select>
          <label className="muted">
            ctx:
            <input
              type="number"
              style={{ width: 78, marginLeft: 4 }}
              value={activeConv?.params?.num_ctx || 6144}
              disabled={!activeConv || streaming}
              onChange={(e) => updateActiveSettings({ params: { num_ctx: Number(e.target.value) } })}
            />
          </label>
          <label className="muted">
            temp:
            <input
              type="number"
              step="0.1"
              min="0"
              max="2"
              style={{ width: 64, marginLeft: 4 }}
              value={activeConv?.params?.temperature ?? 0.6}
              disabled={!activeConv || streaming}
              onChange={(e) => updateActiveSettings({ params: { temperature: Number(e.target.value) } })}
            />
          </label>
        </div>

        <div className="chat-msgs">
          {!activeConv && <div className="muted">Create or select a conversation to chat with local Ollama models.</div>}
          {(activeConv?.messages || []).map((m, idx) => (
            <div key={idx} className={m.role === 'user' ? 'msg-user' : 'msg-assistant'}>
              <MarkdownCode text={m.content} />
            </div>
          ))}
          {streaming && (
            <div className="msg-assistant">
              <MarkdownCode text={streamText || 'Thinking...'} />
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={sendMessage} style={{ padding: 12, borderTop: '1px solid var(--border)', display: 'flex', gap: 8 }}>
          <input
            style={{ flex: 1 }}
            placeholder="Message local Qwen (English or Hinglish)..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={streaming}
          />
          <button className="btn btn-primary" type="submit" disabled={streaming}>
            {streaming ? 'Streaming...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  )
}
