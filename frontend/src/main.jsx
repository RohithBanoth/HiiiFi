import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

function Welcome() {
  const [status, setStatus] = useState('Checking')

  async function checkConnection() {
    setStatus('Checking')
    try {
      const response = await fetch('/health', {
        signal: AbortSignal.timeout(5000),
        cache: 'no-store',
      })
      const data = await response.json()
      const ready = response.ok && data.app === 'HiiiFi Messenger' && data.status === 'ok'
      setStatus(ready ? 'Connected' : 'Unavailable')
    } catch {
      setStatus('Unavailable')
    }
  }

  useEffect(() => { checkConnection() }, [])

  return (
    <main>
      <svg viewBox="0 0 320 200" aria-hidden="true">
        <g transform="rotate(-9 120 90)">
          <path fill="#5044ea" d="M105 23h39a61 61 0 0 1 0 122h-35l-47 18 9-28A61 61 0 0 1 105 23Z"/>
          <g fill="white">
            <circle cx="92" cy="83" r="7"/>
            <circle cx="117" cy="83" r="7"/>
            <circle cx="142" cy="83" r="7"/>
          </g>
        </g>
        <g transform="rotate(9 212 120)">
          <path fill="#67e3bd" stroke="#f8f8ff" strokeWidth="6" d="M199 68h24a52 52 0 0 1 32 93l7 22-36-11h-27a52 52 0 0 1 0-104Z"/>
          <path fill="none" stroke="#142c3f" strokeWidth="6" strokeLinecap="round" d="M192 109v7m34-7v7m-32 15q15 16 30 0"/>
        </g>
        <path fill="#ffae38" d="m239 11 5 16 15 5-15 5-5 16-5-16-15-5 15-5Z"/>
        <path fill="#988afc" d="m31 104 4 11 11 4-11 4-4 11-4-11-11-4 11-4Z"/>
      </svg>
      <h1>Welcome to <span>HiiiFi Messenger</span></h1>
      <p>Every conversation starts with a hello.</p>
      <div role="status" className={status}>
        Backend &middot; {status}
      </div>
      <button disabled={status === 'Checking'} onClick={checkConnection}>
        Check connection
      </button>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<Welcome />)
