from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    es_material_idiomas = fields.Boolean(
        string="Material del Centro de Idiomas",
        default=False,
        index=True,
    )

    categoria_material_idiomas = fields.Selection(
        selection=[
            ("academico", "Material académico"),
            ("administrativo", "Material administrativo"),
            ("tecnologico", "Equipo tecnológico"),
            ("publicitario", "Material publicitario"),
            ("limpieza", "Material de limpieza"),
            ("otro", "Otro"),
        ],
        string="Categoría del material",
        index=True,
    )

    area_responsable_idiomas = fields.Selection(
        selection=[
            ("academica", "Área académica"),
            ("administracion", "Administración"),
            ("marketing", "Marketing"),
            ("tecnologia", "Tecnología"),
            ("servicios", "Servicios generales"),
        ],
        string="Área responsable",
    )

    stock_minimo_idiomas = fields.Float(
        string="Stock mínimo",
        default=0.0,
        digits="Product Unit of Measure",
    )

    control_inventario_idiomas = fields.Boolean(
        string="Controlar existencias",
        default=True,
    )

    estado_stock_idiomas = fields.Selection(
        selection=[
            ("sin_control", "Sin control"),
            ("sin_stock", "Sin stock"),
            ("critico", "Stock crítico"),
            ("normal", "Stock normal"),
        ],
        string="Estado de inventario",
        compute="_compute_estado_stock_idiomas",
    )

    stock_actual_idiomas = fields.Float(
        string="Stock actual",
        compute="_compute_stock_actual_idiomas",
        digits="Product Unit of Measure",
    )

    @api.depends_context("company")
    def _compute_stock_actual_idiomas(self):
        warehouse = self.env["stock.warehouse"].search(
            [
                ("company_id", "=", self.env.company.id),
            ],
            limit=1,
        )

        stock_location = warehouse.lot_stock_id

        for template in self:
            stock_actual = 0.0

            if (
                template.es_material_idiomas
                and template.product_variant_id
                and stock_location
            ):
                stock_actual = (
                    template.product_variant_id
                    .with_context(location=stock_location.id)
                    .qty_available
                )

            template.stock_actual_idiomas = stock_actual


    @api.depends(
        "stock_minimo_idiomas",
        "control_inventario_idiomas",
        "es_material_idiomas",
    )
    @api.depends_context("company")
    def _compute_estado_stock_idiomas(self):
        for template in self:
            stock_actual = template.stock_actual_idiomas

            if (
                not template.es_material_idiomas
                or not template.control_inventario_idiomas
            ):
                template.estado_stock_idiomas = "sin_control"

            elif stock_actual <= 0:
                template.estado_stock_idiomas = "sin_stock"

            elif stock_actual <= template.stock_minimo_idiomas:
                template.estado_stock_idiomas = "critico"

            else:
                template.estado_stock_idiomas = "normal"

    @api.constrains("stock_minimo_idiomas")
    def _check_stock_minimo_idiomas(self):
        for template in self:
            if template.stock_minimo_idiomas < 0:
                raise ValidationError(
                    "El stock mínimo no puede ser negativo."
                )

    @api.constrains(
        "es_material_idiomas",
        "is_storable",
    )
    def _check_material_almacenable(self):
        for template in self:
            if (
                template.es_material_idiomas
                and not template.is_storable
            ):
                raise ValidationError(
                    "Un material del Centro de Idiomas debe "
                    "ser un producto almacenable."
                )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("es_material_idiomas"):
                values["is_storable"] = True

                if not values.get("default_code"):
                    values["default_code"] = (
                        self.env["ir.sequence"].next_by_code(
                            "idiomas.material"
                        )
                        or "MAT-NUEVO"
                    )

        return super().create(vals_list)

    def write(self, values):
        if values.get("es_material_idiomas"):
            values["is_storable"] = True

        return super().write(values)

    def action_archivar_material_idiomas(self):
        for template in self:
            if not template.es_material_idiomas:
                raise ValidationError(
                    "El producto seleccionado no es un "
                    "material del Centro de Idiomas."
                )

            if template.stock_actual_idiomas > 0:
                raise ValidationError(
                    "No puede archivar un material que todavía "
                    "tiene existencias disponibles."
                )

            template.active = False

        return True