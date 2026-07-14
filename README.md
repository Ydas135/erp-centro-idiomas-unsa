# ERP para el Centro de Idiomas de la UNSA

Propuesta de implementación de un sistema ERP basado en Odoo 19 Community y
PostgreSQL 16 para apoyar los procesos administrativos del Centro de Idiomas
de la Universidad Nacional de San Agustín, Arequipa, Perú.

## Objetivo

Integrar en una plataforma única los procesos de:

- Marketing y ventas.
- Matrículas.
- Compras.
- Logística y almacén.
- Gestión de docentes.
- Operaciones académicas.
- Reportes gerenciales.

## Tecnologías

| Tecnología | Uso |
|---|---|
| Odoo 19 Community | Plataforma ERP |
| PostgreSQL 16 | Base de datos |
| Docker Desktop | Ejecución de contenedores |
| Docker Compose | Orquestación de servicios |
| pgAdmin | Validación de la base de datos |
| Git y GitHub | Versionamiento |
| Draw.io | Diagramas |
| Microsoft Word | Informe y manuales |
| PowerPoint | Presentación |

## Arquitectura

```text
Usuario
   |
   | HTTP :8069
   v
Odoo 19 Community
   |
   | ORM
   v
PostgreSQL 16
   |
   v
Volumen persistente de Docker