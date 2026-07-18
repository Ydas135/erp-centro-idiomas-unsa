from odoo import api, fields, models
from odoo.exceptions import ValidationError


class IdiomasMatricula(models.Model):
    _name = "idiomas.matricula"
    _description = "Matrícula académica"
    _order = "fecha_matricula desc, id desc"
    _rec_name = "codigo"

    codigo = fields.Char(
        string="Código",
        required=True,  
        readonly=True,
        copy=False,
        default="Nuevo",
        index=True,
    )

    estudiante_id = fields.Many2one(
        comodel_name="res.partner",
        string="Estudiante",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[
            ("es_estudiante", "=", True),
            ("active", "=", True),
        ],
    )

    curso_id = fields.Many2one(
        comodel_name="idiomas.curso",
        string="Curso",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[
            ("activo", "=", True),
            ("estado", "=", "abierto"),
        ],
    )

    fecha_matricula = fields.Date(
        string="Fecha de matrícula",
        required=True,
        default=fields.Date.context_today,
        readonly=True,
        index=True,
    )

    estado = fields.Selection(
        selection=[
            ("borrador", "Borrador"),
            ("pendiente_pago", "Pendiente de pago"),
            ("confirmada", "Confirmada"),
            ("cancelada", "Cancelada"),
            ("finalizada", "Finalizada"),
        ],
        string="Estado",
        required=True,
        default="pendiente_pago",
        index=True,
    )

    precio = fields.Monetary(
        string="Precio de matrícula",
        required=True,
        readonly=True,
        currency_field="currency_id",
    )

    observaciones = fields.Text(
        string="Observaciones",
    )

    advertencia_idioma = fields.Char(
        string="Advertencia académica",
        compute="_compute_advertencia_idioma",
    )

    active = fields.Boolean(
        string="Activo",
        default=True,
        index=True,
    )
    
    pago_ids = fields.One2many(
        comodel_name="idiomas.pago",
        inverse_name="matricula_id",
        string="Pagos",
    )

    currency_id = fields.Many2one(
        comodel_name="res.currency",
        string="Moneda",
        related="curso_id.currency_id",
        store=True,
        readonly=True,
    )

    total_pagado = fields.Monetary(
        string="Total pagado",
        compute="_compute_estado_financiero",
        store=True,
        currency_field="currency_id",
    )

    saldo_pendiente = fields.Monetary(
        string="Saldo pendiente",
        compute="_compute_estado_financiero",
        store=True,
        currency_field="currency_id",
    )

    estado_pago = fields.Selection(
        selection=[
            ("pendiente", "Pendiente"),
            ("parcial", "Pago parcial"),
            ("pagado", "Pagado"),
        ],
        string="Estado del pago",
        compute="_compute_estado_financiero",
        store=True,
        index=True,
    )
    
    @api.depends(
        "precio",
        "pago_ids.monto",
        "pago_ids.estado",
        "pago_ids.active",
    )
    def _compute_estado_financiero(self):
        for matricula in self:
            pagos_procesados = matricula.pago_ids.filtered(
                lambda pago: (
                    pago.estado == "procesado"
                    and pago.active
                )
            )

            total_pagado = sum(
                pagos_procesados.mapped("monto")
            )

            costo_total = matricula.precio or 0.0

            saldo = max(
                costo_total - total_pagado,
                0.0,
            )

            matricula.total_pagado = total_pagado
            matricula.saldo_pendiente = saldo

            if total_pagado <= 0:
                matricula.estado_pago = "pendiente"

            elif saldo > 0:
                matricula.estado_pago = "parcial"

            else:
                matricula.estado_pago = "pagado"
                
    def _actualizar_estado_financiero(self):
        for matricula in self:
            matricula._compute_estado_financiero()

            if matricula.estado_pago == "pagado":
                if matricula.estado in (
                    "borrador",
                    "pendiente_pago",
                ):
                    matricula._validar_cupos()
                    matricula._validar_duplicado()
                    matricula._validar_curso_para_confirmacion()
                    matricula._validar_conflicto_horario()

                    matricula.estado = "confirmada"

            elif matricula.estado_pago in (
                "pendiente",
                "parcial",
            ):
                if matricula.estado == "confirmada":
                    if matricula.curso_id.estado == "abierto":
                        matricula.estado = "pendiente_pago"

        return True

    @api.depends(
        "estudiante_id",
        "estudiante_id.idioma_principal",
        "curso_id",
        "curso_id.idioma",
    )
    def _compute_advertencia_idioma(self):
        for matricula in self:
            estudiante = matricula.estudiante_id
            curso = matricula.curso_id

            if (
                estudiante
                and curso
                and estudiante.idioma_principal
                and curso.idioma
                and estudiante.idioma_principal != curso.idioma
            ):
                idioma_estudiante = dict(
                    estudiante._fields[
                        "idioma_principal"
                    ].selection
                ).get(
                    estudiante.idioma_principal,
                    estudiante.idioma_principal,
                )

                idioma_curso = dict(
                    curso._fields["idioma"].selection
                ).get(
                    curso.idioma,
                    curso.idioma,
                )

                matricula.advertencia_idioma = (
                    f"El idioma principal del estudiante es "
                    f"{idioma_estudiante}, pero el curso "
                    f"seleccionado corresponde a "
                    f"{idioma_curso}."
                )
            else:
                matricula.advertencia_idioma = False

    @api.model_create_multi
    def create(self, vals_list):
        records_values = []

        for values in vals_list:
            values = dict(values)

            if values.get("codigo", "Nuevo") == "Nuevo":
                values["codigo"] = (
                    self.env["ir.sequence"].next_by_code(
                        "idiomas.matricula"
                    )
                    or "Nuevo"
                )

            curso_id = values.get("curso_id")
            if not curso_id:
                raise ValidationError("Debe seleccionar un curso.")

            if not values.get("estudiante_id"):
                raise ValidationError("Debe seleccionar un estudiante.")

            if not values.get("precio"):
                curso = self.env["idiomas.curso"].browse(curso_id)
                if not curso:
                    raise ValidationError("El curso seleccionado no existe.")
                values["precio"] = curso.precio

            records_values.append(values)

        matriculas = super().create(records_values)

        for matricula in matriculas:
            matricula._validar_reglas_matricula()

        return matriculas

    def write(self, values):
        protected_fields = {
            "estudiante_id",
            "curso_id",
        }

        for matricula in self:
            if protected_fields.intersection(values):
                for matricula in self:
                    tiene_pagos = any(
                        pago.estado == "procesado"
                        for pago in matricula.pago_ids
                    )

                    if (
                        matricula.estado
                        not in ("borrador", "pendiente_pago")
                        or tiene_pagos
                    ):
                        raise ValidationError(
                            "No se puede cambiar el estudiante o el curso "
                            "después de procesar la matrícula o registrar pagos."
                        )

        result = super().write(values)

        if "curso_id" in values:
            for matricula in self:
                if matricula.curso_id:
                    matricula.precio = matricula.curso_id.precio

        if protected_fields.intersection(values):
            for matricula in self:
                matricula._validar_reglas_matricula()

        return result

    @api.constrains(
        "estudiante_id",
        "curso_id",
        "estado",
        "active",
    )
    def _check_reglas_matricula(self):
        for matricula in self:
            matricula._validar_reglas_matricula()

    def _validar_reglas_matricula(self):
        self.ensure_one()

        if not self.estudiante_id or not self.curso_id:
            return

        self._validar_estudiante()
        self._validar_duplicado()

        if self.estado == "confirmada":
            self._validar_curso_para_confirmacion()
            self._validar_cupos()
            self._validar_conflicto_horario()

    def _validar_estudiante(self):
        self.ensure_one()

        estudiante = self.estudiante_id

        if not estudiante.active:
            raise ValidationError(
                "No se puede matricular a un estudiante inactivo."
            )

        if not estudiante.es_estudiante:
            raise ValidationError(
                "El contacto seleccionado no está registrado "
                "como estudiante."
            )

    def _validar_curso_para_confirmacion(self):
        self.ensure_one()

        curso = self.curso_id

        if not curso.activo:
            raise ValidationError(
                "No se puede confirmar una matrícula en "
                "un curso inactivo."
            )

        if curso.estado != "abierto":
            raise ValidationError(
                "Solo se pueden confirmar matrículas en cursos "
                "con inscripciones abiertas."
            )

        today = fields.Date.context_today(self)

        if curso.fecha_inicio and curso.fecha_inicio < today:
            raise ValidationError(
                "No se puede confirmar la matrícula porque "
                "el curso ya inició."
            )

    def _validar_duplicado(self):
        self.ensure_one()

        if self.estado == "cancelada" or not self.active:
            return

        duplicate = self.search_count([
            ("id", "!=", self.id),
            ("estudiante_id", "=", self.estudiante_id.id),
            ("curso_id", "=", self.curso_id.id),
            ("estado", "in", ["borrador", "pendiente_pago", "confirmada"]),
            ("active", "=", True),
        ])

        if duplicate:
            raise ValidationError(
                f"{self.estudiante_id.name} ya posee una "
                f"matrícula activa o en borrador para el curso "
                f"{self.curso_id.nombre}."
            )

    def _validar_cupos(self):
        self.ensure_one()

        confirmadas = self.search_count([
            ("id", "!=", self.id),
            ("curso_id", "=", self.curso_id.id),
            ("estado", "=", "confirmada"),
            ("active", "=", True),
        ])

        if confirmadas >= self.curso_id.capacidad_maxima:
            raise ValidationError(
                f"El curso {self.curso_id.nombre} ya no tiene "
                "cupos disponibles."
            )

    def _validar_conflicto_horario(self):
        self.ensure_one()

        curso = self.curso_id

        conflictos = self.search([
            ("id", "!=", self.id),
            ("estudiante_id", "=", self.estudiante_id.id),
            ("estado", "=", "confirmada"),
            ("active", "=", True),
            ("curso_id.horario", "=", curso.horario),
            ("curso_id.fecha_inicio", "<=", curso.fecha_fin),
            ("curso_id.fecha_fin", ">=", curso.fecha_inicio),
        ])

        if conflictos:
            cursos = ", ".join(
                conflictos.mapped("curso_id.nombre")
            )

            raise ValidationError(
                "El estudiante ya está matriculado en otro curso "
                "que se desarrolla en el mismo horario y cuyas "
                f"fechas se superponen: {cursos}."
            )

    def action_confirmar(self):
        for matricula in self:
            if matricula.estado not in (
                "borrador",
                "pendiente_pago",
            ):
                raise ValidationError(
                    "Solo una matrícula en borrador o pendiente "
                    "de pago puede confirmarse."
                )

            if matricula.estado_pago != "pagado":
                raise ValidationError(
                    "No se puede confirmar la matrícula porque "
                    "el pago aún no ha sido completado."
                )

            matricula._validar_estudiante()
            matricula._validar_duplicado()
            matricula._validar_curso_para_confirmacion()
            matricula._validar_cupos()
            matricula._validar_conflicto_horario()

            matricula.estado = "confirmada"

        return True
    def action_cancelar(self):
        for matricula in self:
            if matricula.estado not in (
                "borrador",
                "pendiente_pago",
                "confirmada",
            ):
                raise ValidationError(
                    "Solo una matrícula en borrador, pendiente"
                    "de pago o confirmada puede cancelarse."
                )
                
            if any(
                pago.estado == "procesado"
                for pago in matricula.pago_ids
            ):
                raise ValidationError(
                    "La matricula tiene pagos procesados. "
                    "Primero debe anular los pagos correspondientes."
                )

            matricula.estado = "cancelada"

        return True

    def action_reactivar(self):
        for matricula in self:
            if matricula.estado != "cancelada":
                raise ValidationError(
                    "Solo una matrícula cancelada puede "
                    "reactivarse."
                )

            matricula._validar_estudiante()
            matricula._validar_duplicado()
            
            if matricula.curso_id.estado != "abierto":
                raise ValidationError(
                    "No se puede reactivar la matricula porque. "
                    "el curso no tiene inscripciones abiertas."
                )

            matricula.estado = "borrador"
            matricula.active = True

        return True

    def action_finalizar(self):
        for matricula in self:
            if matricula.estado != "confirmada":
                raise ValidationError(
                    "Solo una matrícula confirmada puede "
                    "finalizarse."
                )

            if matricula.curso_id.estado != "finalizado":
                raise ValidationError(
                    "La matrícula solo puede finalizar cuando "
                    "el curso esté finalizado."
                )

            matricula.estado = "finalizada"

        return True

    def unlink(self):
        for matricula in self:
            if matricula.estado != "borrador":
                raise ValidationError(
                    "Solo las matrículas en borrador pueden "
                    "eliminarse físicamente. Las demás deben "
                    "cancelarse."
                )

        return super().unlink()