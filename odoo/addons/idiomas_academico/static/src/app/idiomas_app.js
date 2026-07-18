/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { CursosPage } from "../pages/cursos/cursos_page";
import { AdmisionesPage} from "../pages/admisiones/admisiones_page"
import { MatriculasPage} from "../pages/matriculas/matriculas_page"
import { OperacionesPage } from "../pages/operaciones/operaciones_page";
import { InventoryDashboard } from "../pages/inventario/inventory_dashboard";
import { ComprasPage } from "../pages/compras/compras_page";
import { DashboardPage } from "../pages/dashboard/dashboard_page";
import { GerenciaPage } from "../pages/gerencia/gerencia_page";

export class IdiomasApp extends Component {
    static template = "idiomas_academico.IdiomasApp";
    static components = {
        CursosPage,
        AdmisionesPage,
        MatriculasPage,
        OperacionesPage,
        InventoryDashboard,
        ComprasPage,
        DashboardPage,
        GerenciaPage,
    };
    static props = {
        '*': true,
    };

    setup() {
        this.pages = [
            {
                key: "dashboard",
                label: "Dashboard",
                icon: "📊",
                description: "Resumen general del centro de idiomas",
            },
            {
                key: "admisiones",
                label: "Admisiones",
                icon: "👥",
                description: "Captación y seguimiento de interesados",
            },
            {
                key: "cursos",
                label: "Cursos",
                icon: "📚",
                description: "Catálogo y planificación académica",
            },
            {
                key: "matriculas",
                label: "Matrículas",
                icon: "📝",
                description: "Inscripción y control de estudiantes",
            },
            {
                key: "compras",
                label: "Compras",
                icon: "🛒",
                description: "Adquisición de materiales y suministros",
            },
            {
                key: "inventario",
                label: "Inventario",
                icon: "📦",
                description: "Control de existencias y movimientos",
            },
            {
                key: "operaciones",
                label: "Operaciones",
                icon: "⚙️",
                description: "Ejecución y seguimiento académico",
            },
            {
                key: "gerencia",
                label: "Gerencia",
                icon: "📈",
                description: "Indicadores y análisis empresarial",
            },
        ];

        this.state = useState({
            currentPage: "dashboard",
            sidebarCollapsed: false,
        });
    }

    navigate(pageKey) {
        const pageExists = this.pages.some((page) => page.key === pageKey);

        if (!pageExists) {
            console.warn(`Página no reconocida: ${pageKey}`);
            return;
        }

        this.state.currentPage = pageKey;
    }

    toggleSidebar() {
        this.state.sidebarCollapsed = !this.state.sidebarCollapsed;
    }

    get currentPage() {
        return (
            this.pages.find(
                (page) => page.key === this.state.currentPage
            ) ?? this.pages[0]
        );
    }
}


/**
 * Registro de la acción cliente.
 *
 * La clave debe coincidir con el campo <field name="tag">
 * definido en views/app_action.xml.
 */
registry
    .category("actions")
    .add("idiomas_academico.app", IdiomasApp);