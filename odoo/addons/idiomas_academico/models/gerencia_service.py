from datetime import date, datetime, time, timedelta, timezone

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class IdiomasGerenciaService(models.AbstractModel):
    _name = "idiomas.gerencia.service"
    _description = "Servicio de Gerencia del Centro de Idiomas"

    @api.model
    def _model_exists(self, model_name):
        return model_name in self.env.registry.models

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
    def _obtener_rango(self, periodo):
        hoy = fields.Date.context_today(self)

        if periodo == "mes":
            fecha_inicio = hoy.replace(day=1)
            fecha_fin = fecha_inicio + relativedelta(months=1)

        elif periodo == "trimestre":
            primer_mes = ((hoy.month - 1) // 3) * 3 + 1

            fecha_inicio = hoy.replace(
                month=primer_mes,
                day=1,
            )

            fecha_fin = fecha_inicio + relativedelta(months=3)

        elif periodo == "anio":
            fecha_inicio = hoy.replace(
                month=1,
                day=1,
            )

            fecha_fin = fecha_inicio + relativedelta(years=1)

        else:
            raise ValidationError(
                "El periodo debe ser mes, trimestre o anio."
            )

        inicio_datetime = datetime.combine(
            fecha_inicio,
            time.min,
        )

        fin_datetime = datetime.combine(
            fecha_fin,
            time.min,
        )

        return {
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "inicio_datetime": inicio_datetime,
            "fin_datetime": fin_datetime,
        }

    @api.model
    def _crear_dominio_fecha(
        self,
        model,
        rango,
        candidatos=None,
    ):
        candidatos = candidatos or [
            "fecha",
            "fecha_pago",
            "date",
            "date_order",
            "create_date",
        ]

        campo_fecha = self._first_existing_field(
            model,
            candidatos,
        )

        if not campo_fecha:
            return []

        field_type = model._fields[campo_fecha].type

        if field_type == "date":
            return [
                (
                    campo_fecha,
                    ">=",
                    rango["fecha_inicio"],
                ),
                (
                    campo_fecha,
                    "<",
                    rango["fecha_fin"],
                ),
            ]

        return [
            (
                campo_fecha,
                ">=",
                fields.Datetime.to_string(
                    rango["inicio_datetime"]
                ),
            ),
            (
                campo_fecha,
                "<",
                fields.Datetime.to_string(
                    rango["fin_datetime"]
                ),
            ),
        ]

    @api.model
    def _sumar_campo(
        self,
        records,
        field_candidates,
    ):
        if not records:
            return 0.0

        model = records.env[records._name]

        field_name = self._first_existing_field(
            model,
            field_candidates,
        )

        if not field_name:
            return 0.0

        return sum(
            float(record[field_name] or 0.0)
            for record in records
        )

    @api.model
    def _obtener_ingresos(self, rango):
        model_name = next(
            (
                name
                for name in [
                    "idiomas.pago",
                    "idiomas.payment",
                ]
                if self._model_exists(name)
            ),
            None,
        )

        if not model_name:
            return {
                "cantidad": 0,
                "total": 0.0,
                "pendiente": 0.0,
                "rechazado": 0.0,
            }

        Pago = self.env[model_name].sudo()

        domain = self._crear_dominio_fecha(
            Pago,
            rango,
            [
                "fecha_pago",
                "fecha",
                "date",
                "create_date",
            ],
        )

        pagos = Pago.search(domain)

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

        total = 0.0
        pendiente = 0.0
        rechazado = 0.0
        procesados = 0

        estados_procesados = {
            "paid",
            "done",
            "processed",
            "procesado",
            "pagado",
            "confirmado",
            "confirmed",
        }

        estados_pendientes = {
            "draft",
            "pending",
            "pendiente",
            "pendiente_pago",
        }

        estados_rechazados = {
            "rejected",
            "rechazado",
            "cancel",
            "cancelled",
            "cancelado",
        }

        for pago in pagos:
            estado = (
                pago[state_field]
                if state_field
                else ""
            ) or ""

            monto = (
                float(pago[amount_field] or 0.0)
                if amount_field
                else 0.0
            )

            if estado in estados_procesados:
                total += monto
                procesados += 1

            elif estado in estados_pendientes:
                pendiente += monto

            elif estado in estados_rechazados:
                rechazado += monto

        return {
            "cantidad": procesados,
            "total": total,
            "pendiente": pendiente,
            "rechazado": rechazado,
        }

    @api.model
    def _obtener_compras(self, rango):
        if not self._model_exists("purchase.order"):
            return {
                "cantidad": 0,
                "total": 0.0,
                "borradores": 0,
                "confirmadas": 0,
                "recibidas": 0,
            }

        Purchase = self.env["purchase.order"].sudo()

        domain = self._crear_dominio_fecha(
            Purchase,
            rango,
            [
                "date_order",
                "create_date",
            ],
        )

        compras = Purchase.search(domain)

        resultado = {
            "cantidad": 0,
            "total": 0.0,
            "borradores": 0,
            "confirmadas": 0,
            "recibidas": 0,
        }

        for compra in compras:
            estado = compra.state or ""

            if estado == "cancel":
                continue

            resultado["cantidad"] += 1
            resultado["total"] += float(
                compra.amount_total or 0.0
            )

            if estado in {"draft", "sent"}:
                resultado["borradores"] += 1

            elif estado in {"purchase", "to approve"}:
                resultado["confirmadas"] += 1

            elif estado == "done":
                resultado["recibidas"] += 1

        return resultado

    @api.model
    def _obtener_matriculas(self, rango):
        if not self._model_exists("idiomas.matricula"):
            return {
                "total": 0,
                "confirmadas": 0,
                "pendientes": 0,
                "canceladas": 0,
            }

        Matricula = self.env["idiomas.matricula"].sudo()

        domain = self._crear_dominio_fecha(
            Matricula,
            rango,
            [
                "fecha_matricula",
                "fecha",
                "create_date",
            ],
        )

        matriculas = Matricula.search(domain)

        state_field = self._first_existing_field(
            Matricula,
            ["state", "estado"],
        )

        resultado = {
            "total": len(matriculas),
            "confirmadas": 0,
            "pendientes": 0,
            "canceladas": 0,
        }

        for matricula in matriculas:
            estado = (
                matricula[state_field]
                if state_field
                else ""
            ) or ""

            if estado in {
                "confirmada",
                "confirmado",
                "confirmed",
                "active",
                "activa",
            }:
                resultado["confirmadas"] += 1

            elif estado in {
                "draft",
                "borrador",
                "pendiente",
                "pendiente_pago",
                "pending_payment",
            }:
                resultado["pendientes"] += 1

            elif estado in {
                "cancelada",
                "cancelado",
                "cancel",
                "cancelled",
            }:
                resultado["canceladas"] += 1

        return resultado

    @api.model
    def _obtener_crm(self, rango):
        if not self._model_exists("crm.lead"):
            return {
                "interesados": 0,
                "oportunidades": 0,
                "convertidos": 0,
                "conversion": 0.0,
            }

        Lead = self.env["crm.lead"].sudo()

        domain = self._crear_dominio_fecha(
            Lead,
            rango,
            ["create_date"],
        )

        leads = Lead.search(domain)

        interesados = len(leads)
        oportunidades = 0
        convertidos = 0

        for lead in leads:
            if (
                "type" in Lead._fields
                and lead.type == "opportunity"
            ):
                oportunidades += 1

            if (
                "probability" in Lead._fields
                and float(lead.probability or 0.0) >= 100
            ):
                convertidos += 1

        conversion = (
            round(
                (convertidos / interesados) * 100,
                2,
            )
            if interesados
            else 0.0
        )

        return {
            "interesados": interesados,
            "oportunidades": oportunidades,
            "convertidos": convertidos,
            "conversion": conversion,
        }

    @api.model
    def _obtener_inventario(self):
        dashboard = self.env[
            "idiomas.dashboard.service"
        ].sudo().obtener_dashboard()

        return dashboard.get(
            "inventario",
            {
                "materiales": 0,
                "stock_total": 0.0,
                "stock_critico": 0,
                "sin_stock": 0,
            },
        )

    @api.model
    def _obtener_alertas(
        self,
        ingresos,
        compras,
        matriculas,
        crm,
        inventario,
    ):
        alertas = []

        if inventario["sin_stock"] > 0:
            alertas.append(
                {
                    "tipo": "danger",
                    "titulo": "Materiales sin stock",
                    "descripcion": (
                        f"{inventario['sin_stock']} materiales "
                        "no tienen unidades disponibles."
                    ),
                    "modulo": "inventario",
                }
            )

        if inventario["stock_critico"] > 0:
            alertas.append(
                {
                    "tipo": "warning",
                    "titulo": "Stock crítico",
                    "descripcion": (
                        f"{inventario['stock_critico']} materiales "
                        "requieren reposición."
                    ),
                    "modulo": "inventario",
                }
            )

        if ingresos["pendiente"] > 0:
            alertas.append(
                {
                    "tipo": "warning",
                    "titulo": "Pagos pendientes",
                    "descripcion": (
                        "Existen pagos pendientes por "
                        f"S/ {ingresos['pendiente']:,.2f}."
                    ),
                    "modulo": "operaciones",
                }
            )

        if matriculas["pendientes"] > 0:
            alertas.append(
                {
                    "tipo": "info",
                    "titulo": "Matrículas pendientes",
                    "descripcion": (
                        f"{matriculas['pendientes']} matrículas "
                        "aún no están confirmadas."
                    ),
                    "modulo": "matriculas",
                }
            )

        if compras["borradores"] > 0:
            alertas.append(
                {
                    "tipo": "info",
                    "titulo": "Compras en borrador",
                    "descripcion": (
                        f"{compras['borradores']} órdenes "
                        "todavía no han sido confirmadas."
                    ),
                    "modulo": "compras",
                }
            )

        if crm["interesados"] > 0 and crm["conversion"] < 20:
            alertas.append(
                {
                    "tipo": "warning",
                    "titulo": "Conversión comercial baja",
                    "descripcion": (
                        "La conversión del periodo es "
                        f"{crm['conversion']:.2f}%."
                    ),
                    "modulo": "admisiones",
                }
            )

        if not alertas:
            alertas.append(
                {
                    "tipo": "success",
                    "titulo": "Operación estable",
                    "descripcion": (
                        "No se detectaron alertas críticas "
                        "en el periodo seleccionado."
                    ),
                    "modulo": "dashboard",
                }
            )

        return alertas

    @api.model
    def obtener_reporte(self, periodo="mes"):
        rango = self._obtener_rango(periodo)

        ingresos = self._obtener_ingresos(rango)
        compras = self._obtener_compras(rango)
        matriculas = self._obtener_matriculas(rango)
        crm = self._obtener_crm(rango)
        inventario = self._obtener_inventario()

        balance = (
            ingresos["total"]
            - compras["total"]
        )

        margen = (
            round(
                (balance / ingresos["total"]) * 100,
                2,
            )
            if ingresos["total"]
            else 0.0
        )

        alertas = self._obtener_alertas(
            ingresos,
            compras,
            matriculas,
            crm,
            inventario,
        )

        return {
            "fecha_actualizacion": (
                fields.Datetime.now()
                .replace(tzinfo=timezone.utc)
                .isoformat()
            ),

            "periodo": periodo,

            "rango": {
                "inicio": rango[
                    "fecha_inicio"
                ].isoformat(),
                "fin": (
                    rango["fecha_fin"] - timedelta(days=1)
                ).isoformat(),
            },

            "indicadores": {
                "ingresos": ingresos["total"],
                "compras": compras["total"],
                "balance": balance,
                "margen": margen,
                "matriculas": matriculas["confirmadas"],
                "conversion": crm["conversion"],
            },

            "ingresos": ingresos,
            "compras": compras,
            "matriculas": matriculas,
            "crm": crm,
            "inventario": inventario,
            "alertas": alertas,
        }