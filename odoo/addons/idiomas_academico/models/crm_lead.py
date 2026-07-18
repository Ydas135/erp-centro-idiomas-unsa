from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CrmLead(models.Model):
    _inherit = "crm.lead"

    estado_admision = fields.Selection(
        selection=[
            ("nuevo", "Nuevo"),
            ("contactado", "Contactado"),
            ("seguimiento", "En seguimiento"),
            ("convertido", "Convertido en estudiante"),
            ("perdido", "Perdido"),
        ],
        string="Estado de admisión",
        required=True,
        default="nuevo",
        index=True,
        tracking=True,
    )

    idioma_interes = fields.Selection(
        selection=[
            ("ingles", "Inglés"),
            ("frances", "Francés"),
            ("portugues", "Portugués"),
            ("italiano", "Italiano"),
            ("aleman", "Alemán"),
            ("quechua", "Quechua"),
        ],
        string="Idioma de interés",
        required=True,
        default="ingles",
        index=True,
        tracking=True,
    )

    nivel_interes = fields.Selection(
        selection=[
            ("basico", "Básico"),
            ("intermedio", "Intermedio"),
            ("avanzado", "Avanzado"),
            ("conversacion", "Conversación"),
            ("preparacion", "Preparación internacional"),
        ],
        string="Nivel de interés",
        required=True,
        default="basico",
        tracking=True,
    )

    modalidad_interes = fields.Selection(
        selection=[
            ("presencial", "Presencial"),
            ("virtual", "Virtual"),
            ("hibrida", "Híbrida"),
        ],
        string="Modalidad preferida",
        required=True,
        default="presencial",
        tracking=True,
    )

    horario_preferido = fields.Selection(
        selection=[
            (
                "lmv_0800_1000",
                "Lunes, miércoles y viernes — 08:00 a 10:00",
            ),
            (
                "lmv_1800_2000",
                "Lunes, miércoles y viernes — 18:00 a 20:00",
            ),
            (
                "mj_0800_1100",
                "Martes y jueves — 08:00 a 11:00",
            ),
            (
                "mj_1800_2100",
                "Martes y jueves — 18:00 a 21:00",
            ),
            (
                "sab_0800_1200",
                "Sábados — 08:00 a 12:00",
            ),
            (
                "sab_1400_1800",
                "Sábados — 14:00 a 18:00",
            ),
        ],
        string="Horario preferido",
        required=True,
        default="lmv_1800_2000",
        tracking=True,
    )

    medio_captacion = fields.Selection(
        selection=[
            ("redes_sociales", "Redes sociales"),
            ("pagina_web", "Página web"),
            ("referido", "Recomendación"),
            ("evento", "Evento o feria"),
            ("presencial", "Visita presencial"),
            ("telefono", "Llamada telefónica"),
            ("otro", "Otro"),
        ],
        string="Medio de captación",
        required=True,
        default="redes_sociales",
        tracking=True,
    )

    fecha_primer_contacto = fields.Date(
        string="Fecha del primer contacto",
        readonly=True,
        tracking=True,
    )

    proxima_fecha_seguimiento = fields.Date(
        string="Próximo seguimiento",
        tracking=True,
    )

    observaciones_admision = fields.Text(
        string="Observaciones de admisión",
    )

    estudiante_id = fields.Many2one(
        comodel_name="res.partner",
        string="Estudiante generado",
        readonly=True,
        copy=False,
        domain=[("es_estudiante", "=", True)],
        ondelete="restrict",
    )

    convertido_fecha = fields.Datetime(
        string="Fecha de conversión",
        readonly=True,
        copy=False,
    )

    @api.constrains("email_from", "phone")
    def _check_contact_information(self):
        for lead in self:
            if not lead.email_from and not lead.phone:
                raise ValidationError(
                    "Debe registrar al menos un correo electrónico "
                    "o un número telefónico."
                )

    @api.constrains("proxima_fecha_seguimiento")
    def _check_proxima_fecha_seguimiento(self):
        today = fields.Date.context_today(self)

        for lead in self:
            if (
                lead.proxima_fecha_seguimiento
                and lead.proxima_fecha_seguimiento < today
                and lead.estado_admision
                in ("nuevo", "contactado", "seguimiento")
            ):
                raise ValidationError(
                    "La próxima fecha de seguimiento no puede "
                    "ser anterior a la fecha actual."
                )

    @api.constrains("email_from", "estado_admision")
    def _check_duplicate_active_email(self):
        for lead in self:
            if not lead.email_from:
                continue

            duplicated = self.search_count([
                ("id", "!=", lead.id),
                ("email_from", "=ilike", lead.email_from.strip()),
                (
                    "estado_admision",
                    "not in",
                    ("convertido", "perdido"),
                ),
                ("active", "=", True),
            ])

            if duplicated:
                raise ValidationError(
                    "Ya existe un interesado activo registrado "
                    "con este correo electrónico."
                )

    def action_marcar_contactado(self):
        today = fields.Date.context_today(self)

        for lead in self:
            if lead.estado_admision != "nuevo":
                raise ValidationError(
                    "Solo un interesado nuevo puede marcarse "
                    "como contactado."
                )

            lead.write({
                "estado_admision": "contactado",
                "fecha_primer_contacto": today,
            })

        return True

    def action_iniciar_seguimiento(self):
        for lead in self:
            if lead.estado_admision not in (
                "nuevo",
                "contactado",
            ):
                raise ValidationError(
                    "Solo un interesado nuevo o contactado "
                    "puede pasar a seguimiento."
                )

            if not lead.proxima_fecha_seguimiento:
                raise ValidationError(
                    "Debe registrar la próxima fecha de seguimiento."
                )

            values = {
                "estado_admision": "seguimiento",
            }

            if not lead.fecha_primer_contacto:
                values["fecha_primer_contacto"] = (
                    fields.Date.context_today(self)
                )

            lead.write(values)

        return True

    def action_convertir_estudiante(self):
        for lead in self:
            if lead.estado_admision not in (
                "contactado",
                "seguimiento",
            ):
                raise ValidationError(
                    "El interesado debe estar contactado o "
                    "en seguimiento antes de convertirse."
                )

            if lead.estudiante_id:
                raise ValidationError(
                    "Este interesado ya fue convertido en estudiante."
                )

            student = lead.partner_id

            if not student:
                student = self.env["res.partner"].create({
                    "name": (
                        lead.contact_name
                        or lead.partner_name
                        or lead.name
                    ),
                    "email": lead.email_from or False,
                    "phone": lead.phone or False,
                    "type": "contact",
                    "customer_rank": 1,
                })

            student.write({
                "es_estudiante": True,
                "idioma_principal": lead.idioma_interes,
                "codigo_estudiante": (
                    student.codigo_estudiante
                    or self.env["ir.sequence"].next_by_code(
                        "idiomas.estudiante"
                    )
                ),
            })

            lead.write({
                "partner_id": student.id,
                "estudiante_id": student.id,
                "estado_admision": "convertido",
                "convertido_fecha": fields.Datetime.now(),
                "probability": 100,
                "type": "opportunity",
                "proxima_fecha_seguimiento": False,
            })

        return True

    def action_marcar_perdido_admision(self):
        for lead in self:
            if lead.estado_admision == "convertido":
                raise ValidationError(
                    "Un interesado convertido no puede marcarse "
                    "como perdido."
                )

            if lead.estado_admision == "perdido":
                raise ValidationError(
                    "El interesado ya está marcado como perdido."
                )

            lead.write({
                "estado_admision": "perdido",
                "probability": 0,
                "proxima_fecha_seguimiento": False,
            })

        return True

    def action_reactivar_admision(self):
        for lead in self:
            if lead.estado_admision != "perdido":
                raise ValidationError(
                    "Solo un interesado perdido puede reactivarse."
                )

            lead.write({
                "estado_admision": "nuevo",
                "probability": 10,
            })

        return True