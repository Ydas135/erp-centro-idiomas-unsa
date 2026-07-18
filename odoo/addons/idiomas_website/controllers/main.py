from odoo import http
from odoo.http import request


class IdiomasWebsiteController(http.Controller):

    @http.route(
        "/centro-idiomas",
        type="http",
        auth="public",
        website=True,
        sitemap=True,
    )
    def centro_idiomas_home(self, **kwargs):
        values = {
            "idiomas": [
                {
                    "nombre": "Inglés",
                    "codigo": "EN",
                    "descripcion": (
                        "Desarrolla competencias comunicativas "
                        "para contextos académicos y profesionales."
                    ),
                },
                {
                    "nombre": "Francés",
                    "codigo": "FR",
                    "descripcion": (
                        "Aprende francés mediante una metodología "
                        "práctica y orientada a la comunicación."
                    ),
                },
                {
                    "nombre": "Portugués",
                    "codigo": "PT",
                    "descripcion": (
                        "Fortalece tu perfil profesional con uno "
                        "de los idiomas más importantes de la región."
                    ),
                },
            ],
        }

        return request.render(
            "idiomas_website.home_page",
            values,
        )

    @http.route(
        "/centro-idiomas/contacto",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        csrf=True,
    )
    def registrar_contacto(self, **post):
        nombre = str(
            post.get("nombre") or ""
        ).strip()

        correo = str(
            post.get("correo") or ""
        ).strip()

        telefono = str(
            post.get("telefono") or ""
        ).strip()

        idioma = str(
            post.get("idioma") or ""
        ).strip()

        mensaje = str(
            post.get("mensaje") or ""
        ).strip()

        if not nombre or not correo:
            return request.redirect(
                "/centro-idiomas?"
                "contacto=error#contacto"
            )

        request.session["idiomas_contacto"] = {
            "nombre": nombre,
            "correo": correo,
            "telefono": telefono,
            "idioma": idioma,
            "mensaje": mensaje,
        }

        return request.redirect(
            "/centro-idiomas?"
            "contacto=exito#contacto"
        )