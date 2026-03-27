Nota de cambio: Hora de cita gestionada internamente
==================================================

Resumen
------
A petición del equipo, la hora de las citas dejó de mostrarse en la UI y
se dejó de persistir en la tabla `citas_cita`.

Detalles técnicos
-----------------
- Migración que eliminó la columna: `citas/migrations/0010_remove_cita_h_cita.py`
- Estado actual: el modelo `Cita` no contiene `h_cita`; la aplicación asigna
  una hora "interna" en tiempo de ejecución al crear la cita (por ejemplo,
  para logging o notificaciones), pero esa hora no se almacena en la BD.

Rollback / restauración
-----------------------
Si decides restaurar la columna y volver a almacenar la hora en la BD:

1. Ejecuta la migración hacia atrás (revierte la migración 0010):

```powershell
python manage.py migrate citas 0009
```

2. Añade de nuevo el campo `h_cita = models.TimeField()` en `citas/models.py`
   (o restáuralo desde control de versiones) y crea/ejecuta una nueva
   migración si fuese necesario.

Copias de seguridad
-------------------
Antes de realizar la migración destructiva se recomendó crear una copia
de seguridad de `db.sqlite3`. Si tienes una copia (por ejemplo
`db.sqlite3.bak`) puedo ayudarte a extraer los valores históricos de hora
si los necesitas.

¿Por qué se hizo este cambio?
-----------------------------
- Requisito funcional: el equipo pidió que la hora no fuera visible para
  los usuarios y que fuese asignada por el sistema.
- Beneficio: evita que la hora aparezca en reportes/listados y centraliza
  su gestión en la lógica del servidor.

Notas para desarrolladores
--------------------------
- Puedes encontrar un comentario explicativo en `citas/models.py` junto a
  la definición de `Cita`, y otro en `citas/views.py` dentro de
  `AgregarCita.post`.
- Si quieres guardar internamente la hora en otro lugar (por ejemplo,
  en una tabla de auditoría), puedo preparar esa migración y la lógica
  correspondiente.
