import axios, { AxiosError } from 'axios'
import { LoginCredentials, AuthResponse, Cuenta, Tarjeta, Movimiento, Transaccion, InstrumentoFinanciero, Cliente, TransferenciaData, TransferenciaResponse } from '../types'

const API_BASE_URL = '/api/v0'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Interceptor para agregar token JWT a cada petición
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Interceptor para manejar respuestas de error (401 = token expirado)
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authService = {
  login: async (credentials: LoginCredentials): Promise<AuthResponse> => {
    const response = await api.post<AuthResponse>('/auth/login/', credentials)
    const { access, refresh } = response.data
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
    return response.data
  },

  logout: async (): Promise<void> => {
    const refresh = localStorage.getItem('refresh_token')
    if (refresh) {
      try {
        await api.post('/auth/logout/', { refresh })
      } catch {
        // Ignorar errores al hacer logout
      }
    }
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  },

  getMe: async (): Promise<UserType> => {
    const response = await api.get<UserType>('/auth/me/')
    return response.data
  },
}

export const cuentaService = {
  list: async (): Promise<Cuenta[]> => {
    const response = await api.get<Cuenta[]>('/cuentas/')
    return response.data
  },

  create: async (presupuesto: number): Promise<Cuenta> => {
    const response = await api.post<Cuenta>('/cuentas/crear/', { presupuesto })
    return response.data
  },

  getDetail: async (id: number): Promise<Cuenta> => {
    const response = await api.get<Cuenta>(`/cuentas/${id}/`)
    return response.data
  },

  update: async (id: number, data: Partial<Cuenta>): Promise<Cuenta> => {
    const response = await api.patch<Cuenta>(`/cuentas/${id}/actualizar/`, data)
    return response.data
  },

  getSaldo: async (id: number): Promise<{ cuenta: number; saldo: number; moneda: string }> => {
    const response = await api.get<{ cuenta: number; saldo: number; moneda: string }>(`/cuentas/${id}/saldo/`)
    return response.data
  },

  getMovimientos: async (id: number, params?: { estado?: string; fecha_desde?: string; fecha_hasta?: string }): Promise<Movimiento[]> => {
    const response = await api.get<Movimiento[]>(`/cuentas/${id}/movimientos/`, { params })
    return response.data
  },
}

export const tarjetaService = {
  list: async (): Promise<Tarjeta[]> => {
    const response = await api.get<Tarjeta[]>('/tarjetas/')
    return response.data
  },

  create: async (data: { banco: number; tipo?: string; estado?: string; saldo?: number }): Promise<Tarjeta> => {
    const response = await api.post<Tarjeta>('/tarjetas/crear/', data)
    return response.data
  },

  getDetail: async (id: number): Promise<Tarjeta> => {
    const response = await api.get<Tarjeta>(`/tarjetas/${id}/`)
    return response.data
  },

  update: async (id: number, data: Partial<Tarjeta>): Promise<Tarjeta> => {
    const response = await api.patch<Tarjeta>(`/tarjetas/${id}/actualizar/`, data)
    return response.data
  },

  bloquear: async (id: number): Promise<{ detail: string; estado: string }> => {
    const response = await api.post<{ detail: string; estado: string }>(`/tarjetas/${id}/bloquear/`)
    return response.data
  },

  activar: async (id: number): Promise<{ detail: string; estado: string }> => {
    const response = await api.post<{ detail: string; estado: string }>(`/tarjetas/${id}/activar/`)
    return response.data
  },
}

export const movimientoService = {
  list: async (): Promise<Movimiento[]> => {
    const response = await api.get<Movimiento[]>('/movimientos/')
    return response.data
  },

  getDetail: async (id: number): Promise<Movimiento> => {
    const response = await api.get<Movimiento>(`/movimientos/${id}/`)
    return response.data
  },
}

export const transaccionService = {
  list: async (): Promise<Transaccion[]> => {
    const response = await api.get<Transaccion[]>('/transacciones/')
    return response.data
  },

  getDetail: async (id: number): Promise<Transaccion> => {
    const response = await api.get<Transaccion>(`/transacciones/${id}/`)
    return response.data
  },
}

export const transferenciaService = {
  create: async (data: TransferenciaData): Promise<TransferenciaResponse> => {
    const response = await api.post<TransferenciaResponse>('/transferencias/', data)
    return response.data
  },

  getEstado: async (id: number): Promise<TransferenciaResponse> => {
    const response = await api.get<TransferenciaResponse>(`/transferencias/${id}/estado/`)
    return response.data
  },
}

export const clienteService = {
  list: async (): Promise<Cliente[]> => {
    const response = await api.get<Cliente[]>('/clientes/')
    return response.data
  },

  getDetail: async (id: number): Promise<Cliente> => {
    const response = await api.get<Cliente>(`/clientes/${id}/`)
    return response.data
  },
}

export const instrumentoService = {
  list: async (): Promise<InstrumentoFinanciero[]> => {
    const response = await api.get<InstrumentoFinanciero[]>('/instrumentos/')
    return response.data
  },
}

export default api

// Tipo auxiliar para User (reutilizar de types)
export interface UserType {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  is_staff: boolean
}
