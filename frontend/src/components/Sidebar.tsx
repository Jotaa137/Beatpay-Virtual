import React from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { PanelLeft, CreditCard, BarChart3, Wallet, Send, LogOut } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export const Sidebar: React.FC = () => {
  const { user, logout, isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  if (!isAuthenticated) return null

  const menuItems = [
    { icon: PanelLeft, label: 'Dashboard', href: '/dashboard' },
    { icon: Wallet, label: 'Cuentas', href: '/cuentas' },
    { icon: CreditCard, label: 'Tarjetas', href: '/tarjetas' },
    { icon: BarChart3, label: 'Movimientos', href: '/movimientos' },
    { icon: Send, label: 'Transferencias', href: '/transferencias' },
  ]

  return (
    <aside className="hidden md:flex fixed inset-y-0 left-0 z-50 w-64 bg-white border-r border-gray-200">
      <div className="flex h-16 items-center justify-between px-6 bg-white border-b border-gray-200">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-beatpay-600 rounded flex items-center justify-center font-bold text-white text-sm">
            B
          </div>
          <span className="font-bold text-lg tracking-tight">BeatPay</span>
        </div>
      </div>

      <nav className="mt-6 px-3 space-y-1">
        {menuItems.map((item) => {
          const isActive = location.pathname.startsWith(item.href)
          return (
            <Link
              key={item.label}
              to={item.href}
              className={`flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                isActive
                  ? 'bg-beatpay-50 text-beatpay-700'
                  : 'text-gray-600 hover:bg-gray-50 hover:text-beatpay-600'
              }`}
            >
              <item.icon className="w-4 h-4" />
              {item.label}
            </Link>
          )
        })}
      </nav>

      <div className="mt-auto p-6 border-t border-gray-200">
        <div className="flex items-center gap-3 px-3">
          <div className="w-8 h-8 rounded-full bg-beatpay-300 flex items-center justify-center text-beatpay-900 text-xs font-bold">
            {user?.first_name?.[0]}{user?.last_name?.[0]}
          </div>
          <div className="flex flex-col">
            <p className="text-sm font-medium text-gray-900">{user?.first_name} {user?.last_name}</p>
            <p className="text-xs text-gray-500">{user?.username}</p>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="mt-3 w-full flex items-center gap-2 px-3 py-2 text-sm font-medium text-gray-600 bg-gray-50 hover:bg-gray-100 rounded-md transition-colors"
        >
          <LogOut className="w-4 h-4 mr-2" />
          Cerrar sesión
        </button>
      </div>
    </aside>
  )
}
