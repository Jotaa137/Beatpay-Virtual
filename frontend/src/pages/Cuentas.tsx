import React, { useEffect, useState } from 'react'
import { cuentaService } from '../services/api'
import { Cuenta } from '../types'

export const Cuentas: React.FC = () => {
  const [cuentas, setCuentas] = useState<Cuenta[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    cuentaService.list()
      .then((data) => setCuentas(data))
      .catch(() => setError('Error al cargar cuentas'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-50">
        <div className="animate-spin h-6 w-6 border-4 border-beatpay-500 border-t-transparent rounded-full"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-50">
        <div className="text-center">
          <h2 className="text-xl font-bold text-gray-900 mb-2">Error al cargar cuentas</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="btn-beatpay"
          >
            Reintentar
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Cuentas</h1>
          <p className="text-gray-600 mt-1">Gestiona tus cuentas financieras</p>
        </div>
      </div>

      <div className="card">
        <div className="overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="text-xs text-gray-500 border-b border-gray-200">
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Usuario</th>
                <th className="px-4 py-3 text-right">Presupuesto</th>
                <th className="px-4 py-3 text-right">Saldo</th>
                <th className="px-4 py-3">Solicitud Cupo</th>
              </tr>
            </thead>
            <tbody>
              {cuentas.length === 0 ? (
                <tr>
                  <td colSpan="5" className="px-4 py-8 text-center text-gray-500">
                    No hay cuentas registradas
                  </td>
                </tr>
              ) : (
                cuentas.map((cuenta) => (
                  <tr key={cuenta.id} className="border-b border-gray-100 last:border-0">
                    <td className="px-4 py-3 text-sm font-medium text-gray-900">#{cuenta.id}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">{cuenta.usuario}</td>
                    <td className="px-4 py-3 text-sm text-right text-gray-600">${cuenta.presupuesto.toLocaleString()}</td>
                    <td className="px-4 py-3 text-sm text-right font-medium text-gray-900">${cuenta.saldo.toLocaleString()}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">
                      {cuenta.solicitud_cupo ? `${cuenta.solicitud_cupo.toLocaleString()}` : '—'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
