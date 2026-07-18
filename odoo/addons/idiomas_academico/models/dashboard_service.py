from odoo import api, fields, models
from datetime import timezone


class IdiomasDashboardService(models.AbstractModel):
    _name = "idiomas.dashboard.service"
    _description = "Servicio del Dashboard General del Centro de Idiomas"

    @api.model
    def _model_exists(self, model_name):
        """
        Comprueba que el modelo esté registrado en Odoo.
        Evita que el dashboard falle si un módulo todavía
        no está instalado o un modelo cambió de nombre.
        """
        return model_name in self.env.registry.models

    @api.model
    def _field_exists(self, model, field_name):
        return field_name in model._fields

    @api.model
    def _safe_count(self, model_name, domain=None):
        if not self._model_exists(model_name):
            return 0

        model = self.env[model_name].sudo()

        try:
            return model.search_count(domain or [])
        except Exception:
            return 0

    @api.model
    def _safe_sum(self, model_name, field_candidates, domain=None):
        """
        Suma el primer campo disponible de la lista.
        Ejemplo:
        ['monto', 'amount', 'amount_total']
        """
        if not self._model_exists(model_name):
            return 0.0

        model = self.env[model_name].sudo()

        field_name = next(
            (
                candidate
                for candidate in field_candidates
                if candidate in model._fields
            ),
            None,
        )

        if not field_name:
            return 0.0

        try:
            records = model.search(domain or [])
            return sum(
                float(getattr(record, field_name, 0.0) or 0.0)
                for record in records
            )
        except Exception:
            return 0.0

    @api.model
    def _first_existing_field(self, model, candidates):
        return next(
            (
                field_name
                for field_name in candidates
                if field_name in model._fields
            ),
            None,
        )

    @api.model
    def _selection_label(self, record, field_name):
        if not field_name or field_name not in record._fields:
            return ""

        value = record[field_name]

        selection = record._fields[field_name].selection

        if callable(selection):
            selection = selection(record.env)

        selection_map = dict(selection or [])

        return selection_map.get(value, value or "")

    @api.model
    def _obtener_crm(self):
        if not self._model_exists("crm.lead"):
            return {
                "total": 0,
                "nuevos": 0,
                "oportunidades": 0,
                "convertidos": 0,
                "seguimientos_pendientes": 0,
            }

        Lead = self.env["crm.lead"].sudo()

        total = Lead.search_count([])

        domain_nuevos = []

        if "type" in Lead._fields:
            domain_nuevos.append(("type", "=", "lead"))

        nuevos = Lead.search_count(domain_nuevos)

        oportunidades = 0

        if "type" in Lead._fields:
            oportunidades = Lead.search_count(
                [("type", "=", "opportunity")]
            )

        convertidos = 0

        if "probability" in Lead._fields:
            convertidos = Lead.search_count(
                [("probability", "=", 100)]
            )

        seguimientos_pendientes = 0

        if "proxima_fecha_seguimiento" in Lead._fields:
            seguimientos_pendientes = Lead.search_count(
                [
                    (
                        "proxima_fecha_seguimiento",
                        "<=",
                        fields.Date.today(),
                    ),
                ]
            )
        elif "date_deadline" in Lead._fields:
            seguimientos_pendientes = Lead.search_count(
                [
                    ("date_deadline", "<=", fields.Date.today()),
                ]
            )

        return {
            "total": total,
            "nuevos": nuevos,
            "oportunidades": oportunidades,
            "convertidos": convertidos,
            "seguimientos_pendientes": seguimientos_pendientes,
        }

    @api.model
    def _obtener_cursos(self):
        model_name = "idiomas.curso"

        if not self._model_exists(model_name):
            return {
                "total": 0,
                "activos": 0,
                "proximos": 0,
                "cupos_totales": 0,
                "matriculados": 0,
                "cupos_disponibles": 0,
            }

        Curso = self.env[model_name].sudo()

        cursos = Curso.search([])

        activos = 0
        proximos = 0
        cupos_totales = 0
        matriculados = 0

        for curso in cursos:
            estado = ""

            if "estado" in Curso._fields:
                estado = curso.estado or ""

            if "activo" in Curso._fields:
                if curso.activo:
                    activos += 1
            elif "active" in Curso._fields:
                if curso.active:
                    activos += 1
            elif estado in {
                "activo",
                "abierto",
                "en_curso",
                "programado",
                "programada",
            }:
                activos += 1

            fecha_inicio = None

            for field_name in [
                "fecha_inicio",
                "start_date",
                "date_start",
            ]:
                if field_name in Curso._fields:
                    fecha_inicio = curso[field_name]
                    break

            if (
                fecha_inicio
                and fecha_inicio >= fields.Date.today()
            ):
                proximos += 1

            if "capacidad" in Curso._fields:
                cupos_totales += int(curso.capacidad or 0)

            if "cantidad_matriculados" in Curso._fields:
                matriculados += int(
                    curso.cantidad_matriculados or 0
                )
            elif "matricula_ids" in Curso._fields:
                matriculados += len(curso.matricula_ids)

        return {
            "total": len(cursos),
            "activos": activos,
            "proximos": proximos,
            "cupos_totales": cupos_totales,
            "matriculados": matriculados,
            "cupos_disponibles": max(
                cupos_totales - matriculados,
                0,
            ),
        }

    @api.model
    def _obtener_matriculas(self):
        model_name = "idiomas.matricula"

        if not self._model_exists(model_name):
            return {
                "total": 0,
                "borradores": 0,
                "pendientes_pago": 0,
                "confirmadas": 0,
                "canceladas": 0,
            }

        Matricula = self.env[model_name].sudo()

        total = Matricula.search_count([])

        state_field = self._first_existing_field(
            Matricula,
            ["state", "estado"],
        )

        resultado = {
            "total": total,
            "borradores": 0,
            "pendientes_pago": 0,
            "confirmadas": 0,
            "canceladas": 0,
        }

        if not state_field:
            return resultado

        matriculas = Matricula.search([])

        for matricula in matriculas:
            estado = matricula[state_field] or ""

            if estado in {"draft", "borrador"}:
                resultado["borradores"] += 1

            elif estado in {
                "pendiente",
                "pendiente_pago",
                "pending_payment",
            }:
                resultado["pendientes_pago"] += 1

            elif estado in {
                "confirmada",
                "confirmado",
                "confirmed",
                "active",
                "activa",
            }:
                resultado["confirmadas"] += 1

            elif estado in {
                "cancelada",
                "cancelado",
                "cancel",
                "cancelled",
            }:
                resultado["canceladas"] += 1

        return resultado

    @api.model
    def _obtener_pagos(self):
        posibles_modelos = [
            "idiomas.pago",
            "idiomas.payment",
        ]

        model_name = next(
            (
                name
                for name in posibles_modelos
                if self._model_exists(name)
            ),
            None,
        )

        if not model_name:
            return {
                "total": 0,
                "pendientes": 0,
                "procesados": 0,
                "rechazados": 0,
                "ingresos": 0.0,
            }

        Pago = self.env[model_name].sudo()
        pagos = Pago.search([])

        state_field = self._first_existing_field(
            Pago,
            ["state", "estado"],
        )

        amount_field = self._first_existing_field(
            Pago,
            [
                "monto",
                "amount",
                "importe",
                "total",
                "amount_total",
            ],
        )

        resultado = {
            "total": len(pagos),
            "pendientes": 0,
            "procesados": 0,
            "rechazados": 0,
            "ingresos": 0.0,
        }

        for pago in pagos:
            estado = (
                pago[state_field]
                if state_field
                else ""
            ) or ""

            if estado in {
                "draft",
                "pending",
                "pendiente",
                "pendiente_pago",
            }:
                resultado["pendientes"] += 1

            elif estado in {
                "paid",
                "done",
                "processed",
                "procesado",
                "pagado",
                "confirmado",
                "confirmed",
            }:
                resultado["procesados"] += 1

                if amount_field:
                    resultado["ingresos"] += float(
                        pago[amount_field] or 0.0
                    )

            elif estado in {
                "rejected",
                "rechazado",
                "cancel",
                "cancelled",
                "cancelado",
            }:
                resultado["rechazados"] += 1

        return resultado

    @api.model
    def _obtener_inventario(self):
        if not self._model_exists("product.product"):
            return {
                "materiales": 0,
                "stock_total": 0.0,
                "stock_critico": 0,
                "sin_stock": 0,
            }

        Product = self.env["product.product"].sudo()

        domain = []

        if "active" in Product._fields:
            domain.append(("active", "=", True))

        productos = Product.search(domain)

        materiales = []
        stock_total = 0.0
        stock_critico = 0
        sin_stock = 0

        for producto in productos:
            template = producto.product_tmpl_id

            es_material = False

            if (
                template
                and "es_material_idiomas" in template._fields
            ):
                es_material = bool(
                    template.es_material_idiomas
                )
            elif "es_material_idiomas" in Product._fields:
                es_material = bool(
                    producto.es_material_idiomas
                )

            if not es_material:
                continue

            materiales.append(producto)

            cantidad = float(
                getattr(producto, "qty_available", 0.0)
                or 0.0
            )

            stock_total += cantidad

            stock_minimo = 5.0

            for field_name in [
                "stock_minimo",
                "minimum_stock",
                "min_stock",
            ]:
                if field_name in Product._fields:
                    stock_minimo = float(
                        producto[field_name] or 0.0
                    )
                    break

                if (
                    template
                    and field_name in template._fields
                ):
                    stock_minimo = float(
                        template[field_name] or 0.0
                    )
                    break

            if cantidad <= 0:
                sin_stock += 1
            elif cantidad <= stock_minimo:
                stock_critico += 1

        return {
            "materiales": len(materiales),
            "stock_total": stock_total,
            "stock_critico": stock_critico,
            "sin_stock": sin_stock,
        }

    @api.model
    def _obtener_compras(self):
        if not self._model_exists("purchase.order"):
            return {
                "total": 0,
                "borradores": 0,
                "confirmadas": 0,
                "recibidas": 0,
                "canceladas": 0,
                "monto_total": 0.0,
            }

        Purchase = self.env["purchase.order"].sudo()

        compras = Purchase.search([])

        resultado = {
            "total": len(compras),
            "borradores": 0,
            "confirmadas": 0,
            "recibidas": 0,
            "canceladas": 0,
            "monto_total": 0.0,
        }

        for compra in compras:
            estado = compra.state or ""

            if estado in {"draft", "sent"}:
                resultado["borradores"] += 1

            elif estado in {
                "purchase",
                "to approve",
            }:
                resultado["confirmadas"] += 1

            elif estado in {"done"}:
                resultado["recibidas"] += 1

            elif estado in {"cancel"}:
                resultado["canceladas"] += 1

            if estado != "cancel":
                resultado["monto_total"] += float(
                    compra.amount_total or 0.0
                )

        return resultado

    @api.model
    def _obtener_actividad_reciente(self):
        actividades = []

        if self._model_exists("idiomas.matricula"):
            Matricula = self.env[
                "idiomas.matricula"
            ].sudo()

            matriculas = Matricula.search(
                [],
                order="create_date desc",
                limit=5,
            )

            for matricula in matriculas:
                estudiante = ""

                for field_name in [
                    "estudiante_id",
                    "partner_id",
                    "alumno_id",
                ]:
                    if field_name in Matricula._fields:
                        record = matricula[field_name]

                        estudiante = (
                            record.display_name
                            if record
                            else ""
                        )
                        break

                actividades.append(
                    {
                        "tipo": "matricula",
                        "titulo": "Nueva matrícula",
                        "descripcion": (
                            estudiante
                            or matricula.display_name
                        ),
                        "fecha": (
                            matricula.create_date.isoformat()
                            if matricula.create_date
                            else ""
                        ),
                    }
                )

        if self._model_exists("idiomas.pago"):
            Pago = self.env["idiomas.pago"].sudo()

            pagos = Pago.search(
                [],
                order="create_date desc",
                limit=5,
            )

            amount_field = self._first_existing_field(
                Pago,
                [
                    "monto",
                    "amount",
                    "importe",
                    "total",
                ],
            )

            for pago in pagos:
                monto = (
                    float(pago[amount_field] or 0.0)
                    if amount_field
                    else 0.0
                )

                actividades.append(
                    {
                        "tipo": "pago",
                        "titulo": "Pago registrado",
                        "descripcion": (
                            f"S/ {monto:,.2f}"
                        ),
                        "fecha": (
                            pago.create_date.isoformat()
                            if pago.create_date
                            else ""
                        ),
                    }
                )

        if self._model_exists("purchase.order"):
            Purchase = self.env[
                "purchase.order"
            ].sudo()

            compras = Purchase.search(
                [],
                order="create_date desc",
                limit=5,
            )

            for compra in compras:
                actividades.append(
                    {
                        "tipo": "compra",
                        "titulo": "Orden de compra",
                        "descripcion": (
                            f"{compra.name} · "
                            f"{compra.partner_id.display_name}"
                        ),
                        "fecha": (
                            compra.create_date.isoformat()
                            if compra.create_date
                            else ""
                        ),
                    }
                )

        actividades.sort(
            key=lambda item: item.get("fecha") or "",
            reverse=True,
        )

        return actividades[:8]

    @api.model
    def obtener_dashboard(self):
        crm = self._obtener_crm()
        cursos = self._obtener_cursos()
        matriculas = self._obtener_matriculas()
        pagos = self._obtener_pagos()
        inventario = self._obtener_inventario()
        compras = self._obtener_compras()

        return {
            "fecha_actualizacion": (
                fields.Datetime.now()
                .replace(tzinfo=timezone.utc)
                .isoformat()
            ),

            "resumen": {
                "interesados": crm["total"],
                "cursos_activos": cursos["activos"],
                "matriculas_confirmadas": matriculas[
                    "confirmadas"
                ],
                "ingresos": pagos["ingresos"],
                "compras": compras["monto_total"],
                "stock_critico": inventario[
                    "stock_critico"
                ],
            },

            "crm": crm,
            "cursos": cursos,
            "matriculas": matriculas,
            "pagos": pagos,
            "inventario": inventario,
            "compras": compras,

            "actividad_reciente":
                self._obtener_actividad_reciente(),
        }