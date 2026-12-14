import React, { useState, useEffect } from 'react'
import { cuentaService, transferenciaService } from '../services/api'
import { Cuenta, TransferenciaResponse } from '../types'

export const Transferencias: React.FC = () => {
  const [cuentas, setCuentas] = useState<Cuenta[]>([])
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [formData, setFormData] = useState({
    cuenta_origen: '',
    cuenta_destino: '',
    monto: '',
    descripcion: '',
  })
  const [error, setError] = useState<string | null>(null)
  const [exito, setExito] = useState<TransferenciaResponse | null>(null)

  useEffect(() => {
    cuentaService.list()
      .then((data) => setCuentas(data))
      .catch(() => setError('Error al cargar cuentas'))
      .finally(() => setLoading(false))
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSending(true)

    try {
      const response = await transferenciaService.create({
        cuenta_origen: parseInt(formData.cuenta_origen),
        cuenta_destino: parseInt(formData.cuenta_destino),
        monto: parseInt(formData.monto),
        descripcion: formData.descripcion,
      })
      setExito(response)
      setFormData({ cuenta_origen: '', cuenta_destino: '', monto: '', descripcion: '' })
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error al crear transferencia')
    } finally {
      setSending(false)
    }
  }

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-50">
        <div className="animate-spin h-6 w-6 border-4 border-beatpay-500 border-t-transparent rounded-full"></div>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Transferencias</h1>
          <p className="text-gray-600 mt-1">Transfiere fondos entre cuentas</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Formulario de transferencia */}
        <div className="card">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-bold text-gray-900">Nueva Transferencia</h2>
          </div>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                Cuenta de Origen
              </label>
              <select
                name="cuenta_origen"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-beatpay-500 focus:border-beatpay-500 outline-none"
                value={formData.cuenta_origen}
                onChange={(e) => setFormData({ ...formData, cuenta_origen: e.target.value })}
                required
              >
                <option value="">Seleccionar cuenta</option>
                {cuentas.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.id} - {cuenta.usuario} (${cuenta.saldo.toLocaleString()})
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                Cuenta de Destino
              </label>
              <select
                name="cuenta_destino"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-beatpay-500 focus:border-beatpay-500 outline-none"
                value={formData.cuenta_destino}
                onChange={(e) => setFormData({ ...formData, cuenta_destino: e.target.value })}
                required
              >
                <option value="">Seleccionar cuenta</option>
                {cuentas.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.id} - {c.usuario} (${c.saldo.toLocaleString()})
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                Monto
              </label>
              <input
                type="number"
                name="monto"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-beatpay-500 focus:border-beatpay-500 outline-none"
                value={formData.monto}
                onChange={(e) => setFormData({ ...formData, monto: e.target.value })}
                min="1"
                required
              />
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                Descripción
              </label>
              <input
                type="text"
                name="descripcion"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-beatpay-500 focus:border-beatpay-500 outline-none"
                value={formData.descripcion}
                onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
              />
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-2 rounded-md text-sm">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={sending}
              className="w-full btn-beatpay disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {sending ? 'Procesando...' : 'Realizar Transferencia'}
            </button>
          </form>
        </div>

        {/* Resultado de transferencia */}
        <div className="card">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-bold text-gray-900">Resultado</h2>
          </div>
          {exito ? (
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <h3 className="text-lg font-bold text-green-800 mb-2">Transferencia Realizada</h3>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-gray-600">ID</p>
                  <p className="font-medium text-gray-900">#{exito.id}</p>
                </div>
                <div>
                  <p className="text-gray-600">Monto</p>
                  <p className="font-medium text-gray-900">${exito.monto.toLocaleString()}</p>
                </div>
                <div>
                  <p className="text-gray-600">Estado</p>
                  <p className="font-medium text-green-700">{exito.estado}</p>
                </div>
                <div>
                  <p className="text-gray-600">Fecha</p>
                  <p className="font-medium text-gray-900">{new Date(exito.fecha).toLocaleString('es-CL')}</p>
                </div>
                <div>
                  <p className="text-gray-600">Descripción</p>
                  <p className="font-medium text-gray-900">{exito.descripcion}</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              No hay transferencia reciente
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
