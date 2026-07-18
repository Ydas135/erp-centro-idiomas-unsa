{
    "name": "Centro de Idiomas Website",
    "summary": (
        "Sitio web público y de marketing "
        "para el Centro de Idiomas"
    ),
    "description": """
Sitio web público del Centro de Idiomas.

Incluye:
- Página de inicio.
- Presentación de idiomas y modalidades.
- Información institucional.
- Formulario de contacto.
- Captación de interesados.
    """,
    "version": "19.0.1.0.0",
    "category": "Website",
    "author": "Centro de Idiomas",
    "license": "LGPL-3",

    "depends": [
        "website",
    ],

    "data": [
        "views/website_templates.xml",
        "views/website_menu.xml",
    ],

    "assets": {
        "web.assets_frontend": [
            "idiomas_website/static/src/scss/website.scss",
            "idiomas_website/static/src/js/website.js",
        ],
    },

    "installable": True,
    "application": True,
    "auto_install": False,
}