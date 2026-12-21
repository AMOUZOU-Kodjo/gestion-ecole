import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClientProvider } from '@tanstack/react-query'
import './styles/theme.css'
import { AuthProvider } from './app/AuthProvider.jsx'
import { ToastProvider } from './app/ToastProvider.jsx'
import { AppRouter } from './app/router.jsx'
import { queryClient } from './app/query.js'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ToastProvider>
          <AppRouter />
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  </StrictMode>,
)
