import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { Navbar } from './components/Navbar'
import { Sidebar } from './components/Sidebar'
import { Login } from './pages/Login'
import { Dashboard } from './pages/Dashboard'
import { Cuentas } from './pages/Cuentas'
import { Tarjetas } from './pages/Tarjetas'
import { Movimientos } from './pages/Movimientos'
import { Transferencias } from './pages/Transferencias'

// Rutas públicas (no requieren autenticación)
const PublicRoutes: React.FC = () => (
  <Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/" element={<Navigate to="/login" replace />} />
    <Route path="*" element={<Navigate to="/login" replace />} />
  </Routes>
)

// Rutas privadas (requieren autenticación)
const PrivateRoutes: React.FC = () => {
  const { isAuthenticated } = useAuth()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return (
    <Routes>
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/cuentas" element={<Cuentas />} />
      <Route path="/tarjetas" element={<Tarjetas />} />
      <Route path="/movimientos" element={<Movimientos />} />
      <Route path="/transferencias" element={<Transferencias />} />
    </Routes>
  )
}

export const App: React.FC = () => (
  <Router>
    <AuthProvider>
      <Navbar />
      <div className="flex h-screen overflow-hidden">
        <Sidebar />
        <div className="flex-1 overflow-y-auto bg-gray-50">
          <Routes>
            <Route path="/" element={<Navigate to="/login" replace />} />
            <Route path="/login" element={<Login />} />
            <Route path="/" element={<PrivateRoutes />} />
          </Routes>
        </div>
      </div>
    </AuthProvider>
  </Router>
)
