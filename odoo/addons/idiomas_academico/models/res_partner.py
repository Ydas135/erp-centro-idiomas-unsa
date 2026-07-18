from odoo import fields, models, api


class ResPartner(models.Model):
    _inherit = "res.partner"

    es_estudiante = fields.Boolean(
        string="Es estudiante",
        default=False,
        index=True,
        help="Indica que el contacto pertenece al padrón de estudiantes.",
    )

    codigo_estudiante = fields.Char(
        string="Código de estudiante",
        copy=False,
        readonly=True,
        index=True,
    )

    idioma_principal = fields.Selection(
        selection=[
            ("ingles", "Inglés"),
            ("frances", "Francés"),
            ("portugues", "Portugués"),
            ("italiano", "Italiano"),
            ("aleman", "Alemán"),
            ("quechua", "Quechua"),
        ],
        string="Idioma principal",
    )
    
    matricula_ids = fields.One2many(
        comodel_name="idiomas.matricula",
        inverse_name="estudiante_id",
        string="Matrículas",
        )

    cantidad_matriculas_activas = fields.Integer(
        string="Matrículas activas",
        compute="_compute_cantidad_matriculas_activas",
    )

    @api.depends(
        "matricula_ids.estado",
        "matricula_ids.active",
    )
    def _compute_cantidad_matriculas_activas(self):
        for estudiante in self:
            estudiante.cantidad_matriculas_activas = len(
                estudiante.matricula_ids.filtered(
                    lambda matricula: (
                        matricula.estado == "confirmada"
                        and matricula.active
                    )
                )
            )