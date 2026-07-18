/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


const EMPTY_TEACHER_FORM = {
    name: "",
    work_email: "",
    work_phone: "",
    idioma_docente: "ingles",
    nivel_docente: "intermedio",
    modalidad_docente: "todas",
    observaciones_docente: "",
};


export class OperacionesPage extends Component {
    static template =
        "idiomas_academico.OperacionesPage";

    static props = {};

    setup() {
        this.orm = useService("orm");
        this.notification =
            useService("notification");

        this.state = useState({
            loading: true,
            savingTeacher: false,
            processingCourseId: null,

            showTeacherModal: false,
            showAssignmentModal: false,

            courses: [],
            teachers: [],

            selectedCourse: null,
            selectedTeacherId: "",

            courseSearch: "",
            courseStateFilter: "todos",
            teacherSearch: "",

            teacherForm: {
                ...EMPTY_TEACHER_FORM,
            },
        });

        onWillStart(async () => {
            await this.loadInitialData();
        });
    }

    async loadInitialData() {
        this.state.loading = true;

        try {
            await Promise.all([
                this.loadCourses(),
                this.loadTeachers(),
            ]);
        } catch (error) {
            console.error(
                "Error cargando Operaciones:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo cargar Operaciones."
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

    async loadCourses() {
        const courses = await this.orm.call(
            "idiomas.curso",
            "obtener_panel_operaciones",
            []
        );

        this.state.courses = Array.isArray(courses)
            ? courses
            : [];
    }

    async loadTeachers() {
        this.state.teachers =
            await this.orm.searchRead(
                "hr.employee",
                [
                    [
                        "es_docente_idiomas",
                        "=",
                        true,
                    ],
                    ["active", "=", true],
                ],
                [
                    "name",
                    "codigo_docente",
                    "work_email",
                    "work_phone",
                    "job_title",
                    "idioma_docente",
                    "nivel_docente",
                    "modalidad_docente",
                    "disponibilidad_docente",
                    "cantidad_cursos_activos",
                ],
                {
                    order: "name asc",
                }
            );
    }

    async refreshData() {
        this.state.loading = true;

        try {
            await Promise.all([
                this.loadCourses(),
                this.loadTeachers(),
            ]);
        } finally {
            this.state.loading = false;
        }
    }

    get filteredCourses() {
        const search = this.state.courseSearch
            .trim()
            .toLowerCase();

        return this.state.courses.filter(
            (course) => {
                const matchesState =
                    this.state.courseStateFilter
                        === "todos"
                    || course.estado
                        === this.state.courseStateFilter;

                const studentNames = this
                    .getCourseStudents(course)
                    .map((student) => student.nombre)
                    .filter(Boolean)
                    .join(" ");

                const text = [
                    course.codigo,
                    course.nombre,
                    this.getMany2OneName(
                        course.docente_id
                    ),
                    studentNames,
                    this.getSelectionLabel(
                        "estado",
                        course.estado
                    ),
                    this.getSelectionLabel(
                        "horario",
                        course.horario
                    ),
                ]
                    .filter(Boolean)
                    .join(" ")
                    .toLowerCase();

                return (
                    matchesState
                    && (
                        !search
                        || text.includes(search)
                    )
                );
            }
        );
    }

    get filteredTeachers() {
        const search = this.state.teacherSearch
            .trim()
            .toLowerCase();

        return this.state.teachers.filter(
            (teacher) => {
                const text = [
                    teacher.codigo_docente,
                    teacher.name,
                    teacher.work_email,
                    this.getSelectionLabel(
                        "idioma_docente",
                        teacher.idioma_docente
                    ),
                    this.getSelectionLabel(
                        "disponibilidad_docente",
                        teacher.disponibilidad_docente
                    ),
                ]
                    .filter(Boolean)
                    .join(" ")
                    .toLowerCase();

                return (
                    !search
                    || text.includes(search)
                );
            }
        );
    }

    get totalCourses() {
        return this.state.courses.length;
    }

    get unassignedCourses() {
        return this.state.courses.filter(
            (course) =>
                !this.getMany2OneId(
                    course.docente_id
                )
                && [
                    "borrador",
                    "abierto",
                ].includes(course.estado)
        ).length;
    }

    get runningCourses() {
        return this.state.courses.filter(
            (course) =>
                course.estado === "ejecucion"
        ).length;
    }

    get availableTeachers() {
        return this.state.teachers.filter(
            (teacher) =>
                teacher.disponibilidad_docente
                    === "disponible"
        ).length;
    }

    get assignableTeachers() {
        const course = this.state.selectedCourse;

        if (!course) {
            return [];
        }

        return this.state.teachers.filter(
            (teacher) => {
                const languageMatches = [
                    course.idioma,
                    "varios",
                ].includes(
                    teacher.idioma_docente
                );

                const modalityMatches = [
                    course.modalidad,
                    "todas",
                ].includes(
                    teacher.modalidad_docente
                );

                const available =
                    teacher.disponibilidad_docente
                        !== "no_disponible";

                return (
                    languageMatches
                    && modalityMatches
                    && available
                );
            }
        );
    }

    openTeacherModal() {
        this.state.teacherForm = {
            ...EMPTY_TEACHER_FORM,
        };

        this.state.showTeacherModal = true;
    }

    closeTeacherModal() {
        if (!this.state.savingTeacher) {
            this.state.showTeacherModal = false;
        }
    }

    updateTeacherField(field, event) {
        this.state.teacherForm[field] =
            event.target.value;
    }

    validateTeacherForm() {
        const form = this.state.teacherForm;

        if (!form.name.trim()) {
            return (
                "Debes ingresar el nombre del docente."
            );
        }

        if (!form.idioma_docente) {
            return (
                "Debes seleccionar el idioma del docente."
            );
        }

        return null;
    }

    async saveTeacher() {
        const validationError =
            this.validateTeacherForm();

        if (validationError) {
            this.notification.add(
                validationError,
                {
                    title: "Datos incompletos",
                    type: "warning",
                }
            );

            return;
        }

        this.state.savingTeacher = true;

        try {
            await this.orm.create(
                "hr.employee",
                [{
                    name:
                        this.state.teacherForm
                            .name.trim(),
                    work_email:
                        this.state.teacherForm
                            .work_email.trim()
                        || false,
                    work_phone:
                        this.state.teacherForm
                            .work_phone.trim()
                        || false,
                    job_title:
                        "Docente de idiomas",
                    es_docente_idiomas: true,
                    idioma_docente:
                        this.state.teacherForm
                            .idioma_docente,
                    nivel_docente:
                        this.state.teacherForm
                            .nivel_docente,
                    modalidad_docente:
                        this.state.teacherForm
                            .modalidad_docente,
                    disponibilidad_docente:
                        "disponible",
                    observaciones_docente:
                        this.state.teacherForm
                            .observaciones_docente
                            .trim()
                        || false,
                }]
            );

            this.notification.add(
                "El docente fue registrado correctamente.",
                {
                    title: "Docente registrado",
                    type: "success",
                }
            );

            this.state.showTeacherModal = false;

            await this.loadTeachers();
        } catch (error) {
            console.error(
                "Error registrando docente:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo registrar el docente."
                ),
                {
                    title:
                        "Operación rechazada",
                    type: "danger",
                }
            );
        } finally {
            this.state.savingTeacher = false;
        }
    }

    openAssignmentModal(course) {
        this.state.selectedCourse = course;

        this.state.selectedTeacherId =
            this.getMany2OneId(
                course.docente_id
            )
            || "";

        this.state.showAssignmentModal = true;
    }

    closeAssignmentModal() {
        if (!this.state.processingCourseId) {
            this.state.showAssignmentModal = false;
            this.state.selectedCourse = null;
            this.state.selectedTeacherId = "";
        }
    }

    updateSelectedTeacher(event) {
        this.state.selectedTeacherId =
            event.target.value;
    }

    async assignTeacher() {
        const course = this.state.selectedCourse;

        if (!course) {
            return;
        }

        if (!this.state.selectedTeacherId) {
            this.notification.add(
                "Debes seleccionar un docente.",
                {
                    title: "Docente requerido",
                    type: "warning",
                }
            );

            return;
        }

        this.state.processingCourseId =
            course.id;

        try {
            await this.orm.call(
                "idiomas.curso",
                "action_asignar_docente",
                [
                    [course.id],
                    Number(
                        this.state
                            .selectedTeacherId
                    ),
                ]
            );

            this.notification.add(
                "El docente fue asignado al curso.",
                {
                    title: "Asignación completada",
                    type: "success",
                }
            );

            this.state.showAssignmentModal = false;
            this.state.selectedCourse = null;

            await this.refreshData();
        } catch (error) {
            console.error(
                "Error asignando docente:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo asignar el docente."
                ),
                {
                    title:
                        "Asignación rechazada",
                    type: "danger",
                }
            );
        } finally {
            this.state.processingCourseId = null;
        }
    }

    async removeTeacher(course) {
        const confirmed = window.confirm(
            `¿Quitar al docente del curso ${course.codigo}?`
        );

        if (!confirmed) {
            return;
        }

        await this.executeCourseAction(
            course,
            "action_quitar_docente",
            "El docente fue retirado del curso."
        );
    }

    async openEnrollments(course) {
        await this.executeCourseAction(
            course,
            "action_abrir_inscripciones",
            "Las inscripciones fueron abiertas."
        );
    }

    async startCourse(course) {
        const confirmed = window.confirm(
            `¿Iniciar el curso ${course.codigo}?`
        );

        if (!confirmed) {
            return;
        }

        await this.executeCourseAction(
            course,
            "action_iniciar",
            "El curso pasó a ejecución."
        );
    }

    async finishCourse(course) {
        const confirmed = window.confirm(
            `¿Finalizar el curso ${course.codigo}?`
        );

        if (!confirmed) {
            return;
        }

        await this.executeCourseAction(
            course,
            "action_finalizar",
            "El curso fue finalizado."
        );
    }

    async cancelCourse(course) {
        const confirmed = window.confirm(
            `¿Cancelar el curso ${course.codigo}?`
        );

        if (!confirmed) {
            return;
        }

        await this.executeCourseAction(
            course,
            "action_cancelar",
            "El curso fue cancelado."
        );
    }

    async executeCourseAction(
        course,
        method,
        successMessage
    ) {
        this.state.processingCourseId =
            course.id;

        try {
            await this.orm.call(
                "idiomas.curso",
                method,
                [[course.id]]
            );

            this.notification.add(
                successMessage,
                {
                    title:
                        "Proceso completado",
                    type: "success",
                }
            );

            await this.refreshData();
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
                    title:
                        "Operación rechazada",
                    type: "danger",
                }
            );
        } finally {
            this.state.processingCourseId = null;
        }
    }

        getCourseStudents(course) {
        if (!Array.isArray(course?.alumnos)) {
            return [];
        }

        return course.alumnos;
    }

    getVisibleCourseStudents(course) {
        return this.getCourseStudents(course).slice(0, 6);
    }

    getRemainingStudents(course) {
        return Math.max(
            this.getCourseStudents(course).length - 6,
            0
        );
    }

    get totalConfirmedStudents() {
        return this.state.courses.reduce(
            (total, course) => {
                return (
                    total
                    + this.getCourseStudents(course).length
                );
            },
            0
        );
    }

    getStudentInitial(student) {
        const name = student?.nombre?.trim();

        if (!name) {
            return "A";
        }

        return name.charAt(0).toUpperCase();
    }

    getOccupationPercentage(course) {
        const enrolled = Number(
            course?.cantidad_matriculados || 0
        );

        const capacity = Number(
            course?.capacidad_maxima || 0
        );

        if (capacity <= 0) {
            return 0;
        }

        return Math.min(
            Math.round(
                (enrolled / capacity) * 100
            ),
            100
        );
    }

    getMany2OneId(value) {
        if (
            Array.isArray(value)
            && value.length
        ) {
            return value[0];
        }

        return false;
    }

    getMany2OneName(value) {
        if (
            Array.isArray(value)
            && value.length >= 2
        ) {
            return value[1];
        }

        return "Sin asignar";
    }

    getStatusClass(status) {
        return (
            `ia-operation-status `
            + `ia-operation-status--${status}`
        );
    }

    getSelectionLabel(field, value) {
        const labels = {
            estado: {
                borrador: "Borrador",
                abierto:
                    "Inscripciones abiertas",
                completo: "Cupo completo",
                ejecucion: "En ejecución",
                finalizado: "Finalizado",
                cancelado: "Cancelado",
            },

            idioma_docente: {
                ingles: "Inglés",
                frances: "Francés",
                portugues: "Portugués",
                italiano: "Italiano",
                aleman: "Alemán",
                quechua: "Quechua",
                varios: "Varios idiomas",
            },

            nivel_docente: {
                basico: "Básico",
                intermedio: "Intermedio",
                avanzado: "Avanzado",
                especialista: "Especialista",
            },

            modalidad_docente: {
                presencial: "Presencial",
                virtual: "Virtual",
                hibrida: "Híbrida",
                todas: "Todas",
            },

            disponibilidad_docente: {
                disponible: "Disponible",
                ocupado: "Ocupado",
                no_disponible:
                    "No disponible",
            },

            horario: {
                lmv_0800_1000:
                    "Lun., mié. y vie. 08:00–10:00",
                lmv_1800_2000:
                    "Lun., mié. y vie. 18:00–20:00",
                mj_0800_1100:
                    "Mar. y jue. 08:00–11:00",
                mj_1800_2100:
                    "Mar. y jue. 18:00–21:00",
                sab_0800_1200:
                    "Sábados 08:00–12:00",
                sab_1400_1800:
                    "Sábados 14:00–18:00",
            },
        };

        return (
            labels[field]?.[value]
            || value
            || "—"
        );
    }

    extractErrorMessage(error, fallback) {
        return (
            error?.data?.arguments?.[0]
            || error?.data?.message
            || error?.cause?.data
                ?.arguments?.[0]
            || error?.cause?.data?.message
            || error?.message
            || fallback
        );
    }
}