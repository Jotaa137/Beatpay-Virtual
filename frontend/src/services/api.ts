import axios, { AxiosError } from 'axios'
import { LoginCredentials, AuthResponse, Cuenta, Tarjeta, Movimiento, Transaccion, InstrumentoFinanciero, Cliente, TransferenciaData, TransferenciaResponse, User } from '../types'

const API_BASE_URL = '/api/v0'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Interceptor para agregar token JWT a cada petición
// Los tokens se guardan en sessionStorage (se borran al cerrar el navegador)
// en vez de localStorage, para reducir el impacto de un posible XSS.
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('access_token')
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
      sessionStorage.removeItem('access_token')
      sessionStorage.removeItem('refresh_token')
      // No redirigir si ya estamos en la pantalla de login
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login?expirado=1'
      }
    }
    return Promise.reject(error)
  }
)

export const authService = {
  login: async (credentials: LoginCredentials): Promise<AuthResponse> => {
    const response = await api.post<AuthResponse>('/auth/login/', credentials)
    const { access, refresh } = response.data
    sessionStorage.setItem('access_token', access)
    sessionStorage.setItem('refresh_token', refresh)
    return response.data
  },

  logout: async (): Promise<void> => {
    const refresh = sessionStorage.getItem('refresh_token')
    if (refresh) {
      try {
        await api.post('/auth/logout/', { refresh })
      } catch {
        // Ignorar errores al hacer logout
      }
    }
    sessionStorage.removeItem('access_token')
    sessionStorage.removeItem('refresh_token')
  },

  getMe: async (): Promise<User> => {
    const response = await api.get<User>('/auth/me/')
    return response.data
  },
}

export const cuentaService = {
  list: async (): Promise<Cuenta[]> => {
    const response = await api.get<Cuenta[]>('/cuentas/')
    return response.data
  },

  create: async (presupuesto?: number): Promise<Cuenta> => {
    const response = await api.post<Cuenta>('/cuentas/', presupuesto ? { presupuesto } : {})
    return response.data
  },

  getDetail: async (id: number): Promise<Cuenta> => {
    const response = await api.get<Cuenta>(`/cuentas/${id}/`)
    return response.data
  },

  update: async (id: number, data: Partial<Cuenta>): Promise<Cuenta> => {
    const response = await api.patch<Cuenta>(`/cuentas/${id}/`, data)
    return response.data
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/cuentas/${id}/`)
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

  create: async (data: { banco: number; tipo?: string }): Promise<Tarjeta> => {
    const response = await api.post<Tarjeta>('/tarjetas/', data)
    return response.data
  },

  getDetail: async (id: number): Promise<Tarjeta> => {
    const response = await api.get<Tarjeta>(`/tarjetas/${id}/`)
    return response.data
  },

  update: async (id: number, data: Partial<Tarjeta>): Promise<Tarjeta> => {
    const response = await api.patch<Tarjeta>(`/tarjetas/${id}/`, data)
    return response.data
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/tarjetas/${id}/`)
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
