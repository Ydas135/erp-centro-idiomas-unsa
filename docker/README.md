# Infraestructura Docker

Este directorio contiene la configuración utilizada para ejecutar Odoo 19
Community Edition y PostgreSQL 16 mediante Docker Compose.

## Servicios

| Servicio | Contenedor | Puerto del host | Función |
|---|---|---:|---|
| PostgreSQL | `idiomas_postgres` | 5433 | Persistencia de la información del ERP |
| Odoo | `idiomas_odoo` | 8069 | Aplicación ERP accesible desde el navegador |

## Requisitos

- Docker Desktop.
- Docker Compose.
- Git.
- Puertos 8069 y 5433 disponibles.

## Configuración inicial

Copiar el archivo de ejemplo:

```bash
cp .env.example .env
cp config/odoo.conf.example config/odoo.conf