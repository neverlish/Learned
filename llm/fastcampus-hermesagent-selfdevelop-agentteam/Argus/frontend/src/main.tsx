import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { LoginForm } from './App'
import { RegisterForm } from './Register'
import './index.css'

const router = createBrowserRouter([
  { path: '/', element: <LoginForm /> },
  { path: '/login', element: <LoginForm /> },
  { path: '/register', element: <RegisterForm /> },
  { path: '/terms', element: <main className="login-page"><section className="login-card"><h1>이용약관</h1><p>서비스 이용약관은 준비 중입니다.</p><a href="/register">회원가입으로 돌아가기</a></section></main> },
  { path: '/forgot-password', element: <main className="login-page"><section className="login-card"><h1>비밀번호 찾기</h1><p>비밀번호 찾기 기능은 준비 중입니다.</p><a href="/login">로그인으로 돌아가기</a></section></main> },
  { path: '/todos', element: <main className="login-page"><section className="login-card"><h1>로그인 완료</h1><p>TODO 화면은 준비 중입니다.</p></section></main> },
])

createRoot(document.getElementById('root')!).render(<StrictMode><RouterProvider router={router} /></StrictMode>)
