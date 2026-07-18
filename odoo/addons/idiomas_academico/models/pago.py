from odoo import api, fields, models
from odoo.exceptions import ValidationError


class IdiomasPago(models.Model):
    _name = "idiomas.pago"
    _description = "Pago de matrícula"
    _order = "fecha_pago desc, id desc"
    _rec_name = "codigo"

    codigo = fields.Char(
        string="Código",
        required=True,
        copy=False,
        readonly=True,
        default="Nuevo",
        index=True,
    )

    matricula_id = fields.Many2one(
        comodel_name="idiomas.matricula",
        string="Matrícula",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[
            ("estado", "in", ["borrador", "pendiente_pago", "confirmada"]),
            ("active", "=", True),
        ],
    )

    estudiante_id = fields.Many2one(
        comodel_name="res.partner",
        string="Estudiante",
        related="matricula_id.estudiante_id",
        store=True,
        readonly=True,
    )

    curso_id = fields.Many2one(
        comodel_name="idiomas.curso",
        string="Curso",
        related="matricula_id.curso_id",
        store=True,
        readonly=True,
    )

    monto = fields.Monetary(
        string="Monto",
        required=True,
        currency_field="currency_id",
    )

    currency_id = fields.Many2one(
        comodel_name="res.currency",
        string="Moneda",
        related="matricula_id.currency_id",
        store=True,
        readonly=True,
    )

    fecha_pago = fields.Date(
        string="Fecha de pago",
        required=True,
        default=fields.Date.context_today,
    )

    metodo_pago = fields.Selection(
        selection=[
            ("efectivo", "Efectivo"),
            ("transferencia", "Transferencia bancaria"),
            ("tarjeta", "Tarjeta"),
            ("yape_plin", "Yape / Plin"),
        ],
        string="Método de pago",
        required=True,
        default="transferencia",
    )

    referencia = fields.Char(
        string="Número de operación o referencia",
    )

    estado = fields.Selection(
        selection=[
            ("borrador", "Borrador"),
            ("procesado", "Procesado"),
            ("anulado", "Anulado"),
        ],
        string="Estado",
        required=True,
        default="borrador",
        index=True,
    )

    observaciones = fields.Text(
        string="Observaciones",
    )

    active = fields.Boolean(
        string="Activo",
        default=True,
        index=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("codigo", "Nuevo") == "Nuevo":
                values["codigo"] = (
                    self.env["ir.sequence"].next_by_code(
                        "idiomas.pago"
                    )
                    or "Nuevo"
                )

        return super().create(vals_list)

    @api.constrains("monto")
    def _check_monto(self):
        for pago in self:
            if pago.monto <= 0:
                raise ValidationError(
                    "El monto del pago debe ser mayor que cero."
                )

    @api.constrains("referencia", "metodo_pago")
    def _check_referencia(self):
        for pago in self:
            if (
                pago.metodo_pago != "efectivo"
                and not pago.referencia
            ):
                raise ValidationError(
                    "Debe registrar el número de operación "
                    "para pagos que no sean en efectivo."
                )

    def _validar_procesamiento(self):
        for pago in self:
            matricula = pago.matricula_id
            curso = matricula.curso_id

            if pago.estado != "borrador":
                raise ValidationError(
                    "Solo un pago en borrador puede procesarse."
                )

            if matricula.estado in ("cancelada", "finalizada"):
                raise ValidationError(
                    "No se puede procesar un pago para una "
                    "matrícula cancelada o finalizada."
                )

            if not matricula.active:
                raise ValidationError(
                    "La matrícula se encuentra inactiva."
                )

            if curso.estado != "abierto":
                raise ValidationError(
                    "El curso debe tener inscripciones abiertas "
                    "para procesar el pago."
                )

            if not curso.activo:
                raise ValidationError(
                    "El curso se encuentra inactivo."
                )

            if pago.monto > matricula.saldo_pendiente:
                raise ValidationError(
                    "El pago excede el saldo pendiente "
                    "de la matrícula."
                )

            if pago.monto == matricula.saldo_pendiente:
                matricula._validar_cupos()
                matricula._validar_duplicado()

    def action_procesar(self):
        for pago in self:
            pago._validar_procesamiento()

            pago.estado = "procesado"

            pago.matricula_id._actualizar_estado_financiero()

        return True

    def action_anular(self):
        for pago in self:
            if pago.estado != "procesado":
                raise ValidationError(
                    "Solo un pago procesado puede anularse."
                )

            matricula = pago.matricula_id
            curso = matricula.curso_id

            if curso.estado in ("ejecucion", "finalizado"):
                raise ValidationError(
                    "No se puede anular el pago porque el curso "
                    "ya inició o finalizó."
                )

            pago.estado = "anulado"

            matricula._actualizar_estado_financiero()

        return True