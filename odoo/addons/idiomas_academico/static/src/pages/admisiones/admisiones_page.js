/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


const EMPTY_FORM = {
    id: null,
    contact_name: "",
    email_from: "",
    phone: "",
    idioma_interes: "ingles",
    nivel_interes: "basico",
    modalidad_interes: "presencial",
    horario_preferido: "lmv_1800_2000",
    medio_captacion: "redes_sociales",
    proxima_fecha_seguimiento: "",
    observaciones_admision: "",
};


export class AdmisionesPage extends Component {
    static template = "idiomas_academico.AdmisionesPage";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            interesados: [],
            loading: true,
            saving: false,
            showForm: false,
            formMode: "create",
            searchTerm: "",
            estadoFilter: "todos",
            form: { ...EMPTY_FORM },
        });

        onWillStart(async () => {
            await this.loadInteresados();
        });
    }

    async loadInteresados() {
        this.state.loading = true;

        try {
            this.state.interesados = await this.orm.searchRead(
                "crm.lead",
                [["active", "=", true]],
                [
                    "name",
                    "contact_name",
                    "email_from",
                    "phone",
                    "estado_admision",
                    "idioma_interes",
                    "nivel_interes",
                    "modalidad_interes",
                    "horario_preferido",
                    "medio_captacion",
                    "fecha_primer_contacto",
                    "proxima_fecha_seguimiento",
                    "observaciones_admision",
                    "estudiante_id",
                    "convertido_fecha",
                ],
                {
                    order: "create_date desc",
                }
            );
        } catch (error) {
            console.error(
                "Error al cargar interesados:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudieron cargar los interesados."
                ),
                {
                    title: "Error",
                    type: "danger",
                }
            );
        } finally {
            this.state.loading = false;
        }
    }

    get filteredInteresados() {
        const search = this.state.searchTerm
            .trim()
            .toLowerCase();

        return this.state.interesados.filter((lead) => {
            const matchesState =
                this.state.estadoFilter === "todos"
                || lead.estado_admision
                    === this.state.estadoFilter;

            const text = [
                lead.contact_name,
                lead.email_from,
                lead.phone,
                this.getSelectionLabel(
                    "idioma",
                    lead.idioma_interes
                ),
                this.getSelectionLabel(
                    "nivel",
                    lead.nivel_interes
                ),
            ]
                .filter(Boolean)
                .join(" ")
                .toLowerCase();

            return (
                matchesState
                && (!search || text.includes(search))
            );
        });
    }

    get totalInteresados() {
        return this.state.interesados.length;
    }

    get nuevosCount() {
        return this.state.interesados.filter(
            (lead) => lead.estado_admision === "nuevo"
        ).length;
    }

    get seguimientoCount() {
        return this.state.interesados.filter(
            (lead) =>
                lead.estado_admision === "seguimiento"
        ).length;
    }

    get convertidosCount() {
        return this.state.interesados.filter(
            (lead) =>
                lead.estado_admision === "convertido"
        ).length;
    }

    getToday() {
        const today = new Date();

        const year = today.getFullYear();
        const month = String(
            today.getMonth() + 1
        ).padStart(2, "0");

        const day = String(
            today.getDate()
        ).padStart(2, "0");

        return `${year}-${month}-${day}`;
    }

    getSelectionLabel(field, value) {
        const labels = {
            estado: {
                nuevo: "Nuevo",
                contactado: "Contactado",
                seguimiento: "En seguimiento",
                convertido: "Convertido",
                perdido: "Perdido",
            },
            idioma: {
                ingles: "Inglés",
                frances: "Francés",
                portugues: "Portugués",
                italiano: "Italiano",
                aleman: "Alemán",
                quechua: "Quechua",
            },
            nivel: {
                basico: "Básico",
                intermedio: "Intermedio",
                avanzado: "Avanzado",
                conversacion: "Conversación",
                preparacion:
                    "Preparación internacional",
            },
            modalidad: {
                presencial: "Presencial",
                virtual: "Virtual",
                hibrida: "Híbrida",
            },
            horario: {
                lmv_0800_1000:
                    "Lun., mié. y vie. — 08:00 a 10:00",
                lmv_1800_2000:
                    "Lun., mié. y vie. — 18:00 a 20:00",
                mj_0800_1100:
                    "Mar. y jue. — 08:00 a 11:00",
                mj_1800_2100:
                    "Mar. y jue. — 18:00 a 21:00",
                sab_0800_1200:
                    "Sábados — 08:00 a 12:00",
                sab_1400_1800:
                    "Sábados — 14:00 a 18:00",
            },
            captacion: {
                redes_sociales: "Redes sociales",
                pagina_web: "Página web",
                referido: "Recomendación",
                evento: "Evento o feria",
                presencial: "Visita presencial",
                telefono: "Llamada telefónica",
                otro: "Otro",
            },
        };

        return labels[field]?.[value] || value || "—";
    }

    getStatusClass(estado) {
        return `ia-status ia-status--${estado}`;
    }

    getStudentName(value) {
        if (Array.isArray(value) && value.length >= 2) {
            return value[1];
        }

        return "—";
    }

    openCreateForm() {
        this.state.formMode = "create";
        this.state.form = { ...EMPTY_FORM };
        this.state.showForm = true;
    }

    openEditForm(lead) {
        this.state.formMode = "edit";

        this.state.form = {
            id: lead.id,
            contact_name: lead.contact_name || "",
            email_from: lead.email_from || "",
            phone: lead.phone || "",
            idioma_interes:
                lead.idioma_interes || "ingles",
            nivel_interes:
                lead.nivel_interes || "basico",
            modalidad_interes:
                lead.modalidad_interes || "presencial",
            horario_preferido:
                lead.horario_preferido
                || "lmv_1800_2000",
            medio_captacion:
                lead.medio_captacion
                || "redes_sociales",
            proxima_fecha_seguimiento:
                lead.proxima_fecha_seguimiento || "",
            observaciones_admision:
                lead.observaciones_admision || "",
        };

        this.state.showForm = true;
    }

    closeForm() {
        if (!this.state.saving) {
            this.state.showForm = false;
        }
    }

    updateFormField(field, event) {
        this.state.form[field] = event.target.value;
    }

    validateForm() {
        const form = this.state.form;

        if (!form.contact_name.trim()) {
            return "Debe ingresar el nombre del interesado.";
        }

        if (
            !form.email_from.trim()
            && !form.phone.trim()
        ) {
            return (
                "Debe registrar un correo electrónico "
                + "o un número telefónico."
            );
        }

        if (
            form.email_from
            && !this.isValidEmail(form.email_from)
        ) {
            return "El correo electrónico no es válido.";
        }

        if (
            form.proxima_fecha_seguimiento
            && form.proxima_fecha_seguimiento
                < this.getToday()
        ) {
            return (
                "La fecha de seguimiento no puede "
                + "ser anterior a hoy."
            );
        }

        return null;
    }

    isValidEmail(email) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(
            email.trim()
        );
    }

    prepareValues() {
        const form = this.state.form;

        const contactName = form.contact_name.trim();

        return {
            name: `Interés en ${
                this.getSelectionLabel(
                    "idioma",
                    form.idioma_interes
                )
            } ${
                this.getSelectionLabel(
                    "nivel",
                    form.nivel_interes
                )
            }`,
            contact_name: contactName,
            email_from:
                form.email_from.trim() || false,
            phone: form.phone.trim() || false,
            idioma_interes: form.idioma_interes,
            nivel_interes: form.nivel_interes,
            modalidad_interes:
                form.modalidad_interes,
            horario_preferido:
                form.horario_preferido,
            medio_captacion:
                form.medio_captacion,
            proxima_fecha_seguimiento:
                form.proxima_fecha_seguimiento
                || false,
            observaciones_admision:
                form.observaciones_admision.trim()
                || false,
        };
    }

    async saveInteresado() {
        const errorMessage = this.validateForm();

        if (errorMessage) {
            this.notification.add(
                errorMessage,
                {
                    title: "Datos inválidos",
                    type: "warning",
                }
            );

            return;
        }

        this.state.saving = true;

        try {
            const values = this.prepareValues();

            if (this.state.formMode === "create") {
                await this.orm.create(
                    "crm.lead",
                    [values]
                );

                this.notification.add(
                    "El interesado fue registrado correctamente.",
                    {
                        title: "Interesado creado",
                        type: "success",
                    }
                );
            } else {
                await this.orm.write(
                    "crm.lead",
                    [this.state.form.id],
                    values
                );

                this.notification.add(
                    "Los datos del interesado fueron actualizados.",
                    {
                        title: "Cambios guardados",
                        type: "success",
                    }
                );
            }

            this.state.showForm = false;
            await this.loadInteresados();
        } catch (error) {
            console.error(
                "Error al guardar interesado:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo guardar el interesado."
                ),
                {
                    title: "Error",
                    type: "danger",
                }
            );
        } finally {
            this.state.saving = false;
        }
    }

    async executeAction(
        lead,
        method,
        successMessage
    ) {
        try {
            await this.orm.call(
                "crm.lead",
                method,
                [[lead.id]]
            );

            this.notification.add(
                successMessage,
                {
                    title: "Admisión actualizada",
                    type: "success",
                }
            );

            await this.loadInteresados();
        } catch (error) {
            console.error(
                `Error ejecutando ${method}:`,
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo completar la operación."
                ),
                {
                    title: "Operación rechazada",
                    type: "danger",
                }
            );
        }
    }

    markContacted(lead) {
        return this.executeAction(
            lead,
            "action_marcar_contactado",
            "El interesado fue marcado como contactado."
        );
    }

    startFollowUp(lead) {
        if (!lead.proxima_fecha_seguimiento) {
            this.notification.add(
                "Primero edita el interesado y asigna "
                + "una fecha de seguimiento.",
                {
                    title: "Fecha requerida",
                    type: "warning",
                }
            );

            return;
        }

        return this.executeAction(
            lead,
            "action_iniciar_seguimiento",
            "El interesado pasó a seguimiento."
        );
    }

    async convertStudent(lead) {
        const confirmed = window.confirm(
            `¿Convertir a "${lead.contact_name}" `
            + "en estudiante?"
        );

        if (!confirmed) {
            return;
        }

        return this.executeAction(
            lead,
            "action_convertir_estudiante",
            "El interesado fue convertido en estudiante."
        );
    }

    async markLost(lead) {
        const confirmed = window.confirm(
            `¿Marcar a "${lead.contact_name}" `
            + "como interesado perdido?"
        );

        if (!confirmed) {
            return;
        }

        return this.executeAction(
            lead,
            "action_marcar_perdido_admision",
            "El interesado fue marcado como perdido."
        );
    }

    reactivateLead(lead) {
        return this.executeAction(
            lead,
            "action_reactivar_admision",
            "El interesado fue reactivado."
        );
    }

    extractErrorMessage(error, fallback) {
        return (
            error?.data?.arguments?.[0]
            || error?.data?.message
            || error?.cause?.data?.arguments?.[0]
            || error?.cause?.data?.message
            || error?.message
            || fallback
        );
    }
}