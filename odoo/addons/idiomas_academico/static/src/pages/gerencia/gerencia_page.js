/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


export class GerenciaPage extends Component {
    static template = "idiomas_academico.GerenciaPage";

    static props = {
        onNavigate: {
            type: Function,
            optional: true,
        },
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            periodo: "mes",
            fechaActualizacion: "",

            rango: {
                inicio: "",
                fin: "",
            },

            indicadores: {
                ingresos: 0,
                compras: 0,
                balance: 0,
                margen: 0,
                matriculas: 0,
                conversion: 0,
            },

            ingresos: {
                cantidad: 0,
                total: 0,
                pendiente: 0,
                rechazado: 0,
            },

            compras: {
                cantidad: 0,
                total: 0,
                borradores: 0,
                confirmadas: 0,
                recibidas: 0,
            },

            matriculas: {
                total: 0,
                confirmadas: 0,
                pendientes: 0,
                canceladas: 0,
            },

            crm: {
                interesados: 0,
                oportunidades: 0,
                convertidos: 0,
                conversion: 0,
            },

            inventario: {
                materiales: 0,
                stock_total: 0,
                stock_critico: 0,
                sin_stock: 0,
            },

            alertas: [],
        });

        onWillStart(async () => {
            await this.loadReporte();
        });
    }

    async loadReporte() {
        this.state.loading = true;

        try {
            const resultado = await this.orm.call(
                "idiomas.gerencia.service",
                "obtener_reporte",
                [this.state.periodo]
            );

            this.state.fechaActualizacion =
                resultado?.fecha_actualizacion || "";

            this.state.rango = {
                ...this.state.rango,
                ...(resultado?.rango || {}),
            };

            this.state.indicadores = {
                ...this.state.indicadores,
                ...(resultado?.indicadores || {}),
            };

            this.state.ingresos = {
                ...this.state.ingresos,
                ...(resultado?.ingresos || {}),
            };

            this.state.compras = {
                ...this.state.compras,
                ...(resultado?.compras || {}),
            };

            this.state.matriculas = {
                ...this.state.matriculas,
                ...(resultado?.matriculas || {}),
            };

            this.state.crm = {
                ...this.state.crm,
                ...(resultado?.crm || {}),
            };

            this.state.inventario = {
                ...this.state.inventario,
                ...(resultado?.inventario || {}),
            };

            this.state.alertas = resultado?.alertas || [];

        } catch (error) {
            console.error(
                "Error al cargar reporte gerencial:",
                error
            );

            this.notification.add(
                this.getErrorMessage(
                    error,
                    "No se pudo cargar el reporte gerencial."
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

    async changePeriodo(event) {
        this.state.periodo = event.target.value;
        await this.loadReporte();
    }

    navigateTo(moduleKey) {
        if (
            this.props.onNavigate &&
            typeof this.props.onNavigate === "function"
        ) {
            this.props.onNavigate(moduleKey);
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

    formatPercentage(value) {
        return `${Number(value || 0).toFixed(2)}%`;
    }

    formatDate(value) {
        if (!value) {
            return "Sin fecha";
        }

        const date = new Date(`${value}T00:00:00`);

        if (Number.isNaN(date.getTime())) {
            return value;
        }

        return new Intl.DateTimeFormat("es-PE", {
            day: "2-digit",
            month: "short",
            year: "numeric",
        }).format(date);
    }

    formatDateTime(value) {
        if (!value) {
            return "Sin actualizar";
        }

        const date = new Date(value);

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

    getPeriodoLabel() {
        const labels = {
            mes: "Mes actual",
            trimestre: "Trimestre actual",
            anio: "Año actual",
        };

        return labels[this.state.periodo] || "Periodo";
    }

    getBalanceClass() {
        const balance = Number(
            this.state.indicadores.balance || 0
        );

        if (balance > 0) {
            return "management-kpi--positive";
        }

        if (balance < 0) {
            return "management-kpi--negative";
        }

        return "management-kpi--neutral";
    }

    getAlertIcon(tipo) {
        const icons = {
            success: "fa-check-circle",
            info: "fa-info-circle",
            warning: "fa-exclamation-triangle",
            danger: "fa-times-circle",
        };

        return icons[tipo] || "fa-bell";
    }

    getAlertClass(tipo) {
        return `management-alert--${tipo || "info"}`;
    }

    getProgress(value, total) {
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