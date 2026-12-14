import React from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { LogOut, Menu, PanelLeft, CreditCard, BarChart3, Wallet, Send } from 'lucide-react'

export const Navbar: React.FC = () => {
  const { user, logout, isAuthenticated } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  if (!isAuthenticated) return null

  return (
    <nav className="bg-beatpay-600 text-white shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-beatpay-400 rounded flex items-center justify-center font-bold text-white">
              B
            </div>
            <span className="font-bold text-xl tracking-tight">BeatPay Virtual</span>
          </div>

          <div className="flex items-center gap-6">
            <nav className="hidden md:flex">
              <Link
                to="/dashboard"
                className={`text-white hover:text-beatpay-200 transition-colors px-3 py-2 rounded-md ${
                  window.location.pathname === '/dashboard' ? 'bg-beatpay-700' : 'bg-transparent'
                }`}
              >
                <BarChart3 className="w-4 h-4 mr-2" /> Dashboard
              </Link>
              <Link
                to="/cuentas"
                className={`text-white hover:text-beatpay-200 transition-colors px-3 py-2 rounded-md ${
                  window.location.pathname.startsWith('/cuentas') ? 'bg-beatpay-700' : 'bg-transparent'
                }`}
              >
                <Wallet className="w-4 h-4 mr-2" /> Cuentas
              </Link>
              <Link
                to="/tarjetas"
                className={`text-white hover:text-beatpay-200 transition-colors px-3 py-2 rounded-md ${
                  window.location.pathname.startsWith('/tarjetas') ? 'bg-beatpay-700' : 'bg-transparent'
                }`}
              >
                <CreditCard className="w-4 h-4 mr-2" /> Tarjetas
              </Link>
              <Link
                to="/movimientos"
                className={`text-white hover:text-beatpay-200 transition-colors px-3 py-2 rounded-md ${
                  window.location.pathname.startsWith('/movimientos') ? 'bg-beatpay-700' : 'bg-transparent'
                }`}
              >
                <BarChart3 className="w-4 h-4 mr-2" /> Movimientos
              </Link>
              <Link
                to="/transferencias"
                className={`text-white hover:text-beatpay-200 transition-colors px-3 py-2 rounded-md ${
                  window.location.pathname.startsWith('/transferencias') ? 'bg-beatpay-700' : 'bg-transparent'
                }`}
              >
                <Send className="w-4 h-4 mr-2" /> Transferencias
              </Link>
            </nav>

            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2 text-sm">
                <div className="w-6 h-6 rounded-full bg-beatpay-300 flex items-center justify-center text-beatpay-900 text-xs font-bold">
                  {user?.first_name?.[0]}{user?.last_name?.[0]}
                </div>
                <span>{user?.first_name} {user?.last_name}</span>
              </div>
              <button
                onClick={handleLogout}
                className="flex items-center gap-2 px-3 py-1.5 bg-beatpay-700 hover:bg-beatpay-800 rounded-md text-sm transition-colors"
              >
                <LogOut className="w-4 h-4 mr-2" />
                Cerrar sesión
              </button>
            </div>
          </div>
        </div>
      </div>
    </nav>
  )
}
