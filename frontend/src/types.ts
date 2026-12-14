export interface User {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  is_staff: boolean
}

export interface Cliente {
  id: number
  user: number
  rut: string
  nombre: string
  apellido: string
  email: string
  telefono: string
  direccion: string
  fecha_registro: string
  activo: boolean
}

export interface Banco {
  id: number
  nombre: string
  codigo: string
  es_interno: boolean
  activo: boolean
}

export interface Cuenta {
  id: number
  usuario: string
  presupuesto: number
  solicitud_cupo: number | null
  saldo: number
}

export interface Tarjeta {
  id: number
  numero: string
  tipo: string
  estado: string
  saldo: number
  fecha_emision: string
  fecha_vencimiento: string | null
  cliente: number
  cliente_nombre: string
  banco: number
  banco_nombre: string
}

export interface Movimiento {
  id: number
  origen: number
  destino: number
  monto: number
  fecha: string
  estado: string
  descripcion: string
  origen_alias: string | null
  destino_alias: string | null
}

export interface Transaccion {
  id: number
  cuenta: number
  evento: string
  monto: number
  tipo: string
  estado: string
  folio: string
  saldo_antes: number
  saldo_nuevo: number
  fecha: string
}

export interface InstrumentoFinanciero {
  id: number
  uuid: string
  tipo: string
  banco: number
  tarjeta: number | null
  titular: string
  alias: string
  activo: boolean
  fecha_creacion: string
}

export interface AuthResponse {
  access: string
  refresh: string
  usuario: User
}

export interface LoginCredentials {
  username: string
  password: string
}

export interface TransferenciaData {
  cuenta_origen: number
  cuenta_destino: number
  monto: number
  descripcion?: string
  referencia_externa?: string
}

export interface TransferenciaResponse {
  id: number
  estado: string
  monto: number
  fecha: string
  descripcion: string
}
