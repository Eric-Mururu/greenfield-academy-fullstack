import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import { SchoolProvider } from './school/SchoolContext.jsx'
import { AuthProvider } from './auth/AuthContext.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <SchoolProvider>
      <AuthProvider>
        <App />
      </AuthProvider>
    </SchoolProvider>
  </StrictMode>,
)
