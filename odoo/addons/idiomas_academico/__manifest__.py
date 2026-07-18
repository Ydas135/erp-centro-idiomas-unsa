{
    "name": "Centro de Idiomas - Gestión Académica",
    "version": "19.0.1.0.0",
    "summary": "Aplicación administrativa para la gestión integral de un centro de idiomas",
    "description": """
        Aplicación administrativa personalizada para gestionar los procesos
        comerciales, académicos, logísticos y gerenciales de un centro de idiomas.

        Sprint 0:
        - Aplicación Owl personalizada.
        - Layout administrativo.
        - Navegación interna.
        - Punto de entrada único.
    """,
    "author": "Equipo del Proyecto",
    "category": "Education",
    "license": "LGPL-3",

    "depends": [
        "base",
        "web",
        "hr",
        "crm",
        "product",
        "stock",
        "purchase",
    ],

    "data": [
        "security/ir.model.access.csv",
        "data/secuencias.xml",
        "views/app_action.xml",
        "views/app_menu.xml",
    ],

    "assets": {
        "web.assets_backend": [
            "idiomas_academico/static/src/pages/cursos/cursos_page.js",
            "idiomas_academico/static/src/pages/cursos/cursos_page.xml",
            "idiomas_academico/static/src/pages/cursos/cursos_page.scss",
            
            "idiomas_academico/static/src/pages/admisiones/admisiones_page.js",
            "idiomas_academico/static/src/pages/admisiones/admisiones_page.xml",
            "idiomas_academico/static/src/pages/admisiones/admisiones_page.scss",
            
            "idiomas_academico/static/src/pages/matriculas/matriculas_page.js",
            "idiomas_academico/static/src/pages/matriculas/matriculas_page.xml",
            "idiomas_academico/static/src/pages/matriculas/matriculas_page.scss",
            
            "idiomas_academico/static/src/pages/compras/compras_page.js",
            "idiomas_academico/static/src/pages/compras/compras_page.xml",
            "idiomas_academico/static/src/pages/compras/compras_page.scss",
            
            "idiomas_academico/static/src/pages/operaciones/operaciones_page.js",
            "idiomas_academico/static/src/pages/operaciones/operaciones_page.xml",
            "idiomas_academico/static/src/pages/operaciones/operaciones_page.scss",
            
            "idiomas_academico/static/src/pages/inventario/inventory_dashboard.js",
            "idiomas_academico/static/src/pages/inventario/inventory_dashboard.xml",
            "idiomas_academico/static/src/pages/inventario/inventory_dashboard.scss",
            
            "idiomas_academico/static/src/pages/dashboard/dashboard_page.js",
            "idiomas_academico/static/src/pages/dashboard/dashboard_page.xml",
            "idiomas_academico/static/src/pages/dashboard/dashboard_page.scss",
            
            "idiomas_academico/static/src/pages/gerencia/gerencia_page.js",
            "idiomas_academico/static/src/pages/gerencia/gerencia_page.xml",
            "idiomas_academico/static/src/pages/gerencia/gerencia_page.scss",
            
            "idiomas_academico/static/src/app/idiomas_app.js",
            "idiomas_academico/static/src/app/idiomas_app.xml",
            "idiomas_academico/static/src/app/idiomas_app.scss",
        ],
    },

    "application": True,
    "installable": True,
    "auto_install": False,
}