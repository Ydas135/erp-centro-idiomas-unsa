from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class IdiomasComprasService(models.AbstractModel):
    _name = "idiomas.compras.service"
    _description = "Servicio de compras del Centro de Idiomas"

    @api.model
    def listar_proveedores(self):
        proveedores = self.env["res.partner"].search(
            [
                ("supplier_rank", ">", 0),
                ("active", "=", True),
            ],
            order="name asc",
        )

        return [
            {
                "id": proveedor.id,
                "name": proveedor.name,
                "vat": proveedor.vat or "",
                "email": proveedor.email or "",
                "phone": proveedor.phone or proveedor.mobile or "",
            }
            for proveedor in proveedores
        ]

    @api.model
    def crear_proveedor(self, values):
        nombre = (
            values.get("name")
            or values.get("nombre")
            or ""
        ).strip()

        ruc = (
            values.get("vat")
            or values.get("ruc")
            or ""
        ).strip()

        email = (
            values.get("email")
            or ""
        ).strip()

        telefono = (
            values.get("phone")
            or values.get("telefono")
            or ""
        ).strip()

        if not nombre:
            raise ValidationError(
                "El nombre del proveedor es obligatorio."
            )

        if email and "@" not in email:
            raise ValidationError(
                "El correo electrónico del proveedor no es válido."
            )

        if ruc:
            proveedor_existente = self.env[
                "res.partner"
            ].search(
                [
                    ("vat", "=", ruc),
                ],
                limit=1,
            )

            if proveedor_existente:
                raise ValidationError(
                    f"Ya existe un proveedor registrado con el RUC {ruc}."
                )

        proveedor = self.env[
            "res.partner"
        ].create(
            {
                "name": nombre,
                "vat": ruc or False,
                "email": email or False,
                "phone": telefono or False,
                "supplier_rank": 1,
                "company_type": "company",
            }
        )

        return {
            "id": proveedor.id,
            "name": proveedor.name,
            "nombre": proveedor.name,
            "vat": proveedor.vat or "",
            "ruc": proveedor.vat or "",
            "email": proveedor.email or "",
            "phone": proveedor.phone or "",
            "telefono": proveedor.phone or "",
        }

    @api.model
    def listar_materiales_compra(self):
        materiales = self.env["product.template"].search(
            [
                ("es_material_idiomas", "=", True),
                ("active", "=", True),
            ],
            order="name asc",
        )

        resultado = []

        for material in materiales:
            variante = material.product_variant_id

            resultado.append(
                {
                    "id": material.id,
                    "product_id": variante.id,
                    "name": material.name,
                    "default_code": material.default_code or "",
                    "uom_id": material.uom_id.id,
                    "uom_name": material.uom_id.name,
                    "stock_actual": material.stock_actual_idiomas,
                    "stock_minimo": material.stock_minimo_idiomas,
                }
            )

        return resultado

    @api.model
    def crear_compra(self, values):
        proveedor_id = int(values.get("proveedor_id") or 0)
        referencia = (values.get("referencia") or "").strip()
        lineas = values.get("lineas") or []

        proveedor = self.env["res.partner"].browse(
            proveedor_id
        ).exists()

        if not proveedor:
            raise ValidationError(
                "Selecciona un proveedor válido."
            )

        if proveedor.supplier_rank <= 0:
            proveedor.supplier_rank = 1

        if not lineas:
            raise ValidationError(
                "La compra debe contener al menos un material."
            )

        order_lines = []

        productos_agregados = set()

        for linea in lineas:
            product_id = int(linea.get("product_id") or 0)
            cantidad = float(linea.get("cantidad") or 0)
            precio_unitario = float(
                linea.get("precio_unitario") or 0
            )

            producto = self.env["product.product"].browse(
                product_id
            ).exists()

            if not producto:
                raise ValidationError(
                    "Uno de los materiales seleccionados no existe."
                )

            if not producto.product_tmpl_id.es_material_idiomas:
                raise ValidationError(
                    f"{producto.display_name} no pertenece "
                    "al inventario del Centro de Idiomas."
                )

            if product_id in productos_agregados:
                raise ValidationError(
                    f"El material {producto.display_name} "
                    "está repetido en la compra."
                )

            if cantidad <= 0:
                raise ValidationError(
                    "La cantidad debe ser mayor que cero."
                )

            if precio_unitario < 0:
                raise ValidationError(
                    "El precio unitario no puede ser negativo."
                )

            productos_agregados.add(product_id)

            order_lines.append(
                (
                    0,
                    0,
                    {
                        "product_id": producto.id,
                        "name": producto.display_name,
                        "product_qty": cantidad,
                        "product_uom_id": producto.uom_id.id,
                        "price_unit": precio_unitario,
                        "date_planned": fields.Datetime.now(),
                    },
                )
            )

        compra = self.env["purchase.order"].create(
            {
                "partner_id": proveedor.id,
                "partner_ref": referencia or False,
                "order_line": order_lines,
            }
        )

        return self._serializar_compra(compra)

    @api.model
    def confirmar_compra(self, purchase_order_id):
        compra = self.env["purchase.order"].browse(
            int(purchase_order_id)
        ).exists()

        if not compra:
            raise UserError("La compra no existe.")

        if compra.state not in ("draft", "sent"):
            raise UserError(
                "Solo pueden confirmarse compras en borrador."
            )

        compra.button_confirm()

        return self._serializar_compra(compra)

    @api.model
    def recibir_compra(self, purchase_order_id):
        compra = self.env["purchase.order"].browse(
            int(purchase_order_id)
        ).exists()

        if not compra:
            raise UserError("La compra no existe.")

        if compra.state not in ("purchase", "done"):
            raise UserError(
                "La compra debe estar confirmada antes "
                "de registrar la recepción."
            )

        recepciones = compra.picking_ids.filtered(
            lambda picking: picking.state not in (
                "done",
                "cancel",
            )
        )

        if not recepciones:
            raise UserError(
                "La compra no tiene recepciones pendientes."
            )

        for picking in recepciones:
            if picking.state == "draft":
                picking.action_confirm()

            if picking.state in ("confirmed", "waiting"):
                picking.action_assign()

            for movimiento in picking.move_ids:
                cantidad_pendiente = (
                    movimiento.product_uom_qty
                    - movimiento.quantity
                )

                if cantidad_pendiente > 0:
                    movimiento.quantity = (
                        movimiento.product_uom_qty
                    )

            resultado = picking.button_validate()

            if isinstance(resultado, dict):
                modelo = resultado.get("res_model")
                res_id = resultado.get("res_id")

                if modelo and res_id:
                    wizard = self.env[modelo].browse(res_id)

                    if hasattr(wizard, "process"):
                        wizard.process()
                    elif hasattr(
                        wizard,
                        "process_cancel_backorder",
                    ):
                        wizard.process_cancel_backorder()

        compra.invalidate_recordset()

        return self._serializar_compra(compra)

    @api.model
    def cancelar_compra(self, purchase_order_id):
        compra = self.env["purchase.order"].browse(
            int(purchase_order_id)
        ).exists()

        if not compra:
            raise UserError("La compra no existe.")

        if compra.state in ("purchase", "done"):
            raise UserError(
                "No puede cancelarse una compra confirmada "
                "desde este panel."
            )

        compra.button_cancel()

        return self._serializar_compra(compra)

    @api.model
    def listar_compras(self, limit=50):
        compras = self.env["purchase.order"].search(
            [],
            order="date_order desc, id desc",
            limit=int(limit or 50),
        )

        return [
            self._serializar_compra(compra)
            for compra in compras
        ]

    @api.model
    def obtener_resumen(self):
        PurchaseOrder = self.env["purchase.order"]

        compras = PurchaseOrder.search([])

        borradores = compras.filtered(
            lambda compra: compra.state in ("draft", "sent")
        )

        confirmadas = compras.filtered(
            lambda compra: compra.state == "purchase"
        )

        completadas = compras.filtered(
            lambda compra: compra.state == "done"
        )

        canceladas = compras.filtered(
            lambda compra: compra.state == "cancel"
        )

        total_comprado = sum(
            compras.filtered(
                lambda compra: compra.state in (
                    "purchase",
                    "done",
                )
            ).mapped("amount_total")
        )

        return {
            "total": len(compras),
            "borradores": len(borradores),
            "confirmadas": len(confirmadas),
            "completadas": len(completadas),
            "canceladas": len(canceladas),
            "total_comprado": total_comprado,
        }

    def _serializar_compra(self, compra):
        return {
            "id": compra.id,
            "name": compra.name,
            "proveedor_id": compra.partner_id.id,
            "proveedor": compra.partner_id.name,
            "referencia": compra.partner_ref or "",
            "fecha": (
                fields.Datetime.to_string(compra.date_order)
                if compra.date_order
                else ""
            ),
            "state": compra.state,
            "estado": self._estado_compra(compra.state),
            "currency": compra.currency_id.name,
            "amount_untaxed": compra.amount_untaxed,
            "amount_tax": compra.amount_tax,
            "amount_total": compra.amount_total,
            "cantidad_lineas": len(compra.order_line),
            "recepciones": [
                {
                    "id": picking.id,
                    "name": picking.name,
                    "state": picking.state,
                }
                for picking in compra.picking_ids
            ],
            "lineas": [
                {
                    "id": linea.id,
                    "product_id": linea.product_id.id,
                    "producto": linea.product_id.display_name,
                    "cantidad": linea.product_qty,
                    "cantidad_recibida": linea.qty_received,
                    "precio_unitario": linea.price_unit,
                    "subtotal": linea.price_subtotal,
                    "uom": linea.product_uom_id.name or "",
                }
                for linea in compra.order_line
            ],
        }

    def _estado_compra(self, state):
        estados = {
            "draft": "Borrador",
            "sent": "Solicitud enviada",
            "to approve": "Por aprobar",
            "purchase": "Confirmada",
            "done": "Completada",
            "cancel": "Cancelada",
        }

        return estados.get(state, state)