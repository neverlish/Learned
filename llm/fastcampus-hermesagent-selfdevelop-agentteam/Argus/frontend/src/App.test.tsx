import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { LoginForm } from './App'
import '@testing-library/jest-dom/vitest'

function renderLogin() {
  const router = createMemoryRouter([{ path: '/', element: <LoginForm /> }, { path: '/todos', element: <div>TODO 목록</div> }], { initialEntries: ['/'] })
  return { router, ...render(<RouterProvider router={router} />) }
}
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); vi.stubGlobal('fetch', vi.fn()) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

describe('로그인 폼', () => {
  it('성공 시 API 호출, 토큰 저장 및 TODO 경로로 이동한다', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ success: true, data: { user: { id: 'u1', email: 'user@example.com', username: null }, tokens: { accessToken: 'access-token', expiresIn: 900 } } }), { status: 200 }))
    const user = userEvent.setup(); const { router } = renderLogin()
    await user.type(screen.getByLabelText('이메일 주소'), 'user@example.com'); await user.type(screen.getByLabelText('비밀번호'), 'correct-password'); await user.click(screen.getByRole('checkbox')); await user.click(screen.getByRole('button', { name: '로그인' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/todos'))
    expect(fetch).toHaveBeenCalledWith('/api/auth/login', expect.objectContaining({ method: 'POST', credentials: 'include', body: JSON.stringify({ email: 'user@example.com', password: 'correct-password' }) }))
    expect(localStorage.getItem('argus.accessToken')).toBe('access-token')
  })
  it('Remember Me 미선택 시 토큰을 탭 세션에만 저장한다', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ success: true, data: { user: { id: 'u1', email: 'u@e.co', username: null }, tokens: { accessToken: 'session-token', expiresIn: 900 } } }), { status: 200 }))
    const user = userEvent.setup(); renderLogin(); await user.type(screen.getByLabelText('이메일 주소'), 'u@e.co'); await user.type(screen.getByLabelText('비밀번호'), 'password'); await user.click(screen.getByRole('button', { name: '로그인' }))
    await waitFor(() => expect(sessionStorage.getItem('argus.accessToken')).toBe('session-token')); expect(localStorage.getItem('argus.accessToken')).toBeNull()
  })
  it('비밀번호 표시/숨김 토글을 제공한다', async () => {
    renderLogin(); const input = screen.getByLabelText('비밀번호'); expect(input).toHaveAttribute('type', 'password')
    await userEvent.click(screen.getByRole('button', { name: '비밀번호 표시' })); expect(input).toHaveAttribute('type', 'text')
    await userEvent.click(screen.getByRole('button', { name: '비밀번호 숨기기' })); expect(input).toHaveAttribute('type', 'password')
  })
  it('서버 인증 실패 메시지를 표시한다', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ success: false, error: { code: 'INVALID_CREDENTIALS', message: '이메일 또는 비밀번호가 올바르지 않습니다.' } }), { status: 401 }))
    renderLogin(); await userEvent.type(screen.getByLabelText('이메일 주소'), 'bad@example.com'); await userEvent.type(screen.getByLabelText('비밀번호'), 'bad-password'); await userEvent.click(screen.getByRole('button', { name: '로그인' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('이메일 또는 비밀번호가 올바르지 않습니다.')
  })
  it('네트워크 오류 안내와 재시도를 허용한다', async () => {
    vi.mocked(fetch).mockRejectedValue(new Error('offline')); renderLogin(); await userEvent.type(screen.getByLabelText('이메일 주소'), 'a@b.co'); await userEvent.type(screen.getByLabelText('비밀번호'), 'password'); await userEvent.click(screen.getByRole('button', { name: '로그인' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('네트워크 오류'); expect(screen.getByRole('button', { name: '로그인' })).toBeEnabled()
  })
  it('요청 중에는 제출 버튼을 비활성화한다', async () => {
    let resolveRequest!: (response: Response) => void; vi.mocked(fetch).mockReturnValue(new Promise(resolve => { resolveRequest = resolve }))
    renderLogin(); await userEvent.type(screen.getByLabelText('이메일 주소'), 'a@b.co'); await userEvent.type(screen.getByLabelText('비밀번호'), 'password'); await userEvent.click(screen.getByRole('button', { name: '로그인' }))
    expect(screen.getByRole('button', { name: /로그인 중/ })).toBeDisabled(); resolveRequest(new Response(JSON.stringify({ success: false, message: '실패' }), { status: 401 }))
  })
})
