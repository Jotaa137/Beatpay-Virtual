import React, { useEffect, useState } from 'react'
import { tarjetaService } from '../services/api'
import { Tarjeta } from '../types'

export const Tarjetas: React.FC = () => {
  const [tarjetas, setTarjetas] = useState<Tarjeta[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    tarjetaService.list()
      .then((data) => setTarjetas(data))
      .catch(() => setError('Error al cargar tarjetas'))
      .finally(() => setLoading(false))
  }, [])

  const toggleEstado = async (tarjeta: Tarjeta) => {
    try {
      if (tarjeta.estado === 'Activa') {
        await tarjetaService.bloquear(tarjeta.id)
      } else {
        await tarjetaService.activar(tarjeta.id)
      }
      setTarjetas(tarjetas.map((t) =>
        t.id === tarjeta.id ? { ...t, estado: t.estado === 'Activa' ? 'Bloqueada' : 'Activa' } : t
      ))
    } catch {
      setError('Error al cambiar el estado de la tarjeta')
    }
  }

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
          <h2 className="text-xl font-bold text-gray-900 mb-2">Error al cargar tarjetas</h2>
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
          <h1 className="text-2xl font-bold text-gray-900">Tarjetas</h1>
          <p className="text-gray-600 mt-1">Gestiona tus tarjetas virtuales</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {tarjetas.map((tarjeta) => (
          <div key={tarjeta.id} className="card">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h3 className="text-lg font-bold text-gray-900">{tarjeta.numero}</h3>
                <p className="text-sm text-gray-500">{tarjeta.cliente_nombre}</td>
              </div>
              <div className="flex flex-col items-end">
                <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                  tarjeta.estado === 'Activa'
                    ? 'bg-green-100 text-green-800'
                    : tarjeta.estado === 'Bloqueada'
                      ? 'bg-yellow-100 text-yellow-800'
                      : 'bg-red-100 text-red-800'
                }`}>
                  {tarjeta.estado}
                </span>
              </div>
            </div>

            <div className="flex items-end justify-between mb-4">
              <div className="flex items-baseline gap-1">
                <span className="text-2xl font-bold text-gray-900">${tarjeta.saldo.toLocaleString()}</span>
                <span className="text-sm text-gray-500">CLP</span>
              </div>
              <button
                onClick={() => toggleEstado(tarjeta)}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  tarjeta.estado === 'Activa'
                    ? 'bg-red-50 text-red-600 hover:bg-red-100'
                    : 'bg-green-50 text-green-600 hover:bg-green-100'
                }`}
              >
                {tarjeta.estado === 'Activa' ? 'Bloquear' : 'Activar'}
              </button>
            </div>

            <div className="grid grid-cols-3 gap-2 text-xs text-gray-500">
              <div>
                <p className="text-gray-600">Tipo</p>
                <p className="text-gray-900 font-medium">{tarjeta.tipo}</p>
              </div>
              <div>
                <p className="text-gray-600">Banco</p>
                <p className="text-gray-900 font-medium">{tarjeta.banco_nombre}</p>
              </div>
              <div>
                <p className="text-gray-600">Vencimiento</p>
                <p className="text-gray-900 font-medium">{tarjeta.fecha_vencimiento || '—'}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
