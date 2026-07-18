from odoo import api, models
from odoo.exceptions import ValidationError


class InventarioService(models.AbstractModel):
    _name = "idiomas.inventario.service"
    _description = "Servicio de Inventario del Centro de Idiomas"

    @api.model
    def _get_warehouse(self):
        warehouse = self.env["stock.warehouse"].search(
            [("company_id", "=", self.env.company.id)],
            limit=1,
        )

        if not warehouse:
            raise ValidationError(
                "No existe un almacén configurado para la "
                "compañía actual."
            )

        if not warehouse.lot_stock_id:
            raise ValidationError(
                "El almacén no tiene una ubicación principal "
                "de existencias."
            )

        return warehouse

    @api.model
    def _get_material(self, product_template_id):
        if not product_template_id:
            raise ValidationError(
                "Debe indicar el material."
            )

        template = self.env["product.template"].browse(
            int(product_template_id)
        ).exists()

        if not template:
            raise ValidationError(
                "El material seleccionado no existe."
            )

        if not template.active:
            raise ValidationError(
                "El material seleccionado está archivado."
            )

        if not template.es_material_idiomas:
            raise ValidationError(
                "El producto seleccionado no pertenece al "
                "inventario del Centro de Idiomas."
            )

        if not template.is_storable:
            raise ValidationError(
                "El material debe ser almacenable."
            )

        product = template.product_variant_id

        if not product:
            raise ValidationError(
                "El material no tiene una variante de producto."
            )

        return template, product

    @api.model
    def _validate_quantity(self, cantidad):
        try:
            cantidad = float(cantidad)
        except (TypeError, ValueError):
            raise ValidationError(
                "La cantidad debe ser un número válido."
            )

        if cantidad <= 0:
            raise ValidationError(
                "La cantidad debe ser mayor que cero."
            )

        return cantidad

    @api.model
    def _get_stock_at_location(self, product, location):
        return product.with_context(
            location=location.id,
        ).qty_available

    @api.model
    def crear_material(self, values):
        values = values or {}

        name = str(values.get("name") or "").strip()

        if not name:
            raise ValidationError(
                "Debe ingresar el nombre del material."
            )

        categoria = values.get(
            "categoria_material_idiomas"
        )

        if not categoria:
            raise ValidationError(
                "Debe seleccionar la categoría del material."
            )

        area = values.get("area_responsable_idiomas")

        if not area:
            raise ValidationError(
                "Debe seleccionar el área responsable."
            )

        try:
            stock_minimo = float(
                values.get("stock_minimo_idiomas", 0)
            )
        except (TypeError, ValueError):
            raise ValidationError(
                "El stock mínimo debe ser numérico."
            )

        if stock_minimo < 0:
            raise ValidationError(
                "El stock mínimo no puede ser negativo."
            )

        default_code = str(
            values.get("default_code") or ""
        ).strip()

        if default_code:
            duplicated = self.env[
                "product.template"
            ].search_count(
                [
                    ("default_code", "=", default_code),
                    ("active", "in", [True, False]),
                ]
            )

            if duplicated:
                raise ValidationError(
                    "Ya existe un producto con el código "
                    f"interno {default_code}."
                )

        template = self.env["product.template"].create(
            {
                "name": name,
                "default_code": default_code or False,
                "es_material_idiomas": True,
                "is_storable": True,
                "sale_ok": False,
                "purchase_ok": True,
                "categoria_material_idiomas": categoria,
                "area_responsable_idiomas": area,
                "stock_minimo_idiomas": stock_minimo,
                "control_inventario_idiomas": bool(
                    values.get(
                        "control_inventario_idiomas",
                        True,
                    )
                ),
            }
        )

        return self._serialize_material(template)

    @api.model
    def actualizar_material(
        self,
        product_template_id,
        values,
    ):
        template, _product = self._get_material(
            product_template_id
        )

        values = values or {}
        allowed_fields = {
            "name",
            "default_code",
            "categoria_material_idiomas",
            "area_responsable_idiomas",
            "stock_minimo_idiomas",
            "control_inventario_idiomas",
        }

        clean_values = {
            key: value
            for key, value in values.items()
            if key in allowed_fields
        }

        if "name" in clean_values:
            clean_values["name"] = str(
                clean_values["name"] or ""
            ).strip()

            if not clean_values["name"]:
                raise ValidationError(
                    "El nombre del material no puede quedar "
                    "vacío."
                )

        if "stock_minimo_idiomas" in clean_values:
            try:
                clean_values[
                    "stock_minimo_idiomas"
                ] = float(
                    clean_values["stock_minimo_idiomas"]
                )
            except (TypeError, ValueError):
                raise ValidationError(
                    "El stock mínimo debe ser numérico."
                )

            if (
                clean_values["stock_minimo_idiomas"]
                < 0
            ):
                raise ValidationError(
                    "El stock mínimo no puede ser negativo."
                )

        new_code = str(
            clean_values.get("default_code") or ""
        ).strip()

        if "default_code" in clean_values:
            if new_code:
                duplicated = self.env[
                    "product.template"
                ].search_count(
                    [
                        ("id", "!=", template.id),
                        ("default_code", "=", new_code),
                        ("active", "in", [True, False]),
                    ]
                )

                if duplicated:
                    raise ValidationError(
                        "Ya existe otro producto con el código "
                        f"interno {new_code}."
                    )

                clean_values["default_code"] = new_code
            else:
                clean_values["default_code"] = False

        template.write(clean_values)

        return self._serialize_material(template)

    @api.model
    def registrar_entrada(
        self,
        product_template_id,
        cantidad,
        referencia=None,
    ):
        template, product = self._get_material(
            product_template_id
        )

        cantidad = self._validate_quantity(cantidad)

        warehouse = self._get_warehouse()
        picking_type = warehouse.in_type_id

        if not picking_type:
            raise ValidationError(
                "El almacén no tiene un tipo de operación "
                "configurado para recepciones."
            )

        source = picking_type.default_location_src_id

        destination = (
            picking_type.default_location_dest_id
            or warehouse.lot_stock_id
        )

        if not source or not destination:
            raise ValidationError(
                "La recepción no tiene ubicaciones "
                "correctamente configuradas."
            )

        stock_anterior = self._get_stock_at_location(
            product,
            warehouse.lot_stock_id,
        )

        origin = str(
            referencia
            or (
                "Entrada manual - "
                f"{template.default_code or template.name}"
            )
        ).strip()

        picking = self.env["stock.picking"].create({
            "picking_type_id": picking_type.id,
            "location_id": source.id,
            "location_dest_id": destination.id,
            "origin": origin,
            "move_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": product.id,
                        "product_uom_qty": cantidad,
                        "product_uom": product.uom_id.id,
                        "location_id": source.id,
                        "location_dest_id": destination.id,
                    },
                )
            ],
        })

        picking.action_confirm()

        for move in picking.move_ids:
            move._set_quantity_done(cantidad)

        validation_result = picking.button_validate()

        if picking.state != "done":
            raise ValidationError(
                "La recepción no pudo validarse "
                "automáticamente."
            )

        stock_actual = self._get_stock_at_location(
            product,
            warehouse.lot_stock_id,
        )

        cantidad_ingresada = (
            stock_actual - stock_anterior
        )

        if abs(cantidad_ingresada - cantidad) > 0.0001:
            raise ValidationError(
                "La cantidad procesada por el inventario "
                "no coincide con la cantidad solicitada. "
                f"Solicitada: {cantidad:g}. "
                f"Procesada: {cantidad_ingresada:g}."
            )

        return {
            "ok": True,
            "message": "Entrada registrada correctamente.",
            "picking_id": picking.id,
            "picking_name": picking.name,
            "product_template_id": template.id,
            "cantidad": cantidad,
            "stock_anterior": stock_anterior,
            "stock_actual": stock_actual,
            "cantidad_procesada": cantidad_ingresada,
            "validation_result": bool(validation_result),
        }

    @api.model
    def registrar_salida(
        self,
        product_template_id,
        cantidad,
        referencia=None,
    ):
        template, product = self._get_material(
            product_template_id
        )

        cantidad = self._validate_quantity(cantidad)

        warehouse = self._get_warehouse()
        picking_type = warehouse.out_type_id

        if not picking_type:
            raise ValidationError(
                "El almacén no tiene un tipo de operación "
                "configurado para entregas."
            )

        source = (
            picking_type.default_location_src_id
            or warehouse.lot_stock_id
        )

        destination = (
            picking_type.default_location_dest_id
        )

        if not source or not destination:
            raise ValidationError(
                "La entrega no tiene ubicaciones "
                "correctamente configuradas."
            )

        stock_anterior = self._get_stock_at_location(
            product,
            source,
        )

        if cantidad > stock_anterior:
            raise ValidationError(
                "Stock insuficiente. "
                f"Disponible: {stock_anterior:g}. "
                f"Solicitado: {cantidad:g}."
            )

        origin = str(
            referencia
            or (
                "Salida manual - "
                f"{template.default_code or template.name}"
            )
        ).strip()

        picking = self.env["stock.picking"].create({
            "picking_type_id": picking_type.id,
            "location_id": source.id,
            "location_dest_id": destination.id,
            "origin": origin,
            "move_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": product.id,
                        "product_uom_qty": cantidad,
                        "product_uom": product.uom_id.id,
                        "location_id": source.id,
                        "location_dest_id": destination.id,
                    },
                )
            ],
        })

        picking.action_confirm()
        picking.action_assign()

        for move in picking.move_ids:
            move._set_quantity_done(cantidad)

        validation_result = picking.button_validate()

        if picking.state != "done":
            raise ValidationError(
                "La salida no pudo validarse "
                "automáticamente."
            )

        stock_actual = self._get_stock_at_location(
            product,
            source,
        )

        cantidad_retirada = (
            stock_anterior - stock_actual
        )

        if abs(cantidad_retirada - cantidad) > 0.0001:
            raise ValidationError(
                "La cantidad retirada no coincide con "
                "la cantidad solicitada. "
                f"Solicitada: {cantidad:g}. "
                f"Procesada: {cantidad_retirada:g}."
            )

        return {
            "ok": True,
            "message": "Salida registrada correctamente.",
            "picking_id": picking.id,
            "picking_name": picking.name,
            "product_template_id": template.id,
            "cantidad": cantidad,
            "stock_anterior": stock_anterior,
            "stock_actual": stock_actual,
            "cantidad_procesada": cantidad_retirada,
            "validation_result": bool(validation_result),
        }

    @api.model
    def listar_materiales(
        self,
        search_term=None,
        categoria=None,
        area=None,
        stock_status=None,
        limit=100,
    ):
        domain = [
            ("es_material_idiomas", "=", True),
            ("active", "=", True),
        ]

        search_term = str(search_term or "").strip()

        if search_term:
            domain += [
                "|",
                ("name", "ilike", search_term),
                ("default_code", "ilike", search_term),
            ]

        if categoria:
            domain.append(
                (
                    "categoria_material_idiomas",
                    "=",
                    categoria,
                )
            )

        if area:
            domain.append(
                (
                    "area_responsable_idiomas",
                    "=",
                    area,
                )
            )

        templates = self.env["product.template"].search(
            domain,
            order="name asc",
            limit=int(limit or 100),
        )

        materials = [
            self._serialize_material(template)
            for template in templates
        ]

        if stock_status:
            materials = [
                material
                for material in materials
                if material["estado_stock"]
                == stock_status
            ]

        return materials

    @api.model
    def obtener_resumen(self):
        materials = self.env["product.template"].search(
            [
                ("es_material_idiomas", "=", True),
                ("active", "=", True),
            ]
        )

        serialized = [
            self._serialize_material(template)
            for template in materials
        ]

        return {
            "total_materiales": len(serialized),
            "stock_normal": sum(
                1
                for item in serialized
                if item["estado_stock"] == "normal"
            ),
            "stock_critico": sum(
                1
                for item in serialized
                if item["estado_stock"] == "critico"
            ),
            "sin_stock": sum(
                1
                for item in serialized
                if item["estado_stock"] == "sin_stock"
            ),
            "sin_control": sum(
                1
                for item in serialized
                if item["estado_stock"] == "sin_control"
            ),
            "unidades_disponibles": sum(
                item["stock_actual"]
                for item in serialized
            ),
        }

    @api.model
    def listar_movimientos(
        self,
        product_template_id=None,
        limit=50,
    ):
        domain = [
            ("state", "=", "done"),
        ]

        if product_template_id:
            template, product = self._get_material(
                product_template_id
            )
            domain.append(
                ("product_id", "=", product.id)
            )
        else:
            templates = self.env[
                "product.template"
            ].search(
                [
                    ("es_material_idiomas", "=", True),
                    ("active", "in", [True, False]),
                ]
            )

            product_ids = templates.mapped(
                "product_variant_id"
            ).ids

            if not product_ids:
                return []

            domain.append(
                ("product_id", "in", product_ids)
            )

        moves = self.env["stock.move"].search(
            domain,
            order="id desc",
            limit=int(limit or 50),
        )

        result = []

        for move in moves:
            source_usage = move.location_id.usage
            destination_usage = (
                move.location_dest_id.usage
            )

            if (
                source_usage == "supplier"
                and destination_usage == "internal"
            ):
                movement_type = "entrada"
            elif (
                source_usage == "internal"
                and destination_usage == "customer"
            ):
                movement_type = "salida"
            else:
                movement_type = "otro"

            result.append(
                {
                    "id": move.id,
                    "tipo": movement_type,
                    "producto_id": move.product_id.id,
                    "producto": move.product_id.display_name,
                    "cantidad": move.quantity,
                    "unidad": move.product_uom.name,
                    "origen": move.location_id.complete_name,
                    "destino": (
                        move.location_dest_id.complete_name
                    ),
                    "transferencia_id": (
                        move.picking_id.id
                        if move.picking_id
                        else False
                    ),
                    "transferencia": (
                        move.picking_id.name
                        if move.picking_id
                        else ""
                    ),
                    "referencia": (
                        move.picking_id.origin
                        if move.picking_id
                        else ""
                    ),
                    "estado": move.state,
                }
            )

        return result

    @api.model
    def archivar_material(self, product_template_id):
        template, _product = self._get_material(
            product_template_id
        )

        template.action_archivar_material_idiomas()

        return {
            "ok": True,
            "message": "Material archivado correctamente.",
            "product_template_id": template.id,
        }

    @api.model
    def _serialize_material(self, template):
        template.ensure_one()

        warehouse = self._get_warehouse()
        product = template.product_variant_id

        stock_actual = (
            self._get_stock_at_location(
                product,
                warehouse.lot_stock_id,
            )
            if product
            else 0.0
        )

        if not template.control_inventario_idiomas:
            estado = "sin_control"
        elif stock_actual <= 0:
            estado = "sin_stock"
        elif stock_actual <= template.stock_minimo_idiomas:
            estado = "critico"
        else:
            estado = "normal"

        return {
            "id": template.id,
            "product_id": (
                product.id
                if product
                else False
            ),
            "name": template.name,
            "default_code": template.default_code or "",
            "categoria": (
                template.categoria_material_idiomas
                or ""
            ),
            "area": (
                template.area_responsable_idiomas
                or ""
            ),
            "stock_minimo": (
                template.stock_minimo_idiomas
            ),
            "stock_actual": stock_actual,
            "estado_stock": estado,
            "control_inventario": (
                template.control_inventario_idiomas
            ),
            "unidad": template.uom_id.name,
            "active": template.active,
        }