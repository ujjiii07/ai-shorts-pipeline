import React, { useState } from 'react'

export default function MarkdownCode({ text }) {
  const [copiedIdx, setCopiedIdx] = useState(null)
  const parts = String(text || '').split(/(```[\s\S]*?```)/g)

  const copyCode = (code, idx) => {
    navigator.clipboard.writeText(code)
    setCopiedIdx(idx)
    setTimeout(() => setCopiedIdx(null), 1500)
  }

  return (
    <div style={{ lineHeight: 1.55, fontSize: 13.5 }}>
      {parts.map((part, i) => {
        if (part.startsWith('```') && part.endsWith('```')) {
          const inner = part.slice(3, -3).replace(/^[a-zA-Z0-9_-]+\n/, '')
          return (
            <div key={i} className="code-block">
              <button className="btn copy-btn" onClick={() => copyCode(inner, i)}>
                {copiedIdx === i ? 'Copied' : 'Copy'}
              </button>
              <pre style={{ margin: 0 }}>{inner}</pre>
            </div>
          )
        }
        return (
          <div key={i} style={{ whiteSpace: 'pre-wrap' }}>
            {part}
          </div>
        )
      })}
    </div>
  )
}
