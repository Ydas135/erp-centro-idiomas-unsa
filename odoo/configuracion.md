# Configuración de Odoo

## Información general

| Elemento | Configuración |
|---|---|
| ERP | Odoo 19 Community Edition |
| Versión | Odoo 19.0 |
| Base de datos | centro_idiomas_unsa |
| Motor de base de datos | PostgreSQL 16 |
| País | Perú |
| Zona horaria | America/Lima |
| Idioma | Español |
| Moneda | Sol peruano (PEN) |
| Empresa | Centro de Idiomas de la Universidad Nacional de San Agustín |

## Empresa

La empresa inicial `My Company` fue reemplazada por el Centro de Idiomas de la
Universidad Nacional de San Agustín. Se configuró su identidad, país, idioma,
zona horaria y moneda institucional.

## Datos funcionales cargados

### Estudiante

- Juan Pérez Gómez.
- Registrado como contacto individual.

### Proveedor

- Librería San Martín.
- Registrada como empresa proveedora.

### Docente

- Ana Torres.
- Registrada mediante el módulo Employees.

### Cursos

- Inglés Básico I.
- Inglés Intermedio I.
- Francés Básico I.
- Portugués Básico I.
- Certificado de Estudios.

Los cursos fueron configurados como productos de tipo servicio.

### Materiales

- Libro Inglés Básico.
- Libro Francés Básico.
- Plumón para pizarra.

Los materiales fueron configurados como bienes adquiribles y controlados por
inventario.

## Procesos configurados

### Captación y matrícula

```text
Interesado
→ Oportunidad CRM
→ Seguimiento
→ Cotización
→ Orden de venta confirmada