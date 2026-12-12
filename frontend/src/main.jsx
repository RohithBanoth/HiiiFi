import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { auth } from './api'
import './style.css'

function Signup({ onSuccess }) {
  const [questions, setQuestions] = useState([])
  const [selected, setSelected] = useState(['', '', ''])
  const [names, setNames] = useState(['', ''])
  const [manual, setManual] = useState(null)
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [token, setToken] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [pending, setPending] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [emailError, setEmailError] = useState('')
  const [wait, setWait] = useState(0)

  useEffect(() => {
    auth('security-questions').then(setQuestions).catch(() => setError('Cannot load questions. Refresh to retry.'))
  }, [])

  useEffect(() => {
    if (!wait) return
    const timer = setTimeout(() => setWait(wait - 1), 1000)
    return () => clearTimeout(timer)
  }, [wait])

  const suggestion = names.map(s => s.trim()).filter(Boolean).join('_').toLowerCase()
    .replace(/[^a-z0-9_]/g, '').slice(0, 32)
  const score = [password.length >= 8, /[A-Z]/.test(password), /[a-z]/.test(password),
    /[0-9]/.test(password), /[^A-Za-z0-9\s]/.test(password)].filter(Boolean).length
  const busy = Boolean(pending)

  async function run(action, body) {
    if (busy) return
    setError('')
    setEmailError('')
    setNotice('')
    setPending(action)
    try {
      const data = await auth(action, body)
      if (action === 'send-otp') {
        setWait(60)
        setOtp('')
        setNotice(data.message)
      } else if (action === 'verify-otp') {
        setToken(data.verification_token)
        setOtp('')
        setNotice('Email verified.')
      } else onSuccess()
    } catch (err) {
      if (action === 'signup') setError(err.message)
      else setEmailError(err.message)
      if (action === 'signup' && err.message === 'Verify your email again.') setToken('')
    } finally {
      setPending('')
    }
  }

  function submit(event) {
    event.preventDefault()
    if (!token) return setError('Verify your email first.')
    if (score < 5) return setError('Meet all password requirements.')
    if (password !== confirm) return setError('Passwords must match.')
    const form = new FormData(event.currentTarget)
    run('signup', {
      first_name: names[0], last_name: names[1], username: manual ?? suggestion,
      email, password, confirm_password: confirm, verification_token: token,
      answers: selected.map((id, i) => ({ question_id: Number(id), answer: form.get('answer' + i) })),
    })
  }

  return <form onSubmit={submit}>
    <strong><i>◉</i> HiiiFi</strong>
    <h1>Create Account</h1>
    <p>Join your local HiiiFi network.</p>
    <fieldset disabled={busy}>
      <div className="pair">
        {['First name', 'Last name'].map((title, i) => <label key={title}>{title}
          <input placeholder={title} required maxLength={60} value={names[i]} autoComplete={i ? 'family-name' : 'given-name'}
            onChange={e => setNames(names.map((n, j) => j === i ? e.target.value : n))}/>
        </label>)}
      </div>
      <label>Username
        <input placeholder="Choose your username" autoComplete="username" required pattern="[a-zA-Z0-9_]{3,32}" maxLength={32}
          title="3-32 letters, numbers or underscores" value={manual ?? suggestion}
          onChange={e => setManual(e.target.value.toLowerCase())}/>
      </label>
      <small>Suggested from your name. You can edit it. Use 3–32 letters, numbers or underscores.</small>
      <label>Email address
          <input placeholder="Enter your email address" required type="email" autoComplete="email" value={email} maxLength={254}
            onChange={e => {
              setEmail(e.target.value); setToken(''); setOtp(''); setWait(0); setNotice(''); setError(''); setEmailError('')
            }}/>
        </label>
      <h2>Email verification</h2>
      <div className="verification">
        <button type="button" disabled={!email || !!wait || !!token} onClick={() => run('send-otp', { email })}>
          {token ? 'Verified' : pending === 'send-otp' ? 'Sending…' : wait ? 'Resend ' + wait + 's' : 'Send OTP'}
        </button>
        {!token && <div className="row">
        <label>Enter 6-digit OTP
          <input inputMode="numeric" autoComplete="one-time-code" placeholder="000000" maxLength={6}
            value={otp} onChange={e => setOtp(e.target.value.replace(/\D/g, ''))}/>
        </label>
        <button type="button" disabled={otp.length !== 6 || !email} onClick={() => run('verify-otp', { email, otp })}>
          {pending === 'verify-otp' ? 'Verifying…' : 'Verify OTP'}
        </button>
      </div>}
        {notice ? <small role="status">{notice}</small> : <small>We will send a verification code to your email address.</small>}
        {emailError && <div role="alert" className="error">{emailError}</div>}
      </div>
      <h2>Password security</h2>
      <input aria-label="Password" placeholder="Password" type="password" required maxLength={128}
        autoComplete="new-password" value={password} onChange={e => setPassword(e.target.value)}/>
      <meter aria-label="Password strength" max="5" low="3" high="5" optimum="5" value={score}/>
      <small>{password && (score === 5 ? 'Strong · ' : score >= 3 ? 'Fair · ' : 'Weak · ')}
        8+ characters, uppercase, lowercase, number, special character.</small>
      <input aria-label="Confirm password" placeholder="Confirm password" type="password" required maxLength={128}
        autoComplete="new-password" value={confirm} onChange={e => setConfirm(e.target.value)}/>
      {confirm && confirm !== password && <small className="error">Passwords must match.</small>}
      <h2>Account recovery</h2>
      <small>Choose three different questions and private answers.</small>
      {selected.map((id, i) => <div className="question" key={i}>
        <select aria-label={'Question ' + (i + 1)} required value={id}
          onChange={e => setSelected(selected.map((v, j) => j === i ? e.target.value : v))}>
          <option value="">Select security question {i + 1}</option>
          {questions.map(q => <option key={q.id} value={q.id}
            disabled={id !== String(q.id) && selected.includes(String(q.id))}>{q.text}</option>)}
        </select>
        <input key={id} aria-label={'Private answer ' + (i + 1)} name={'answer' + i}
          required type="password" placeholder={'Security answer ' + (i + 1)} autoComplete="off" maxLength={128}/>
      </div>)}
      <button disabled={!questions.length} className="primary">{pending === 'signup' ? 'Creating…' : 'Create Account'}</button>
    </fieldset>
    {error && <div role="alert" className="error">{error}</div>}
  </form>
}

function App() {
  const [page, setPage] = useState(location.hash)
  const [created, setCreated] = useState(false)
  useEffect(() => {
    function navigate() {
      setPage(location.hash)
      if (location.hash !== '#signin') setCreated(false)
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  const signin = page === '#signin'
  return <main>
    <aside>
      <div/>
      <section>
        <b aria-hidden="true">⌁</b><h2>Welcome Back!</h2>
        <p>Already have an account? Sign in to continue.</p>
        <a href="#signin">Sign In</a>
      </section>
      <footer>Connect. Chat. Stay local.</footer>
    </aside>
    {signin ? <section className="placeholder">
      {created && <p role="status">Account created successfully.</p>}
      <h1>Sign In</h1><p>Sign In is coming soon.</p><a href="#signup">Back to Create Account</a>
    </section> : <Signup onSuccess={() => { setCreated(true); location.hash = 'signin' }}/>}
  </main>
}

createRoot(document.getElementById('root')).render(<App />)
