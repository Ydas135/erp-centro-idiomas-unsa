/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


export class ComprasPage extends Component {
    static template = "idiomas_academico.ComprasPage";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            saving: false,

            compras: [],
            comprasFiltradas: [],
            proveedores: [],
            materiales: [],

            busqueda: "",
            filtroEstado: "todos",

            resumen: {
                total_compras: 0,
                compras_borrador: 0,
                compras_confirmadas: 0,
                compras_recibidas: 0,
                monto_total: 0,
            },

            mostrarModalProveedor: false,
            mostrarModalCompra: false,
            mostrarDetalleCompra: false,

            compraSeleccionada: null,

            proveedorForm: this.getEmptyProveedorForm(),
            compraForm: this.getEmptyCompraForm(),
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        this.state.loading = true;

        try {
            const [
                compras,
                proveedores,
                materiales,
                resumen,
            ] = await Promise.all([
                this.orm.call(
                    "idiomas.compras.service",
                    "listar_compras",
                    []
                ),
                this.orm.call(
                    "idiomas.compras.service",
                    "listar_proveedores",
                    []
                ),
                this.orm.call(
                    "idiomas.compras.service",
                    "listar_materiales_compra",
                    []
                ),
                this.orm.call(
                    "idiomas.compras.service",
                    "obtener_resumen",
                    []
                ),
            ]);

            this.state.compras = compras || [];
            this.state.proveedores = proveedores || [];
            this.state.materiales = materiales || [];

            this.state.resumen = {
                total_compras:
                    resumen?.total_compras ??
                    this.state.compras.length,

                compras_borrador:
                    resumen?.compras_borrador ??
                    resumen?.borradores ??
                    0,

                compras_confirmadas:
                    resumen?.compras_confirmadas ??
                    resumen?.confirmadas ??
                    0,

                compras_recibidas:
                    resumen?.compras_recibidas ??
                    resumen?.recibidas ??
                    0,

                monto_total:
                    resumen?.monto_total ??
                    resumen?.total_comprado ??
                    0,
            };

            this.applyFilters();
        } catch (error) {
            console.error("Error al cargar Compras:", error);

            this.showError(
                this.getErrorMessage(
                    error,
                    "No se pudo cargar el módulo de compras."
                )
            );
        } finally {
            this.state.loading = false;
        }
    }

    getEmptyProveedorForm() {
        return {
            nombre: "",
            ruc: "",
            email: "",
            telefono: "",
        };
    }

    getEmptyCompraForm() {
        return {
            proveedor_id: "",
            referencia: "",
            lineas: [],
            nuevaLinea: {
                product_id: "",
                cantidad: 1,
                precio_unitario: 0,
            },
        };
    }

    onSearchInput(event) {
        this.state.busqueda = event.target.value || "";
        this.applyFilters();
    }

    onStateFilterChange(event) {
        this.state.filtroEstado = event.target.value || "todos";
        this.applyFilters();
    }

    applyFilters() {
        const texto = this.state.busqueda
            .trim()
            .toLowerCase();

        const estado = this.state.filtroEstado;

        this.state.comprasFiltradas =
            this.state.compras.filter((compra) => {
                const contenido = [
                    compra.name,
                    compra.numero,
                    compra.proveedor,
                    compra.proveedor_nombre,
                    compra.referencia,
                    compra.partner_ref,
                    compra.estado,
                    compra.state,
                ]
                    .filter(Boolean)
                    .join(" ")
                    .toLowerCase();

                const coincideTexto =
                    !texto || contenido.includes(texto);

                const estadoCompra =
                    compra.state ||
                    compra.estado_codigo ||
                    "";

                const coincideEstado =
                    estado === "todos" ||
                    estadoCompra === estado;

                return coincideTexto && coincideEstado;
            });
    }

    openProveedorModal() {
        this.state.proveedorForm =
            this.getEmptyProveedorForm();

        this.state.mostrarModalProveedor = true;
    }

    closeProveedorModal() {
        if (this.state.saving) {
            return;
        }

        this.state.mostrarModalProveedor = false;
        this.state.proveedorForm =
            this.getEmptyProveedorForm();
    }

    validateProveedor() {
        const form = this.state.proveedorForm;

        if (!form.nombre.trim()) {
            this.showWarning(
                "El nombre del proveedor es obligatorio."
            );
            return false;
        }

        if (
            form.email &&
            !form.email.includes("@")
        ) {
            this.showWarning(
                "Ingresa un correo electrónico válido."
            );
            return false;
        }

        return true;
    }

    async saveProveedor() {
        const nombre = String(
            this.state.proveedorForm.nombre || ""
        ).trim();

        const ruc = String(
            this.state.proveedorForm.ruc || ""
        ).trim();

        const email = String(
            this.state.proveedorForm.email || ""
        ).trim();

        const telefono = String(
            this.state.proveedorForm.telefono || ""
        ).trim();

        if (!nombre) {
            this.showWarning(
                "El nombre del proveedor es obligatorio."
            );
            return;
        }

        if (email && !email.includes("@")) {
            this.showWarning(
                "Ingresa un correo electrónico válido."
            );
            return;
        }

        this.state.saving = true;

        try {
            const proveedor = await this.orm.call(
                "idiomas.compras.service",
                "crear_proveedor",
                [
                    {
                        // Nombres que espera res.partner/Odoo
                        name: nombre,
                        vat: ruc,
                        email: email,
                        phone: telefono,
                    },
                ]
            );

            this.showSuccess(
                `Proveedor ${
                    proveedor?.name ||
                    proveedor?.nombre ||
                    nombre
                } registrado correctamente.`
            );

            this.state.mostrarModalProveedor = false;

            this.state.proveedorForm =
                this.getEmptyProveedorForm();

            await this.loadData();

        } catch (error) {
            console.error(
                "Error completo al registrar proveedor:",
                error
            );

            this.showError(
                this.getErrorMessage(
                    error,
                    "No se pudo registrar el proveedor."
                )
            );
        } finally {
            this.state.saving = false;
        }
    }

    openCompraModal() {
        if (!this.state.proveedores.length) {
            this.showWarning(
                "Primero debes registrar un proveedor."
            );
            return;
        }

        if (!this.state.materiales.length) {
            this.showWarning(
                "No existen materiales disponibles para comprar."
            );
            return;
        }

        this.state.compraForm =
            this.getEmptyCompraForm();

        this.state.mostrarModalCompra = true;
    }

    closeCompraModal() {
        if (this.state.saving) {
            return;
        }

        this.state.mostrarModalCompra = false;
        this.state.compraForm =
            this.getEmptyCompraForm();
    }

    addPurchaseLine() {
        const nuevaLinea =
            this.state.compraForm.nuevaLinea;

        const productId = Number(
            nuevaLinea.product_id
        );

        const cantidad = Number(
            nuevaLinea.cantidad
        );

        const precioUnitario = Number(
            nuevaLinea.precio_unitario
        );

        if (!productId) {
            this.showWarning(
                "Selecciona un material."
            );
            return;
        }

        if (
            !Number.isFinite(cantidad) ||
            cantidad <= 0
        ) {
            this.showWarning(
                "La cantidad debe ser mayor que cero."
            );
            return;
        }

        if (
            !Number.isFinite(precioUnitario) ||
            precioUnitario < 0
        ) {
            this.showWarning(
                "El precio unitario no puede ser negativo."
            );
            return;
        }

        const repetido =
            this.state.compraForm.lineas.some(
                (linea) =>
                    Number(linea.product_id) === productId
            );

        if (repetido) {
            this.showWarning(
                "El material ya fue agregado a la compra."
            );
            return;
        }

        const material =
            this.state.materiales.find(
                (item) =>
                    Number(item.product_id) === productId ||
                    Number(item.id) === productId
            );

        this.state.compraForm.lineas.push({
            product_id: productId,

            nombre:
                material?.nombre ||
                material?.name ||
                material?.display_name ||
                "Material",

            cantidad,
            precio_unitario: precioUnitario,

            subtotal:
                cantidad * precioUnitario,
        });

        this.state.compraForm.nuevaLinea = {
            product_id: "",
            cantidad: 1,
            precio_unitario: 0,
        };
    }

    removePurchaseLine(index) {
        this.state.compraForm.lineas.splice(
            index,
            1
        );
    }

    validateCompra() {
        const form = this.state.compraForm;

        if (!Number(form.proveedor_id)) {
            this.showWarning(
                "Selecciona un proveedor."
            );
            return false;
        }

        if (!form.lineas.length) {
            this.showWarning(
                "Agrega al menos un material a la compra."
            );
            return false;
        }

        return true;
    }

    async saveCompra() {
        if (!this.validateCompra()) {
            return;
        }

        this.state.saving = true;

        try {
            const resultado = await this.orm.call(
                "idiomas.compras.service",
                "crear_compra",
                [
                    {
                        proveedor_id: Number(
                            this.state.compraForm.proveedor_id
                        ),

                        referencia:
                            this.state.compraForm.referencia.trim(),

                        lineas:
                            this.state.compraForm.lineas.map(
                                (linea) => ({
                                    product_id: Number(
                                        linea.product_id
                                    ),

                                    cantidad: Number(
                                        linea.cantidad
                                    ),

                                    precio_unitario: Number(
                                        linea.precio_unitario
                                    ),
                                })
                            ),
                    },
                ]
            );

            this.showSuccess(
                `Compra ${
                    resultado?.name || ""
                } creada correctamente.`
            );

            this.state.mostrarModalCompra = false;
            this.state.compraForm =
                this.getEmptyCompraForm();

            await this.loadData();
        } catch (error) {
            console.error(
                "Error al crear compra:",
                error
            );

            this.showError(
                this.getErrorMessage(
                    error,
                    "No se pudo crear la compra."
                )
            );
        } finally {
            this.state.saving = false;
        }
    }

    async confirmCompra(compra) {
        if (
            !window.confirm(
                `¿Confirmar la compra ${
                    compra.name || compra.numero || ""
                }?`
            )
        ) {
            return;
        }

        this.state.saving = true;

        try {
            await this.orm.call(
                "idiomas.compras.service",
                "confirmar_compra",
                [compra.id]
            );

            this.showSuccess(
                "Compra confirmada correctamente."
            );

            await this.loadData();
        } catch (error) {
            console.error(
                "Error al confirmar compra:",
                error
            );

            this.showError(
                this.getErrorMessage(
                    error,
                    "No se pudo confirmar la compra."
                )
            );
        } finally {
            this.state.saving = false;
        }
    }

    async receiveCompra(compra) {
        if (
            !window.confirm(
                `¿Registrar la recepción de ${
                    compra.name || compra.numero || ""
                }? El inventario será actualizado.`
            )
        ) {
            return;
        }

        this.state.saving = true;

        try {
            await this.orm.call(
                "idiomas.compras.service",
                "recibir_compra",
                [compra.id]
            );

            this.showSuccess(
                "Compra recibida e inventario actualizado."
            );

            await this.loadData();
        } catch (error) {
            console.error(
                "Error al recibir compra:",
                error
            );

            this.showError(
                this.getErrorMessage(
                    error,
                    "No se pudo registrar la recepción."
                )
            );
        } finally {
            this.state.saving = false;
        }
    }

    async cancelCompra(compra) {
        if (
            !window.confirm(
                `¿Cancelar la compra ${
                    compra.name || compra.numero || ""
                }?`
            )
        ) {
            return;
        }

        this.state.saving = true;

        try {
            await this.orm.call(
                "idiomas.compras.service",
                "cancelar_compra",
                [compra.id]
            );

            this.showSuccess(
                "Compra cancelada correctamente."
            );

            await this.loadData();
        } catch (error) {
            console.error(
                "Error al cancelar compra:",
                error
            );

            this.showError(
                this.getErrorMessage(
                    error,
                    "No se pudo cancelar la compra."
                )
            );
        } finally {
            this.state.saving = false;
        }
    }

    openDetail(compra) {
        this.state.compraSeleccionada = compra;
        this.state.mostrarDetalleCompra = true;
    }

    closeDetail() {
        this.state.compraSeleccionada = null;
        this.state.mostrarDetalleCompra = false;
    }

    getCompraState(compra) {
        return (
            compra.state ||
            compra.estado_codigo ||
            ""
        );
    }

    canConfirm(compra) {
        return this.getCompraState(compra) === "draft";
    }

    canReceive(compra) {
        return [
            "purchase",
            "confirmed",
            "to_receive",
        ].includes(this.getCompraState(compra));
    }

    canCancel(compra) {
        return [
            "draft",
            "sent",
            "purchase",
        ].includes(this.getCompraState(compra));
    }

    getStateLabel(compra) {
        if (compra.estado) {
            return compra.estado;
        }

        const labels = {
            draft: "Borrador",
            sent: "Solicitud enviada",
            to_approve: "Por aprobar",
            purchase: "Confirmada",
            confirmed: "Confirmada",
            to_receive: "Por recibir",
            done: "Recibida",
            received: "Recibida",
            cancel: "Cancelada",
        };

        return (
            labels[this.getCompraState(compra)] ||
            this.getCompraState(compra) ||
            "Sin estado"
        );
    }

    getStateClass(compra) {
        const state = this.getCompraState(compra);

        if (state === "draft") {
            return "is-draft";
        }

        if (
            state === "purchase" ||
            state === "confirmed" ||
            state === "to_receive"
        ) {
            return "is-confirmed";
        }

        if (
            state === "done" ||
            state === "received"
        ) {
            return "is-done";
        }

        if (state === "cancel") {
            return "is-cancelled";
        }

        return "";
    }

    getPurchaseTotal() {
        return this.state.compraForm.lineas.reduce(
            (total, linea) =>
                total +
                Number(linea.cantidad || 0) *
                    Number(linea.precio_unitario || 0),
            0
        );
    }

    formatCurrency(value) {
        return new Intl.NumberFormat("es-PE", {
            style: "currency",
            currency: "PEN",
            minimumFractionDigits: 2,
        }).format(Number(value || 0));
    }

    formatDate(value) {
        if (!value) {
            return "-";
        }

        const normalized = String(value).includes("T")
            ? value
            : String(value).replace(" ", "T");

        const date = new Date(normalized);

        if (Number.isNaN(date.getTime())) {
            return value;
        }

        return new Intl.DateTimeFormat("es-PE", {
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
        }).format(date);
    }

    getErrorMessage(error, fallback) {
        return (
            error?.data?.message ||
            error?.data?.arguments?.[0] ||
            error?.message ||
            fallback
        );
    }

    showSuccess(message) {
        this.notification.add(message, {
            type: "success",
        });
    }

    showWarning(message) {
        this.notification.add(message, {
            type: "warning",
        });
    }

    showError(message) {
        this.notification.add(message, {
            type: "danger",
            sticky: true,
        });
    }
}