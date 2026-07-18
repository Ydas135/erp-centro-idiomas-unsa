/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


export class DashboardPage extends Component {
    static template = "idiomas_academico.DashboardPage";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,

            fechaActualizacion: "",

            resumen: {
                interesados: 0,
                cursos_activos: 0,
                matriculas_confirmadas: 0,
                ingresos: 0,
                compras: 0,
                stock_critico: 0,
            },

            crm: {
                total: 0,
                nuevos: 0,
                oportunidades: 0,
                convertidos: 0,
                seguimientos_pendientes: 0,
            },

            cursos: {
                total: 0,
                activos: 0,
                proximos: 0,
                cupos_totales: 0,
                matriculados: 0,
                cupos_disponibles: 0,
            },

            matriculas: {
                total: 0,
                borradores: 0,
                pendientes_pago: 0,
                confirmadas: 0,
                canceladas: 0,
            },

            pagos: {
                total: 0,
                pendientes: 0,
                procesados: 0,
                rechazados: 0,
                ingresos: 0,
            },

            inventario: {
                materiales: 0,
                stock_total: 0,
                stock_critico: 0,
                sin_stock: 0,
            },

            compras: {
                total: 0,
                borradores: 0,
                confirmadas: 0,
                recibidas: 0,
                canceladas: 0,
                monto_total: 0,
            },

            actividadReciente: [],
        });

        onWillStart(async () => {
            await this.loadDashboard();
        });
    }

    async loadDashboard() {
        this.state.loading = true;

        try {
            const resultado = await this.orm.call(
                "idiomas.dashboard.service",
                "obtener_dashboard",
                []
            );

            this.state.fechaActualizacion =
                resultado?.fecha_actualizacion || "";

            this.state.resumen = {
                ...this.state.resumen,
                ...(resultado?.resumen || {}),
            };

            this.state.crm = {
                ...this.state.crm,
                ...(resultado?.crm || {}),
            };

            this.state.cursos = {
                ...this.state.cursos,
                ...(resultado?.cursos || {}),
            };

            this.state.matriculas = {
                ...this.state.matriculas,
                ...(resultado?.matriculas || {}),
            };

            this.state.pagos = {
                ...this.state.pagos,
                ...(resultado?.pagos || {}),
            };

            this.state.inventario = {
                ...this.state.inventario,
                ...(resultado?.inventario || {}),
            };

            this.state.compras = {
                ...this.state.compras,
                ...(resultado?.compras || {}),
            };

            this.state.actividadReciente =
                resultado?.actividad_reciente || [];

        } catch (error) {
            console.error(
                "Error al cargar el dashboard:",
                error
            );

            this.notification.add(
                this.getErrorMessage(
                    error,
                    "No se pudo cargar el dashboard general."
                ),
                {
                    type: "danger",
                    sticky: true,
                }
            );
        } finally {
            this.state.loading = false;
        }
    }

    getErrorMessage(error, fallback) {
        return (
            error?.data?.message ||
            error?.data?.arguments?.[0] ||
            error?.message ||
            fallback
        );
    }

    formatCurrency(value) {
        return new Intl.NumberFormat("es-PE", {
            style: "currency",
            currency: "PEN",
            minimumFractionDigits: 2,
        }).format(Number(value || 0));
    }

    formatNumber(value) {
        return new Intl.NumberFormat("es-PE").format(
            Number(value || 0)
        );
    }

    formatDateTime(value) {
        if (!value) {
            return "Sin actualizar";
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
            hour: "2-digit",
            minute: "2-digit",
        }).format(date);
    }

    formatActivityDate(value) {
        if (!value) {
            return "";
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
            month: "short",
            hour: "2-digit",
            minute: "2-digit",
        }).format(date);
    }

    getActivityIcon(tipo) {
        const icons = {
            matricula: "fa-graduation-cap",
            pago: "fa-money",
            compra: "fa-shopping-cart",
            crm: "fa-users",
            curso: "fa-book",
            inventario: "fa-cubes",
        };

        return icons[tipo] || "fa-bell";
    }

    getActivityClass(tipo) {
        const classes = {
            matricula: "activity-enrollment",
            pago: "activity-payment",
            compra: "activity-purchase",
            crm: "activity-crm",
            curso: "activity-course",
            inventario: "activity-stock",
        };

        return classes[tipo] || "";
    }

    getPercentage(value, total) {
        const safeValue = Number(value || 0);
        const safeTotal = Number(total || 0);

        if (safeTotal <= 0) {
            return 0;
        }

        return Math.min(
            Math.round((safeValue / safeTotal) * 100),
            100
        );
    }
}