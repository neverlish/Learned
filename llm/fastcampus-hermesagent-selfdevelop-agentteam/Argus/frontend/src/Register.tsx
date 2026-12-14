import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import './Register.css'

type RegisterResult = { success?: boolean; message?: string; errorCode?: string; error?: { code?: string; message?: string }; data?: { user?: { id: string; email: string; username: string | null; accountStatus?: string } } }
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function strengthOf(password: string) {
  if (!password) return 0
  const score = Number(password.length >= 8) + Number(/[a-z]/.test(password) && /[A-Z]/.test(password)) + Number(/[0-9]/.test(password)) + Number(/[^A-Za-z0-9]/.test(password))
  return score < 2 ? 1 : score < 3 ? 2 : 3
}

export function RegisterForm() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [username, setUsername] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [agreed, setAgreed] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const navigate = useNavigate()
  const strength = strengthOf(password)
  const emailError = email.length > 0 && !EMAIL_RE.test(email) ? '올바른 이메일 형식이 아닙니다' : ''
  const passwordError = password.length > 0 && (password.length < 8 || password.length > 128 || !/[a-z]/.test(password) || !/[A-Z]/.test(password) || !/[0-9]/.test(password)) ? '비밀번호는 8자 이상 128자 이하이며 영문 대소문자와 숫자를 포함해야 합니다' : ''
  const matchError = confirmPassword.length > 0 && password !== confirmPassword

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (isLoading) return
    setError(''); setSuccess('')
    if (!email.trim()) { setError('이메일을 입력해주세요.'); return }
    if (!EMAIL_RE.test(email)) { setError('올바른 이메일 형식이 아닙니다.'); return }
    if (password.length < 8 || password.length > 128 || !/[a-z]/.test(password) || !/[A-Z]/.test(password) || !/[0-9]/.test(password)) { setError('비밀번호는 8자 이상 128자 이하이며 영문 대소문자와 숫자를 포함해야 합니다.'); return }
    if (password !== confirmPassword) { setError('비밀번호가 일치하지 않습니다.'); return }
    if (!agreed) { setError('이용약관에 동의해주세요.'); return }
    setIsLoading(true)
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL ?? ''}/api/auth/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email.trim(), password, ...(username.trim() ? { username: username.trim() } : {}) }) })
      let result: RegisterResult = {}
      try { result = await response.json() as RegisterResult } catch { /* malformed response handled below */ }
      if (!response.ok || !result.success || !result.data?.user?.id) {
        const code = result.errorCode ?? result.error?.code
        const messages: Record<string, string> = { EMAIL_INVALID: '올바른 이메일 형식이 아닙니다.', EMAIL_DUPLICATE: '이미 사용 중인 이메일입니다.', USERNAME_DUPLICATE: '이미 사용 중인 닉네임입니다.', PASSWORD_WEAK: '비밀번호 조건을 확인해주세요.', VALIDATION_ERROR: '입력한 정보를 확인해주세요.', RATE_LIMITED: '가입 시도가 너무 많습니다. 잠시 후 다시 시도해주세요.' }
        setError(messages[code ?? ''] ?? '회원가입에 실패했습니다. 입력한 정보를 확인해주세요.')
        return
      }
      setSuccess(result.message ?? '회원가입이 완료되었습니다. 로그인해주세요.')
    } catch {
      setError('네트워크 오류가 발생했습니다. 연결을 확인하고 다시 시도해주세요.')
    } finally { setIsLoading(false) }
  }

  return <main className="register-page"><section className="register-card" aria-labelledby="register-title">
    <header className="register-brand"><span className="register-mark" aria-hidden="true">A</span><div><p className="register-brand-name">Argus</p><p className="register-brand-caption">당신의 하루를 정리하세요</p></div></header>
    <div className="register-welcome"><p className="register-eyebrow">새로운 시작</p><h1 id="register-title">회원가입</h1><p>간단한 정보로 계정을 만들어보세요.</p></div>
    <form onSubmit={handleSubmit} noValidate>
      <div className="register-field"><label htmlFor="register-email">이메일 주소</label><input id="register-email" type="email" autoComplete="email" placeholder="이메일 주소" value={email} onChange={e => { setEmail(e.target.value); setError('') }} aria-invalid={Boolean(emailError)} aria-describedby={emailError ? 'register-email-error' : undefined} />{emailError && <p className="register-field-error" id="register-email-error">{emailError}</p>}</div>
      <div className="register-field"><label htmlFor="register-password">비밀번호</label><div className="register-password"><input id="register-password" type={showPassword ? 'text' : 'password'} autoComplete="new-password" placeholder="비밀번호 (8자 이상)" value={password} onChange={e => { setPassword(e.target.value); setError('') }} aria-invalid={Boolean(passwordError)} aria-describedby="password-strength"/><button type="button" className="register-toggle" aria-label={showPassword ? '비밀번호 숨기기' : '비밀번호 표시'} aria-pressed={showPassword} onClick={() => setShowPassword(v => !v)}>{showPassword ? '숨기기' : '보기'}</button></div><div className={`strength strength-${strength}`} id="password-strength" aria-live="polite"><span className="strength-bars"><i/><i/><i/></span><span>{strength === 0 ? '8자 이상, 영문 대소문자와 숫자 포함' : ['','약함','중간','강함'][strength]}</span></div>{passwordError && <p className="register-field-error">{passwordError}</p>}</div>
      <div className="register-field"><label htmlFor="register-confirm">비밀번호 확인</label><div className="register-password"><input id="register-confirm" type={showConfirm ? 'text' : 'password'} autoComplete="new-password" placeholder="비밀번호 확인" value={confirmPassword} onChange={e => { setConfirmPassword(e.target.value); setError('') }} aria-invalid={Boolean(matchError)} aria-describedby={confirmPassword ? 'confirm-feedback' : undefined}/><button type="button" className="register-toggle" aria-label={showConfirm ? '확인 비밀번호 숨기기' : '확인 비밀번호 표시'} aria-pressed={showConfirm} onClick={() => setShowConfirm(v => !v)}>{showConfirm ? '숨기기' : '보기'}</button></div>{confirmPassword && <p className={`register-match ${matchError ? 'invalid' : password === confirmPassword ? 'valid' : ''}`} id="confirm-feedback" aria-live="polite">{matchError ? '비밀번호가 일치하지 않습니다' : password === confirmPassword ? '✓ 비밀번호가 일치합니다' : ''}</p>}</div>
      <div className="register-field"><label htmlFor="register-username">닉네임 <span>(선택)</span></label><input id="register-username" autoComplete="nickname" placeholder="닉네임 (선택)" value={username} onChange={e => setUsername(e.target.value)} maxLength={100}/></div>
      <label className="register-terms"><input type="checkbox" checked={agreed} onChange={e => { setAgreed(e.target.checked); setError('') }}/><span><Link to="/terms">이용약관</Link>에 동의합니다 <em>(필수)</em></span></label>
      {error && <p className="register-alert" role="alert">{error}</p>}
      {success && <div className="register-success" role="status"><p>{success}</p><button type="button" onClick={() => navigate('/login', { replace: true })}>로그인하기</button></div>}
      <button className="register-submit" type="submit" disabled={isLoading || Boolean(success)}>{isLoading && <span className="register-spinner" aria-hidden="true"/>}{isLoading ? '가입 중...' : '가입하기'}</button>
    </form>
    <footer className="register-footer">이미 계정이 있으신가요? <Link to="/login">로그인</Link></footer>
  </section></main>
}

export default RegisterForm
