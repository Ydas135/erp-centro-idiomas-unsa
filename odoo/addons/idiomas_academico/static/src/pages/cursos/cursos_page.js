/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


const EMPTY_FORM = {
    id: null,
    idioma: "ingles",
    nivel: "basico",
    modalidad: "presencial",
    horario: "lmv_1800_2000",
    fecha_inicio: "",
    duracion_semanas: 8,
    capacidad_maxima: 20,
    precio: 350,
    docente_id: false,
    descripcion: "",
};


export class CursosPage extends Component {
    static template = "idiomas_academico.CursosPage";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            cursos: [],
            docentes: [],
            loading: true,
            saving: false,
            showForm: false,
            formMode: "create",
            searchTerm: "",
            estadoFilter: "todos",
            form: { ...EMPTY_FORM },
        });

        onWillStart(async () => {
            await this.loadCursos();
            await this.loadDocentes();
        });
    }

    async loadCursos() {
        this.state.loading = true;

        try {
            this.state.cursos = await this.orm.searchRead(
                "idiomas.curso",
                [["activo", "=", true]],
                [
                    "codigo",
                    "nombre",
                    "idioma",
                    "nivel",
                    "modalidad",
                    "horario",
                    "fecha_inicio",
                    "fecha_fin",
                    "duracion_semanas",
                    "capacidad_maxima",
                    "cantidad_matriculados",
                    "cupos_disponibles",
                    "precio",
                    "docente_id",
                    "estado",
                    "descripcion",
                ],
                {
                    order: "fecha_inicio desc, codigo desc",
                }
            );
        } catch (error) {
            console.error("Error al cargar cursos:", error);

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudieron cargar los cursos."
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

    async loadDocentes() {
        try {
            this.state.docentes = await this.orm.searchRead(
                "hr.employee",
                [["active", "=", true]],
                ["name", "job_title"],
                {
                    order: "name asc",
                }
            );
        } catch (error) {
            console.error("Error al cargar docentes:", error);

            this.notification.add(
                "No se pudieron cargar los docentes.",
                {
                    title: "Advertencia",
                    type: "warning",
                }
            );
        }
    }

    get filteredCursos() {
        const search = this.state.searchTerm
            .trim()
            .toLowerCase();

        return this.state.cursos.filter((curso) => {
            const matchesState =
                this.state.estadoFilter === "todos"
                || curso.estado === this.state.estadoFilter;

            const text = [
                curso.codigo,
                curso.nombre,
                this.getDocenteName(curso.docente_id),
                this.getSelectionLabel("horario", curso.horario),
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

    get totalCursos() {
        return this.state.cursos.length;
    }

    get cursosAbiertos() {
        return this.state.cursos.filter(
            (curso) => curso.estado === "abierto"
        ).length;
    }

    get cursosEjecucion() {
        return this.state.cursos.filter(
            (curso) => curso.estado === "ejecucion"
        ).length;
    }

    get cuposTotalesDisponibles() {
        return this.state.cursos
            .filter((curso) =>
                ["abierto", "completo"].includes(curso.estado)
            )
            .reduce(
                (total, curso) =>
                    total + Number(curso.cupos_disponibles || 0),
                0
            );
    }

    getDocenteName(value) {
        if (Array.isArray(value) && value.length >= 2) {
            return value[1];
        }

        return "Sin asignar";
    }

    formatPrice(value) {
        return Number(value || 0).toFixed(2);
    }

    getSelectionLabel(field, value) {
        const labels = {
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
                preparacion: "Preparación internacional",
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
            estado: {
                borrador: "Borrador",
                abierto: "Inscripciones abiertas",
                completo: "Cupo completo",
                ejecucion: "En ejecución",
                finalizado: "Finalizado",
                cancelado: "Cancelado",
            },
        };

        return labels[field]?.[value] || value || "—";
    }

    getStatusClass(estado) {
        return `ia-status ia-status--${estado}`;
    }

    openCreateForm() {
        this.state.formMode = "create";
        this.state.form = { ...EMPTY_FORM };
        this.state.showForm = true;
    }

    openEditForm(curso) {
        this.state.formMode = "edit";

        this.state.form = {
            id: curso.id,
            idioma: curso.idioma || "ingles",
            nivel: curso.nivel || "basico",
            modalidad: curso.modalidad || "presencial",
            horario: curso.horario || "lmv_1800_2000",
            fecha_inicio: curso.fecha_inicio || "",
            duracion_semanas: Number(
                curso.duracion_semanas || 8
            ),
            capacidad_maxima: Number(
                curso.capacidad_maxima || 20
            ),
            precio: Number(curso.precio || 350),
            docente_id: Array.isArray(curso.docente_id)
                ? curso.docente_id[0]
                : false,
            descripcion: curso.descripcion || "",
        };

        this.state.showForm = true;
    }

    closeForm() {
        if (!this.state.saving) {
            this.state.showForm = false;
        }
    }

    updateFormField(field, event) {
        let value = event.target.value;

        if (
            [
                "duracion_semanas",
                "capacidad_maxima",
            ].includes(field)
        ) {
            value = Number.parseInt(value, 10);
            value = Number.isNaN(value) ? 0 : value;
        }

        if (field === "precio") {
            value = Number.parseFloat(value);
            value = Number.isNaN(value) ? 0 : value;
        }

        if (field === "docente_id") {
            value = value
                ? Number.parseInt(value, 10)
                : false;
        }

        this.state.form[field] = value;
    }

    validateForm() {
        const form = this.state.form;

        if (!form.fecha_inicio) {
            return "Debe seleccionar la fecha de inicio.";
        }

        if (form.fecha_inicio < this.getToday()) {
            return "La fecha de inicio no puede ser anterior a hoy.";
        }

        if (
            form.duracion_semanas < 1
            || form.duracion_semanas > 52
        ) {
            return "La duración debe estar entre 1 y 52 semanas.";
        }

        if (
            form.capacidad_maxima < 1
            || form.capacidad_maxima > 100
        ) {
            return "La capacidad debe estar entre 1 y 100.";
        }

        if (form.precio <= 0) {
            return "El precio debe ser mayor que cero.";
        }

        return null;
    }

    prepareValues() {
        const form = this.state.form;

        return {
            idioma: form.idioma,
            nivel: form.nivel,
            modalidad: form.modalidad,
            horario: form.horario,
            fecha_inicio: form.fecha_inicio,
            duracion_semanas: form.duracion_semanas,
            capacidad_maxima: form.capacidad_maxima,
            precio: form.precio,
            docente_id: form.docente_id || false,
            descripcion:
                form.descripcion?.trim() || false,
        };
    }

    async saveCurso() {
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
                    "idiomas.curso",
                    [values]
                );

                this.notification.add(
                    "El curso fue registrado correctamente.",
                    {
                        title: "Curso creado",
                        type: "success",
                    }
                );
            } else {
                await this.orm.write(
                    "idiomas.curso",
                    [this.state.form.id],
                    values
                );

                this.notification.add(
                    "Los cambios fueron guardados.",
                    {
                        title: "Curso actualizado",
                        type: "success",
                    }
                );
            }

            this.state.showForm = false;
            await this.loadCursos();
        } catch (error) {
            console.error("Error al guardar curso:", error);

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo guardar el curso."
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

    async executeStateAction(
        curso,
        method,
        successMessage
    ) {
        try {
            await this.orm.call(
                "idiomas.curso",
                method,
                [[curso.id]]
            );

            this.notification.add(
                successMessage,
                {
                    title: "Estado actualizado",
                    type: "success",
                }
            );

            await this.loadCursos();
        } catch (error) {
            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo cambiar el estado."
                ),
                {
                    title: "Operación rechazada",
                    type: "danger",
                }
            );
        }
    }

    openEnrollment(curso) {
        return this.executeStateAction(
            curso,
            "action_abrir_inscripciones",
            "Las inscripciones fueron abiertas."
        );
    }

    startCourse(curso) {
        return this.executeStateAction(
            curso,
            "action_iniciar",
            "El curso fue iniciado."
        );
    }

    finishCourse(curso) {
        return this.executeStateAction(
            curso,
            "action_finalizar",
            "El curso fue finalizado."
        );
    }

    async cancelCourse(curso) {
        const confirmed = window.confirm(
            `¿Cancelar el curso "${curso.nombre}"?`
        );

        if (!confirmed) {
            return;
        }

        return this.executeStateAction(
            curso,
            "action_cancelar",
            "El curso fue cancelado."
        );
    }

    returnToDraft(curso) {
        return this.executeStateAction(
            curso,
            "action_volver_borrador",
            "El curso volvió a borrador."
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

    getToday() {
        const today = new Date();
        const year = today.getFullYear();
        const month = String(today.getMonth() + 1).padStart(2, "0");
        const day = String(today.getDate()).padStart(2, "0");

        return `${year}-${month}-${day}`;
    }
}