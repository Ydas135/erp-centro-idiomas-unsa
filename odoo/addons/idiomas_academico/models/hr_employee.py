from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    es_docente_idiomas = fields.Boolean(
        string="Es docente del centro de idiomas",
        default=False,
        index=True,
    )

    codigo_docente = fields.Char(
        string="Código de docente",
        copy=False,
        readonly=True,
        index=True,
    )

    idioma_docente = fields.Selection(
        selection=[
            ("ingles", "Inglés"),
            ("frances", "Francés"),
            ("portugues", "Portugués"),
            ("italiano", "Italiano"),
            ("aleman", "Alemán"),
            ("quechua", "Quechua"),
            ("varios", "Varios idiomas"),
        ],
        string="Idioma principal",
    )

    nivel_docente = fields.Selection(
        selection=[
            ("basico", "Básico"),
            ("intermedio", "Intermedio"),
            ("avanzado", "Avanzado"),
            ("especialista", "Especialista"),
        ],
        string="Nivel de enseñanza",
        default="intermedio",
    )

    modalidad_docente = fields.Selection(
        selection=[
            ("presencial", "Presencial"),
            ("virtual", "Virtual"),
            ("hibrida", "Híbrida"),
            ("todas", "Todas"),
        ],
        string="Modalidad disponible",
        default="todas",
    )

    disponibilidad_docente = fields.Selection(
        selection=[
            ("disponible", "Disponible"),
            ("ocupado", "Ocupado"),
            ("no_disponible", "No disponible"),
        ],
        string="Disponibilidad",
        default="disponible",
        required=True,
        index=True,
    )

    observaciones_docente = fields.Text(
        string="Observaciones académicas",
    )

    curso_idiomas_ids = fields.One2many(
        comodel_name="idiomas.curso",
        inverse_name="docente_id",
        string="Cursos asignados",
    )

    cantidad_cursos_activos = fields.Integer(
        string="Cursos activos",
        compute="_compute_cantidad_cursos_activos",
    )

    @api.depends(
        "curso_idiomas_ids.estado",
        "curso_idiomas_ids.activo",
    )
    def _compute_cantidad_cursos_activos(self):
        for docente in self:
            docente.cantidad_cursos_activos = len(
                docente.curso_idiomas_ids.filtered(
                    lambda curso: (
                        curso.activo
                        and curso.estado
                        in (
                            "borrador",
                            "abierto",
                            "completo",
                            "ejecucion",
                        )
                    )
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("es_docente_idiomas"):
                if not values.get("codigo_docente"):
                    values["codigo_docente"] = (
                        self.env["ir.sequence"].next_by_code(
                            "idiomas.docente"
                        )
                        or "DOC-NUEVO"
                    )

        return super().create(vals_list)

    def write(self, values):
        for docente in self:
            if (
                values.get("es_docente_idiomas")
                and not docente.codigo_docente
            ):
                values["codigo_docente"] = (
                    self.env["ir.sequence"].next_by_code(
                        "idiomas.docente"
                    )
                    or "DOC-NUEVO"
                )

        return super().write(values)

    @api.constrains(
        "es_docente_idiomas",
        "idioma_docente",
    )
    def _check_idioma_docente(self):
        for docente in self:
            if (
                docente.es_docente_idiomas
                and not docente.idioma_docente
            ):
                raise ValidationError(
                    "Debe indicar el idioma principal del docente."
                )

    def action_marcar_disponible(self):
        self.write({
            "disponibilidad_docente": "disponible",
        })

        return True

    def action_marcar_no_disponible(self):
        for docente in self:
            cursos_en_ejecucion = (
                docente.curso_idiomas_ids.filtered(
                    lambda curso: (
                        curso.activo
                        and curso.estado == "ejecucion"
                    )
                )
            )

            if cursos_en_ejecucion:
                raise ValidationError(
                    "No puede marcar como no disponible a un "
                    "docente que tiene cursos en ejecución."
                )

            docente.disponibilidad_docente = (
                "no_disponible"
            )

        return True