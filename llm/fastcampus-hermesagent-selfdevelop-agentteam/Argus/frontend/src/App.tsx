import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import './App.css'

type LoginResponse = {
  success: boolean
  data?: { user: { id: string; email: string; username: string | null }; tokens: { accessToken: string; expiresIn: number } }
  error?: { code?: string; message?: string }
  message?: string
}

export function LoginForm() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [rememberMe, setRememberMe] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (isLoading) return
    setError('')
    setIsLoading(true)
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL ?? ''}/api/auth/login`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'include',
        body: JSON.stringify({ email, password }),
      })
      const result = await response.json() as LoginResponse
      if (!response.ok || !result.success || !result.data?.tokens?.accessToken) {
        setError(result.error?.message ?? result.message ?? '이메일 또는 비밀번호를 확인해주세요.')
        return
      }
      const storage = rememberMe ? localStorage : sessionStorage
      storage.setItem('argus.accessToken', result.data.tokens.accessToken)
      ;(rememberMe ? sessionStorage : localStorage).removeItem('argus.accessToken')
      navigate('/todos', { replace: true })
    } catch {
      setError('네트워크 오류가 발생했습니다. 연결을 확인하고 다시 시도해주세요.')
    } finally {
      setIsLoading(false)
    }
  }

  return <main className="login-page">
    <section className="login-card" aria-labelledby="login-title">
      <header className="brand"><span className="brand-mark" aria-hidden="true">A</span><div><p className="brand-name">Argus</p><p className="brand-caption">당신의 하루를 정리하세요</p></div></header>
      <div className="welcome"><p className="eyebrow">다시 만나 반가워요</p><h1 id="login-title">로그인</h1><p>계정에 로그인하고 할 일을 이어가세요.</p></div>
      <form onSubmit={handleSubmit}>
        <label className="field-label" htmlFor="email">이메일 주소</label>
        <input id="email" name="email" type="email" autoComplete="email" placeholder="이메일 주소" value={email} onChange={e => setEmail(e.target.value)} required />
        <div className="password-label"><label className="field-label" htmlFor="password">비밀번호</label><Link to="/forgot-password">비밀번호를 잊으셨나요?</Link></div>
        <div className="password-control"><input id="password" name="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" placeholder="비밀번호" value={password} onChange={e => setPassword(e.target.value)} required /><button className="visibility-toggle" type="button" aria-label={showPassword ? '비밀번호 숨기기' : '비밀번호 표시'} aria-pressed={showPassword} onClick={() => setShowPassword(value => !value)}>{showPassword ? '숨기기' : '보기'}</button></div>
        <label className="remember"><input type="checkbox" checked={rememberMe} onChange={e => setRememberMe(e.target.checked)} /> <span>로그인 상태 유지</span></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="submit-button" type="submit" disabled={isLoading}>{isLoading ? <><span className="spinner" aria-hidden="true" /> 로그인 중...</> : '로그인'}</button>
      </form>
      <footer className="signup-prompt">아직 계정이 없으신가요? <Link to="/register">회원가입</Link></footer>
      <p className="secure-note"><span aria-hidden="true">▣</span> 안전하게 보호되는 로그인</p>
    </section>
  </main>
}

export default LoginForm
