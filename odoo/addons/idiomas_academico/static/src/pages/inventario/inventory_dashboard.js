/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class InventoryDashboard extends Component {
    static template = "idiomas_academico.InventoryDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            error: null,

            summary: {
                total_materiales: 0,
                materiales_normales: 0,
                materiales_criticos: 0,
                materiales_sin_stock: 0,
                stock_total: 0,
            },

            materials: [],
            filteredMaterials: [],
            movements: [],

            searchTerm: "",
            stockStatus: "todos",
            category: "todas",

            showMaterialForm: false,
            savingMaterial: false,
            materialFormError: null,
            editingMaterialId: null,

            materialForm: {
                name: "",
                categoria_material_idiomas: "academico",
                area_responsable_idiomas: "academica",
                stock_minimo_idiomas: 0,
                uom_id: 1,
                control_inventario_idiomas: true,
            },

            showMovementForm: false,
            savingMovement: false,
            movementFormError: null,

            movementForm: {
                type: "entrada",
                materialId: null,
                materialName: "",
                currentStock: 0,
                quantity: 1,
                reference: "",
            },
        });

        onWillStart(async () => {
            await this.loadInventory();
        });
    }

    async loadInventory() {
        this.state.loading = true;
        this.state.error = null;

        try {
            const [materials, movements] =
                await Promise.all([
                    this.orm.call(
                        "idiomas.inventario.service",
                        "listar_materiales",
                        []
                    ),
                    this.orm.call(
                        "idiomas.inventario.service",
                        "listar_movimientos",
                        [null, 15]
                    ),
                ]);

            this.state.materials =
                Array.isArray(materials)
                    ? materials
                    : [];

            this.state.movements =
                Array.isArray(movements)
                    ? movements
                    : [];

            this.calculateSummary();
            this.applyFilters();
        } catch (error) {
            console.error(
                "Error cargando inventario:",
                error
            );

            this.state.error =
                error?.data?.arguments?.[0]
                || error?.data?.message
                || error?.message
                || (
                    "No se pudo cargar la información "
                    + "del inventario."
                );

            this.notification.add(
                this.state.error,
                {
                    title: "Error de inventario",
                    type: "danger",
                }
            );
        } finally {
            this.state.loading = false;
        }
    }

    calculateSummary() {
        const materials = this.state.materials;

        this.state.summary = {
            total_materiales: materials.length,

            materiales_normales: materials.filter(
                (material) => material.estado_stock === "normal",
            ).length,

            materiales_criticos: materials.filter(
                (material) => material.estado_stock === "critico",
            ).length,

            materiales_sin_stock: materials.filter(
                (material) => material.estado_stock === "sin_stock",
            ).length,

            stock_total: materials.reduce(
                (total, material) =>
                    total + Number(material.stock_actual || 0),
                0,
            ),
        };
    }

    async onRefresh() {
        await this.loadInventory();

        if (!this.state.error) {
            this.notification.add(
                "Inventario actualizado correctamente.",
                {
                    title: "Inventario",
                    type: "success",
                },
            );
        }
    }

    applyFilters() {
        const searchTerm = (this.state.searchTerm || "")
            .trim()
            .toLowerCase();

        const stockStatus = this.state.stockStatus;
        const category = this.state.category;

        this.state.filteredMaterials = this.state.materials.filter(
            (material) => {
                const name = (material.name || "").toLowerCase();
                const code = (
                    material.default_code || ""
                ).toLowerCase();

                const matchesSearch =
                    !searchTerm ||
                    name.includes(searchTerm) ||
                    code.includes(searchTerm);

                const matchesStatus =
                    stockStatus === "todos" ||
                    material.estado_stock === stockStatus;

                const matchesCategory =
                    category === "todas" ||
                    material.categoria === category;

                return (
                    matchesSearch &&
                    matchesStatus &&
                    matchesCategory
                );
            },
        );
    }

    onSearchInput(event) {
        this.state.searchTerm = event.target.value;
        this.applyFilters();
    }

    onStatusChange(event) {
        this.state.stockStatus = event.target.value;
        this.applyFilters();
    }

    onCategoryChange(event) {
        this.state.category = event.target.value;
        this.applyFilters();
    }

    resetMaterialForm() {
        this.state.editingMaterialId = null;

        this.state.materialForm.name = "";
        this.state.materialForm.categoria_material_idiomas =
            "academico";
        this.state.materialForm.area_responsable_idiomas =
            "academica";
        this.state.materialForm.stock_minimo_idiomas = 0;
        this.state.materialForm.uom_id = 1;
        this.state.materialForm.control_inventario_idiomas = true;

        this.state.materialFormError = null;
    }

    onOpenCreateMaterial() {
        this.resetMaterialForm();
        this.state.showMaterialForm = true;
    }

    onCreateMaterial() {
        this.onOpenCreateMaterial();
    }

    onEditMaterial(material) {
        this.state.editingMaterialId = material.id;

        this.state.materialForm.name =
            material.name || "";

        this.state.materialForm.categoria_material_idiomas =
            material.categoria || "academico";

        this.state.materialForm.area_responsable_idiomas =
            material.area || "academica";

        this.state.materialForm.stock_minimo_idiomas =
            Number(material.stock_minimo || 0);

        this.state.materialForm.uom_id =
            Number(material.uom_id || 1);

        this.state.materialForm.control_inventario_idiomas =
            material.control_inventario !== false;

        this.state.materialFormError = null;
        this.state.showMaterialForm = true;
    }

    onCloseMaterialForm() {
        if (this.state.savingMaterial) {
            return;
        }

        this.state.showMaterialForm = false;
        this.state.materialFormError = null;
        this.state.editingMaterialId = null;
    }

    validateMaterialForm() {
        const name = (
            this.state.materialForm.name || ""
        ).trim();

        const stockMinimum = Number(
            this.state.materialForm.stock_minimo_idiomas,
        );

        const uomId = Number(
            this.state.materialForm.uom_id,
        );

        if (!name) {
            return "El nombre del material es obligatorio.";
        }

        if (
            !this.state.materialForm
                .categoria_material_idiomas
        ) {
            return "Selecciona una categoría.";
        }

        if (
            !this.state.materialForm
                .area_responsable_idiomas
        ) {
            return "Selecciona un área responsable.";
        }

        if (
            !Number.isFinite(stockMinimum) ||
            stockMinimum < 0
        ) {
            return (
                "El stock mínimo debe ser un número " +
                "mayor o igual que cero."
            );
        }

        if (
            !Number.isInteger(uomId) ||
            uomId <= 0
        ) {
            return "Selecciona una unidad de medida válida.";
        }

        return null;
    }

    async onSaveMaterial() {
        const validationError =
            this.validateMaterialForm();

        if (validationError) {
            this.state.materialFormError =
                validationError;
            return;
        }

        this.state.savingMaterial = true;
        this.state.materialFormError = null;

        const values = {
            name: this.state.materialForm.name.trim(),

            categoria_material_idiomas:
                this.state.materialForm
                    .categoria_material_idiomas,

            area_responsable_idiomas:
                this.state.materialForm
                    .area_responsable_idiomas,

            stock_minimo_idiomas: Number(
                this.state.materialForm
                    .stock_minimo_idiomas,
            ),

            uom_id: Number(
                this.state.materialForm.uom_id,
            ),

            control_inventario_idiomas: Boolean(
                this.state.materialForm
                    .control_inventario_idiomas,
            ),

            es_material_idiomas: true,
            is_storable: true,
        };

        const wasEditing = Boolean(
            this.state.editingMaterialId,
        );

        try {
            let result;

            if (wasEditing) {
                result = await this.orm.call(
                    "idiomas.inventario.service",
                    "actualizar_material",
                    [
                        Number(
                            this.state.editingMaterialId,
                        ),
                        values,
                    ],
                );
            } else {
                result = await this.orm.call(
                    "idiomas.inventario.service",
                    "crear_material",
                    [values],
                );
            }

            this.state.showMaterialForm = false;
            this.state.editingMaterialId = null;

            const generatedCode =
                result?.default_code ||
                result?.codigo ||
                null;

            this.notification.add(
                wasEditing
                    ? "Material actualizado correctamente."
                    : generatedCode
                    ? `Material creado con código ${generatedCode}.`
                    : "Material creado correctamente.",
                {
                    title: "Inventario",
                    type: "success",
                },
            );

            await this.loadInventory();
        } catch (error) {
            console.error(
                "Error guardando material:",
                error,
            );

            this.state.materialFormError =
                error?.data?.message ||
                error?.message ||
                "No se pudo guardar el material.";

            this.notification.add(
                this.state.materialFormError,
                {
                    title: "Error de inventario",
                    type: "danger",
                },
            );
        } finally {
            this.state.savingMaterial = false;
        }
    }

    resetMovementForm() {
        this.state.movementForm.type = "entrada";
        this.state.movementForm.materialId = null;
        this.state.movementForm.materialName = "";
        this.state.movementForm.currentStock = 0;
        this.state.movementForm.quantity = 1;
        this.state.movementForm.reference = "";

        this.state.movementFormError = null;
    }

    onRegisterEntry(material) {
        this.resetMovementForm();

        this.state.movementForm.type = "entrada";
        this.state.movementForm.materialId = material.id;
        this.state.movementForm.materialName =
            material.name || "";
        this.state.movementForm.currentStock =
            Number(material.stock_actual || 0);

        this.state.showMovementForm = true;
    }

    onRegisterExit(material) {
        this.resetMovementForm();

        this.state.movementForm.type = "salida";
        this.state.movementForm.materialId = material.id;
        this.state.movementForm.materialName =
            material.name || "";
        this.state.movementForm.currentStock =
            Number(material.stock_actual || 0);

        this.state.showMovementForm = true;
    }

    onCloseMovementForm() {
        if (this.state.savingMovement) {
            return;
        }

        this.state.showMovementForm = false;
        this.state.movementFormError = null;
    }

    validateMovementForm() {
        const materialId = Number(
            this.state.movementForm.materialId,
        );

        const quantity = Number(
            this.state.movementForm.quantity,
        );

        if (
            !Number.isInteger(materialId) ||
            materialId <= 0
        ) {
            return "No se seleccionó un material válido.";
        }

        if (
            !Number.isFinite(quantity) ||
            quantity <= 0
        ) {
            return (
                "La cantidad debe ser un número " +
                "mayor que cero."
            );
        }

        if (
            this.state.movementForm.type === "salida" &&
            quantity >
                Number(
                    this.state.movementForm.currentStock ||
                    0,
                )
        ) {
            return (
                "La cantidad solicitada supera " +
                "el stock disponible."
            );
        }

        return null;
    }

    async onSaveMovement() {
        const validationError =
            this.validateMovementForm();

        if (validationError) {
            this.state.movementFormError =
                validationError;
            return;
        }

        this.state.savingMovement = true;
        this.state.movementFormError = null;

        const materialId = Number(
            this.state.movementForm.materialId,
        );

        const quantity = Number(
            this.state.movementForm.quantity,
        );

        const reference =
            (
                this.state.movementForm.reference ||
                ""
            ).trim() || null;

        const movementType =
            this.state.movementForm.type;

        const methodName =
            movementType === "entrada"
                ? "registrar_entrada"
                : "registrar_salida";

        try {
            const result = await this.orm.call(
                "idiomas.inventario.service",
                methodName,
                [
                    materialId,
                    quantity,
                    reference,
                ],
            );

            this.state.showMovementForm = false;

            const movementLabel =
                movementType === "entrada"
                    ? "Entrada"
                    : "Salida";

            const stockMessage =
                result?.stock_actual !== undefined
                    ? ` Stock actual: ${result.stock_actual}.`
                    : "";

            this.notification.add(
                `${movementLabel} registrada correctamente.${stockMessage}`,
                {
                    title: "Movimiento de inventario",
                    type: "success",
                },
            );

            await this.loadInventory();
        } catch (error) {
            console.error(
                "Error registrando movimiento:",
                error,
            );

            this.state.movementFormError =
                error?.data?.message ||
                error?.message ||
                "No se pudo registrar el movimiento.";

            this.notification.add(
                this.state.movementFormError,
                {
                    title: "Error de inventario",
                    type: "danger",
                },
            );
        } finally {
            this.state.savingMovement = false;
        }
    }

    getMovementLabel(type) {
        const labels = {
            entrada: "Entrada",
            salida: "Salida",
            otro: "Otro movimiento",
        };

        return labels[type]
            || type
            || "Movimiento";
    }

    getMovementClass(type) {
        return (
            "inventory-movement-type "
            + `inventory-movement-type--${type || "otro"}`
        );
    }

    getMovementIcon(type) {
        const icons = {
            entrada: "fa-arrow-down",
            salida: "fa-arrow-up",
            otro: "fa-exchange",
        };

        return icons[type] || "fa-exchange";
    }

    formatMovementQuantity(movement) {
        const quantity = Number(
            movement?.cantidad || 0
        );

        return Number.isInteger(quantity)
            ? quantity.toString()
            : quantity.toFixed(2);
    }

    getStockStatusLabel(status) {
        const labels = {
            normal: "Normal",
            critico: "Crítico",
            sin_stock: "Sin stock",
            sin_control: "Sin control",
        };

        return labels[status] || "Sin estado";
    }

    getStockStatusClass(status) {
        const classes = {
            normal: "inventory-status--normal",
            critico: "inventory-status--critical",
            sin_stock: "inventory-status--empty",
            sin_control: "inventory-status--uncontrolled",
        };

        return (
            classes[status] ||
            "inventory-status--uncontrolled"
        );
    }

    getCategoryLabel(category) {
        const labels = {
            academico: "Material académico",
            administrativo: "Material administrativo",
            tecnologico: "Equipo tecnológico",
            publicitario: "Material publicitario",
            limpieza: "Material de limpieza",
            otro: "Otro",
        };

        return (
            labels[category] ||
            category ||
            "Sin categoría"
        );
    }

    getAreaLabel(area) {
        const labels = {
            academica: "Área académica",
            administracion: "Administración",
            marketing: "Marketing",
            tecnologia: "Tecnología",
            servicios: "Servicios generales",
        };

        return labels[area] || area || "Sin área";
    }
}

registry
    .category("actions")
    .add(
        "idiomas_academico.inventory_dashboard",
        InventoryDashboard,
    );