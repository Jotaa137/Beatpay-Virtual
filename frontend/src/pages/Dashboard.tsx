import React, { useEffect, useState } from 'react'
import React, { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { cuentaService, tarjetaService, movimientoService } from '../services/api'
import { Cuenta, Tarjeta, Movimiento } from '../types'

export const Dashboard: React.FC = () => {
  const { user } = useAuth()
  const [cuentas, setCuentas] = useState<Cuenta[]>([])
  const [tarjetas, setTarjetas] = useState<Tarjeta[]>([])
  const [movimientos, setMovimientos] = useState<Movimiento[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const loadData = async () => {
      try {
        const [cRes, tRes, mRes] = await Promise.all([
          cuentaService.list(),
          tarjetaService.list(),
          movimientoService.list(),
        ])
        setCuentas(cRes)
        setTarjetas(tRes)
        setMovimientos(mRes.slice(0, 5))
      } catch (err) {
        console.error('Error cargando dashboard:', err)
      } finally {
        setLoading(false)
      }
    }
    loadData()
  }, [])

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-50">
        <div className="animate-spin h-6 w-6 border-4 border-beatpay-500 border-t-transparent rounded-full"></div>
      </div>
    )
  }

  const totalSaldo = cuentas.reduce((sum, c) => sum + c.saldo, 0)
  const totalPresupuesto = cuentas.reduce((sum, c) => sum + c.presupuesto, 0)

  return (
    <div className="p-6">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-1">Resumen de tu cuenta financiera</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="flex items-center gap-1 px-2 py-1 bg-gray-100 rounded text-sm text-gray-600">
            {user?.first_name} {user?.last_name}
          </span>
        </div>
      </div>

      {/* Tarjetas de resumen */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Saldo Total</p>
              <p className="text-2xl font-bold text-gray-900">${totalSaldo.toLocaleString()}</p>
            </div>
            <div className="w-10 h-10 bg-blue-100 rounded flex items-center justify-center text-blue-600">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2-3 .895-3-2-1.343-2-3-2z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Presupuesto Total</p>
              <p className="text-2xl font-bold text-gray-900">${totalPresupuesto.toLocaleString()}</p>
            </div>
            <div className="w-10 h-10 bg-green-100 rounded flex items-center justify-center text-green-600">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2-3 .895-3-2-1.343-2-3-2z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Tarjetas Activas</p>
              <p className="text-2xl font-bold text-gray-900">{tarjetas.filter(t => t.estado === 'Activa').length}</p>
            </div>
            <div className="w-10 h-10 bg-green-100 rounded flex items-center justify-center text-green-600">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2-3 .895-3-2-1.343-2-3-2z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Movimientos Recientes</p>
              <p className="text-2xl font-bold text-gray-900">{movimientos.length}</p>
            </div>
            <div className="w-10 h-10 bg-purple-100 rounded flex items-center justify-center text-purple-600">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2-3 .895-3-2-1.343-2-3-2z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Tarjetas */}
        <div className="card">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-bold text-gray-900">Tarjetas</h2>
          </div>
          <div className="overflow-hidden">
            <table className="w-full text-left">
              <thead>
                <tr className="text-xs text-gray-500 border-b border-gray-200">
                  <th className="px-4 py-3">NÃºmero</th>
                  <th className="px-4 py-3">Tipo</th>
                  <th className="px-4 py-3 text-right">Saldo</th>
                  <th className="px-4 py-3">Estado</th>
                </tr>
              </thead>
              <tbody>
                {tarjetas.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="px-4 py-4 text-center text-gray-500">
                      Sin tarjetas registradas
                    </td>
                  </tr>
                ) : (
                  tarjetas.map((tarjeta) => (
                    <tr key={tarjeta.id} className="border-b border-gray-100 last:border-0">
                      <td className="px-4 py-3 text-sm font-medium text-gray-900">{tarjeta.numero}</td>
                      <td className="px-4 py-3 text-sm text-gray-600">{tarjeta.tipo}</td>
                      <td className="px-4 py-3 text-sm text-right font-medium text-gray-900">${tarjeta.saldo.toLocaleString()}</td>
                      <td className="px-4 py-3 text-sm">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          tarjeta.estado === 'Activa'
                            ? 'bg-green-100 text-green-800'
                            : tarjeta.estado === 'Bloqueada'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-red-100 text-red-800'
                        }`}>
                          {tarjeta.estado}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Movimientos recientes */}
        <div className="card">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-bold text-gray-900">Movimientos Recientes</h2>
          </div>
          <div className="overflow-hidden">
            <table className="w-full text-left">
              <thead>
                <tr className="text-xs text-gray-500 border-b border-gray-200">
                  <th className="px-4 py-3">Fecha</th>
                  <th className="px-4 py-3">DescripciÃ³n</th>
                  <th className="px-4 py-3 text-right">Monto</th>
                  <th className="px-4 py-3">Estado</th>
                </tr>
              </thead>
              <tbody>
                {movimientos.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="px-4 py-4 text-center text-gray-500">
                      Sin movimientos registrados
                    </td>
                  </tr>
                ) : (
                  movimientos.map((mov) => (
                    <tr key={mov.id} className="border-b border-gray-100 last:border-0">
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {new Date(mov.fecha).toLocaleDateString('es-CL')}
                      </td>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900">{mov.descripcion}</td>
                      <td className="px-4 py-3 text-sm text-right font-medium">
                        {mov.estado === 'Completado' ? '-' : '+'}
                        ${mov.monto.toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-sm">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          mov.estado === 'Completado'
                            ? 'bg-green-100 text-green-800'
                            : mov.estado === 'Pendiente'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-red-100 text-red-800'
                        }`}>
                          {mov.estado}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}















































