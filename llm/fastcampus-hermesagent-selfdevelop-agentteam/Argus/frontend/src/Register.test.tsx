import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { RegisterForm } from './Register'
import '@testing-library/jest-dom/vitest'

function renderRegister() {
  const router = createMemoryRouter([{ path: '/register', element: <RegisterForm /> }, { path: '/login', element: <div>로그인 화면</div> }], { initialEntries: ['/register'] })
  return { router, ...render(<RouterProvider router={router} />) }
}
beforeEach(() => { vi.stubGlobal('fetch', vi.fn()) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
async function fillRequired(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('이메일 주소'), 'person@example.com')
  await user.type(document.getElementById('register-password')!, 'StrongPass1')
  await user.type(document.getElementById('register-confirm')!, 'StrongPass1')
  await user.click(screen.getByRole('checkbox'))
}

describe('회원가입 폼', () => {
  it('이메일 형식을 입력 중에 검사한다', async () => {
    renderRegister(); await userEvent.type(screen.getByLabelText('이메일 주소'), 'bad')
    expect(screen.getByText('올바른 이메일 형식이 아닙니다')).toBeInTheDocument()
  })
  it('비밀번호 표시 토글과 강도 및 일치 피드백을 제공한다', async () => {
    renderRegister(); const user = userEvent.setup(); const password = document.getElementById('register-password') as HTMLInputElement
    await user.type(password, 'StrongPass1'); expect(screen.getByText('강함')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: '비밀번호 표시' })); expect(password).toHaveAttribute('type', 'text')
    const confirm = document.getElementById('register-confirm') as HTMLInputElement
    await user.type(confirm, 'StrongPass1'); expect(screen.getByText('✓ 비밀번호가 일치합니다')).toBeInTheDocument()
  })
  it('필수 입력 전에는 API를 부르지 않고 약관 동의를 요구한다', async () => {
    renderRegister(); const user = userEvent.setup()
    await user.type(screen.getByLabelText('이메일 주소'), 'person@example.com'); await user.type(document.getElementById('register-password')!, 'StrongPass1'); await user.type(document.getElementById('register-confirm')!, 'StrongPass1')
    await user.click(screen.getByRole('button', { name: '가입하기' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('이용약관에 동의해주세요'); expect(fetch).not.toHaveBeenCalled()
  })
  it('성공 시 계약에 맞는 요청을 보내고 로그인 이동을 제공한다', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ success: true, message: '회원가입이 완료되었습니다.', data: { user: { id: 'u1', email: 'person@example.com', username: 'person', accountStatus: 'ACTIVE' } } }), { status: 201 }))
    const user = userEvent.setup(); const { router } = renderRegister(); await fillRequired(user); await user.type(screen.getByLabelText(/닉네임/), 'person')
    await user.click(screen.getByRole('button', { name: '가입하기' }))
    expect(await screen.findByRole('status')).toHaveTextContent('회원가입이 완료되었습니다.')
    expect(fetch).toHaveBeenCalledWith('/api/auth/register', expect.objectContaining({ method: 'POST', body: JSON.stringify({ email: 'person@example.com', password: 'StrongPass1', username: 'person' }) }))
    await user.click(screen.getByRole('button', { name: '로그인하기' })); await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
  })
  it('미등록 내부 오류의 서버 메시지를 노출하지 않고 일반 안내를 표시한다', async () => {
    const sensitive = 'DB connection string: postgres://private-secret'
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ success: false, message: sensitive, errorCode: 'INTERNAL_ERROR', error: { message: sensitive } }), { status: 500 }))
    const user = userEvent.setup(); renderRegister(); await fillRequired(user); await user.click(screen.getByRole('button', { name: '가입하기' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('회원가입에 실패했습니다. 입력한 정보를 확인해주세요.')
    expect(screen.queryByText(sensitive)).not.toBeInTheDocument()
  })
  it('서버 중복 오류와 네트워크 오류를 표시하며 재시도할 수 있다', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ success: false, message: '이미 사용 중인 이메일입니다.', errorCode: 'EMAIL_DUPLICATE' }), { status: 400 })).mockRejectedValueOnce(new Error('offline'))
    const user = userEvent.setup(); renderRegister(); await fillRequired(user); await user.click(screen.getByRole('button', { name: '가입하기' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('이미 사용 중인 이메일입니다.')
    await user.click(screen.getByRole('button', { name: '가입하기' })); expect(await screen.findByRole('alert')).toHaveTextContent('네트워크 오류'); expect(screen.getByRole('button', { name: '가입하기' })).toBeEnabled()
  })
  it('요청 중에는 중복 제출을 막고 로딩을 표시한다', async () => {
    let resolveRequest!: (response: Response) => void; vi.mocked(fetch).mockReturnValue(new Promise(resolve => { resolveRequest = resolve }))
    const user = userEvent.setup(); renderRegister(); await fillRequired(user); await user.click(screen.getByRole('button', { name: '가입하기' }))
    expect(screen.getByRole('button', { name: '가입 중...' })).toBeDisabled()
    resolveRequest(new Response(JSON.stringify({ success: false, message: '실패', errorCode: 'INTERNAL_ERROR' }), { status: 500 }))
  })
})
