"""
La app API no define modelos propios.

Todos los modelos de datos residen en core/models.py y se reutilizan desde
aquí (Cuenta, Tarjeta, Movimiento, Transaccion, Auditoria, etc.).
Las operaciones de la API se auditan en core.Auditoria.
"""
