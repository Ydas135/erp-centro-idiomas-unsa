from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class IdiomasCurso(models.Model):
    _name = "idiomas.curso"
    _description = "Curso del Centro de Idiomas"
    _order = "fecha_inicio desc, codigo desc"
    _rec_name = "nombre"

    codigo = fields.Char(
        string="Código",
        required=True,
        copy=False,
        readonly=True,
        default="Nuevo",
        index=True,
    )

    nombre = fields.Char(
        string="Nombre del curso",
        compute="_compute_nombre",
        store=True,
        index=True,
    )

    idioma = fields.Selection(
        selection=[
            ("ingles", "Inglés"),
            ("frances", "Francés"),
            ("portugues", "Portugués"),
            ("italiano", "Italiano"),
            ("aleman", "Alemán"),
            ("quechua", "Quechua"),
        ],
        string="Idioma",
        required=True,
        default="ingles",
        index=True,
    )

    nivel = fields.Selection(
        selection=[
            ("basico", "Básico"),
            ("intermedio", "Intermedio"),
            ("avanzado", "Avanzado"),
            ("conversacion", "Conversación"),
            (
                "preparacion",
                "Preparación internacional",
            ),
        ],
        string="Nivel",
        required=True,
        default="basico",
        index=True,
    )

    modalidad = fields.Selection(
        selection=[
            ("presencial", "Presencial"),
            ("virtual", "Virtual"),
            ("hibrida", "Híbrida"),
        ],
        string="Modalidad",
        required=True,
        default="presencial",
    )

    horario = fields.Selection(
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
        string="Horario",
        required=True,
        default="lmv_1800_2000",
    )

    fecha_inicio = fields.Date(
        string="Fecha de inicio",
        required=True,
        default=fields.Date.context_today,
    )

    duracion_semanas = fields.Integer(
        string="Duración en semanas",
        required=True,
        default=8,
    )

    fecha_fin = fields.Date(
        string="Fecha de finalización",
        compute="_compute_fecha_fin",
        store=True,
        readonly=True,
    )

    capacidad_maxima = fields.Integer(
        string="Capacidad máxima",
        required=True,
        default=20,
    )

    cantidad_matriculados = fields.Integer(
        string="Cantidad de matriculados",
        compute="_compute_cupos",
        store=True,
        readonly=True,
    )

    cupos_disponibles = fields.Integer(
        string="Cupos disponibles",
        compute="_compute_cupos",
        store=True,
        readonly=True,
    )

    precio = fields.Monetary(
        string="Precio",
        required=True,
        default=350.00,
        currency_field="currency_id",
    )

    currency_id = fields.Many2one(
        comodel_name="res.currency",
        string="Moneda",
        required=True,
        default=lambda self:
            self.env.company.currency_id,
    )

    docente_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Docente responsable",
        ondelete="restrict",
        domain=[
            ("active", "=", True),
            ("es_docente_idiomas", "=", True),
        ],
        index=True,
    )

    estado = fields.Selection(
        selection=[
            ("borrador", "Borrador"),
            ("abierto", "Inscripciones abiertas"),
            ("completo", "Cupo completo"),
            ("ejecucion", "En ejecución"),
            ("finalizado", "Finalizado"),
            ("cancelado", "Cancelado"),
        ],
        string="Estado",
        required=True,
        default="borrador",
        index=True,
    )

    descripcion = fields.Text(
        string="Descripción",
    )

    matricula_ids = fields.One2many(
        comodel_name="idiomas.matricula",
        inverse_name="curso_id",
        string="Matrículas",
    )

    activo = fields.Boolean(
        string="Activo",
        default=True,
        index=True,
    )

    _codigo_unique = models.Constraint(
        "UNIQUE(codigo)",
        "El código del curso debe ser único.",
    )

    @api.depends(
        "idioma",
        "nivel",
        "modalidad",
    )
    def _compute_nombre(self):
        for curso in self:
            idioma_label = dict(
                curso._fields["idioma"].selection
            ).get(
                curso.idioma,
                "",
            )

            nivel_label = dict(
                curso._fields["nivel"].selection
            ).get(
                curso.nivel,
                "",
            )

            modalidad_label = dict(
                curso._fields["modalidad"].selection
            ).get(
                curso.modalidad,
                "",
            )

            curso.nombre = " - ".join(
                parte
                for parte in [
                    idioma_label,
                    nivel_label,
                    modalidad_label,
                ]
                if parte
            )

    @api.depends(
        "fecha_inicio",
        "duracion_semanas",
    )
    def _compute_fecha_fin(self):
        for curso in self:
            if (
                curso.fecha_inicio
                and curso.duracion_semanas > 0
            ):
                curso.fecha_fin = (
                    curso.fecha_inicio
                    + timedelta(
                        weeks=curso.duracion_semanas
                    )
                )
            else:
                curso.fecha_fin = False

    @api.depends(
        "capacidad_maxima",
        "matricula_ids.estado",
        "matricula_ids.active",
    )
    def _compute_cupos(self):
        for curso in self:
            matriculas_confirmadas = (
                curso.matricula_ids.filtered(
                    lambda matricula: (
                        matricula.estado == "confirmada"
                        and matricula.active
                    )
                )
            )

            curso.cantidad_matriculados = len(
                matriculas_confirmadas
            )

            curso.cupos_disponibles = max(
                curso.capacidad_maxima
                - curso.cantidad_matriculados,
                0,
            )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if (
                values.get(
                    "codigo",
                    "Nuevo",
                )
                == "Nuevo"
            ):
                values["codigo"] = (
                    self.env[
                        "ir.sequence"
                    ].next_by_code(
                        "idiomas.curso"
                    )
                    or "Nuevo"
                )

        cursos = super().create(vals_list)

        cursos._validar_asignacion_docente()

        return cursos

    def write(self, values):
        result = super().write(values)

        if {
            "docente_id",
            "horario",
            "fecha_inicio",
            "duracion_semanas",
            "activo",
            "estado",
        }.intersection(values):
            self._validar_asignacion_docente()

        return result

    def _validar_asignacion_docente(self):
        for curso in self:
            if not curso.docente_id:
                continue

            docente = curso.docente_id

            if not docente.active:
                raise ValidationError(
                    "El docente seleccionado está inactivo."
                )

            if not docente.es_docente_idiomas:
                raise ValidationError(
                    "El empleado seleccionado no está "
                    "registrado como docente de idiomas."
                )

            if (
                docente.disponibilidad_docente
                == "no_disponible"
            ):
                raise ValidationError(
                    "El docente seleccionado está marcado "
                    "como no disponible."
                )

            if (
                docente.idioma_docente
                not in (
                    curso.idioma,
                    "varios",
                )
            ):
                raise ValidationError(
                    "El idioma principal del docente no "
                    "coincide con el idioma del curso."
                )

            if (
                docente.modalidad_docente
                not in (
                    curso.modalidad,
                    "todas",
                )
            ):
                raise ValidationError(
                    "La modalidad disponible del docente no "
                    "coincide con la modalidad del curso."
                )

            if not curso.fecha_fin:
                continue

            conflictos = self.search([
                ("id", "!=", curso.id),
                (
                    "docente_id",
                    "=",
                    docente.id,
                ),
                (
                    "horario",
                    "=",
                    curso.horario,
                ),
                ("activo", "=", True),
                (
                    "estado",
                    "not in",
                    [
                        "cancelado",
                        "finalizado",
                    ],
                ),
                (
                    "fecha_inicio",
                    "<=",
                    curso.fecha_fin,
                ),
                (
                    "fecha_fin",
                    ">=",
                    curso.fecha_inicio,
                ),
            ])

            if conflictos:
                raise ValidationError(
                    "El docente ya tiene otro curso en el "
                    "mismo horario y en un periodo que se "
                    "superpone."
                )

    @api.constrains("duracion_semanas")
    def _check_duracion_semanas(self):
        for curso in self:
            if curso.duracion_semanas < 1:
                raise ValidationError(
                    "La duración debe ser de al menos "
                    "una semana."
                )

            if curso.duracion_semanas > 52:
                raise ValidationError(
                    "La duración no puede superar "
                    "las 52 semanas."
                )

    @api.constrains("capacidad_maxima")
    def _check_capacidad_maxima(self):
        for curso in self:
            if curso.capacidad_maxima < 1:
                raise ValidationError(
                    "La capacidad máxima debe ser "
                    "mayor que cero."
                )

            if curso.capacidad_maxima > 100:
                raise ValidationError(
                    "La capacidad máxima no puede "
                    "superar 100 estudiantes."
                )

    @api.constrains("precio")
    def _check_precio(self):
        for curso in self:
            if curso.precio <= 0:
                raise ValidationError(
                    "El precio del curso debe ser "
                    "mayor que cero."
                )

    @api.constrains("fecha_inicio")
    def _check_fecha_inicio(self):
        hoy = fields.Date.context_today(self)

        for curso in self:
            if (
                curso.fecha_inicio
                and curso.fecha_inicio < hoy
                and curso.estado == "borrador"
            ):
                raise ValidationError(
                    "La fecha de inicio no puede ser "
                    "anterior a la fecha actual para "
                    "un curso en borrador."
                )

    @api.model
    def obtener_panel_operaciones(self):
        """
        Devuelve los cursos activos con:

        - docente asignado;
        - alumnos con matrícula activa y confirmada;
        - datos de ocupación;
        - información académica del curso.

        Una matrícula confirmada representa que el alumno
        superó correctamente la validación del pago.
        """

        cursos = self.search(
            [
                ("activo", "=", True),
            ],
            order="fecha_inicio asc, codigo asc",
        )

        resultado = []

        for curso in cursos:
            matriculas_confirmadas = curso.matricula_ids.filtered(
                lambda matricula: (
                    matricula.active
                    and matricula.estado == "confirmada"
                )
            )

            alumnos = []

            for matricula in matriculas_confirmadas:
                alumno = self._obtener_alumno_matricula(
                    matricula
                )

                alumnos.append({
                    "matricula_id": matricula.id,
                    "alumno_id": alumno["id"],
                    "nombre": alumno["nombre"],
                    "correo": alumno["correo"],
                    "documento": alumno["documento"],
                })

            docente = curso.docente_id

            resultado.append({
                "id": curso.id,
                "codigo": curso.codigo or "",
                "nombre": curso.nombre or "",
                "idioma": curso.idioma or "",
                "nivel": curso.nivel or "",
                "modalidad": curso.modalidad or "",
                "horario": curso.horario or "",
                "fecha_inicio": (
                    fields.Date.to_string(
                        curso.fecha_inicio
                    )
                    if curso.fecha_inicio
                    else False
                ),
                "fecha_fin": (
                    fields.Date.to_string(
                        curso.fecha_fin
                    )
                    if curso.fecha_fin
                    else False
                ),
                "capacidad_maxima": (
                    curso.capacidad_maxima
                ),
                "cantidad_matriculados": len(
                    matriculas_confirmadas
                ),
                "cupos_disponibles": max(
                    curso.capacidad_maxima
                    - len(matriculas_confirmadas),
                    0,
                ),
                "estado": curso.estado or "",
                "docente_id": (
                    [
                        docente.id,
                        docente.name,
                    ]
                    if docente
                    else False
                ),
                "docente": {
                    "id": docente.id,
                    "nombre": docente.name or "",
                    "codigo": (
                        docente.codigo_docente or ""
                    ),
                    "correo": (
                        docente.work_email or ""
                    ),
                    "telefono": (
                        docente.work_phone or ""
                    ),
                    "disponibilidad": (
                        docente.disponibilidad_docente
                        or ""
                    ),
                } if docente else False,
                "alumnos": alumnos,
            })

        return resultado

    def _obtener_alumno_matricula(self, matricula):
        """
        Obtiene la persona relacionada con la matrícula.

        Se revisan diferentes nombres posibles para mantener
        compatibilidad con el modelo actual del proyecto.
        """

        relation_candidates = [
            "estudiante_id",
            "alumno_id",
            "partner_id",
            "contacto_id",
            "interesado_id",
        ]

        alumno_record = False

        for field_name in relation_candidates:
            if field_name not in matricula._fields:
                continue

            candidate = matricula[field_name]

            if candidate:
                alumno_record = candidate
                break

        if alumno_record:
            nombre = (
                getattr(
                    alumno_record,
                    "name",
                    False,
                )
                or getattr(
                    alumno_record,
                    "nombre",
                    False,
                )
                or alumno_record.display_name
                or "Alumno sin nombre"
            )

            correo = (
                getattr(
                    alumno_record,
                    "email",
                    False,
                )
                or getattr(
                    alumno_record,
                    "correo",
                    False,
                )
                or ""
            )

            documento = (
                getattr(
                    alumno_record,
                    "vat",
                    False,
                )
                or getattr(
                    alumno_record,
                    "numero_documento",
                    False,
                )
                or getattr(
                    alumno_record,
                    "documento",
                    False,
                )
                or ""
            )

            return {
                "id": alumno_record.id,
                "nombre": nombre,
                "correo": correo,
                "documento": documento,
            }

        nombre_matricula = (
            getattr(
                matricula,
                "nombre_estudiante",
                False,
            )
            or getattr(
                matricula,
                "nombre_alumno",
                False,
            )
            or matricula.display_name
            or "Alumno sin nombre"
        )

        correo_matricula = (
            getattr(
                matricula,
                "correo",
                False,
            )
            or getattr(
                matricula,
                "email",
                False,
            )
            or ""
        )

        documento_matricula = (
            getattr(
                matricula,
                "numero_documento",
                False,
            )
            or getattr(
                matricula,
                "documento",
                False,
            )
            or ""
        )

        return {
            "id": False,
            "nombre": nombre_matricula,
            "correo": correo_matricula,
            "documento": documento_matricula,
        }

    def action_asignar_docente(
        self,
        docente_id,
    ):
        self.ensure_one()

        if self.estado in (
            "finalizado",
            "cancelado",
        ):
            raise ValidationError(
                "No se puede asignar un docente a un "
                "curso finalizado o cancelado."
            )

        docente = self.env[
            "hr.employee"
        ].browse(
            int(docente_id)
        ).exists()

        if not docente:
            raise ValidationError(
                "El docente seleccionado no existe."
            )

        self.docente_id = docente

        self._validar_asignacion_docente()

        return True

    def action_quitar_docente(self):
        for curso in self:
            if curso.estado == "ejecucion":
                raise ValidationError(
                    "No se puede quitar al docente de un "
                    "curso que está en ejecución."
                )

            curso.docente_id = False

        return True

    def action_abrir_inscripciones(self):
        for curso in self:
            if curso.estado != "borrador":
                raise ValidationError(
                    "Solo un curso en borrador puede "
                    "abrir inscripciones."
                )

            if not curso.docente_id:
                raise ValidationError(
                    "Debe asignar un docente antes de "
                    "abrir inscripciones."
                )

            curso._validar_asignacion_docente()

            curso.estado = "abierto"

        return True

    def action_iniciar(self):
        hoy = fields.Date.context_today(self)

        for curso in self:
            if curso.estado not in (
                "abierto",
                "completo",
            ):
                raise ValidationError(
                    "Solo un curso abierto o completo "
                    "puede iniciar."
                )

            if not curso.docente_id:
                raise ValidationError(
                    "Debe asignar un docente antes de "
                    "iniciar el curso."
                )

            if curso.fecha_inicio > hoy:
                raise ValidationError(
                    "El curso todavía no puede iniciar "
                    "porque su fecha de inicio no ha llegado."
                )

            if not curso.cantidad_matriculados:
                raise ValidationError(
                    "No se puede iniciar un curso sin "
                    "matrículas confirmadas."
                )

            curso._validar_asignacion_docente()

            curso.estado = "ejecucion"

        return True

    def action_finalizar(self):
        for curso in self:
            if curso.estado != "ejecucion":
                raise ValidationError(
                    "Solo un curso en ejecución puede "
                    "finalizar."
                )

            curso.estado = "finalizado"

        return True

    def action_cancelar(self):
        for curso in self:
            if curso.estado == "finalizado":
                raise ValidationError(
                    "Un curso finalizado no puede "
                    "cancelarse."
                )

            if curso.estado == "ejecucion":
                raise ValidationError(
                    "Un curso en ejecución debe finalizarse, "
                    "no cancelarse directamente."
                )

            curso.estado = "cancelado"

        return True

    def action_volver_borrador(self):
        for curso in self:
            if curso.estado not in (
                "cancelado",
                "abierto",
            ):
                raise ValidationError(
                    "Solo un curso cancelado o abierto "
                    "puede volver a borrador."
                )

            if curso.cantidad_matriculados:
                raise ValidationError(
                    "No puede volver a borrador un curso "
                    "con matrículas activas."
                )

            curso.estado = "borrador"

        return True
    