/** @odoo-module **/

import {
    Component,
    onWillStart,
    useState,
} from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";


const EMPTY_FORM = {
    estudiante_id: "",
    curso_id: "",
    observaciones: "",
};


const EMPTY_PAYMENT_FORM = {
    monto: "",
    fecha_pago: "",
    metodo_pago: "transferencia",
    referencia: "",
    observaciones: "",
};


function getToday() {
    const today = new Date();
    const timezoneOffset = today.getTimezoneOffset();

    return new Date(
        today.getTime() - timezoneOffset * 60 * 1000
    )
        .toISOString()
        .slice(0, 10);
}


export class MatriculasPage extends Component {
    static template =
        "idiomas_academico.MatriculasPage";

    static props = {};

    setup() {
        this.orm = useService("orm");
        this.notification =
            useService("notification");

        this.state = useState({
            loading: true,
            saving: false,
            processingId: null,

            showForm: false,
            showPaymentModal: false,

            paymentSaving: false,
            paymentProcessingId: null,

            selectedPaymentMatricula: null,

            matriculas: [],
            estudiantes: [],
            cursos: [],
            pagos: [],

            searchTerm: "",
            estadoFilter: "todos",

            form: {
                ...EMPTY_FORM,
            },

            paymentForm: {
                ...EMPTY_PAYMENT_FORM,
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
                this.loadMatriculas(),
                this.loadEstudiantes(),
                this.loadCursos(),
                this.loadPagos(),
            ]);
        } catch (error) {
            console.error(
                "Error cargando información de matrículas:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo cargar el módulo de matrículas."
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

    async loadMatriculas() {
        this.state.matriculas =
            await this.orm.searchRead(
                "idiomas.matricula",
                [
                    ["active", "=", true],
                ],
                [
                    "codigo",
                    "estudiante_id",
                    "curso_id",
                    "fecha_matricula",
                    "estado",
                    "precio",
                    "currency_id",
                    "total_pagado",
                    "saldo_pendiente",
                    "estado_pago",
                    "observaciones",
                    "advertencia_idioma",
                ],
                {
                    order:
                        "fecha_matricula desc, id desc",
                }
            );
    }

    async loadEstudiantes() {
        this.state.estudiantes =
            await this.orm.searchRead(
                "res.partner",
                [
                    ["es_estudiante", "=", true],
                    [
                        "codigo_estudiante",
                        "!=",
                        false,
                    ],
                    ["active", "=", true],
                ],
                [
                    "name",
                    "email",
                    "phone",
                    "codigo_estudiante",
                    "idioma_principal",
                ],
                {
                    order: "name asc",
                }
            );
    }

    async loadCursos() {
        this.state.cursos =
            await this.orm.searchRead(
                "idiomas.curso",
                [
                    ["activo", "=", true],
                    ["estado", "=", "abierto"],
                    [
                        "cupos_disponibles",
                        ">",
                        0,
                    ],
                ],
                [
                    "nombre",
                    "codigo",
                    "idioma",
                    "nivel",
                    "modalidad",
                    "horario",
                    "fecha_inicio",
                    "fecha_fin",
                    "precio",
                    "capacidad_maxima",
                    "cantidad_matriculados",
                    "cupos_disponibles",
                    "estado",
                ],
                {
                    order:
                        "fecha_inicio asc, nombre asc",
                }
            );
    }

    async loadPagos() {
        this.state.pagos =
            await this.orm.searchRead(
                "idiomas.pago",
                [
                    ["active", "=", true],
                ],
                [
                    "codigo",
                    "matricula_id",
                    "estudiante_id",
                    "curso_id",
                    "monto",
                    "currency_id",
                    "fecha_pago",
                    "metodo_pago",
                    "referencia",
                    "estado",
                    "observaciones",
                ],
                {
                    order:
                        "fecha_pago desc, id desc",
                }
            );
    }

    async refreshData() {
        this.state.loading = true;

        try {
            await Promise.all([
                this.loadMatriculas(),
                this.loadEstudiantes(),
                this.loadCursos(),
                this.loadPagos(),
            ]);
        } catch (error) {
            console.error(
                "Error actualizando matrículas:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo actualizar la información."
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

    get filteredMatriculas() {
        const search = this.state.searchTerm
            .trim()
            .toLowerCase();

        return this.state.matriculas.filter(
            (matricula) => {
                const matchesState =
                    this.state.estadoFilter
                        === "todos"
                    || matricula.estado
                        === this.state.estadoFilter;

                const text = [
                    matricula.codigo,
                    this.getMany2OneName(
                        matricula.estudiante_id
                    ),
                    this.getMany2OneName(
                        matricula.curso_id
                    ),
                    this.getSelectionLabel(
                        "estado",
                        matricula.estado
                    ),
                    this.getSelectionLabel(
                        "estado_pago",
                        matricula.estado_pago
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

    get selectedStudent() {
        const studentId = Number(
            this.state.form.estudiante_id
        );

        if (!studentId) {
            return null;
        }

        return (
            this.state.estudiantes.find(
                (student) =>
                    student.id === studentId
            )
            || null
        );
    }

    get selectedCourse() {
        const courseId = Number(
            this.state.form.curso_id
        );

        if (!courseId) {
            return null;
        }

        return (
            this.state.cursos.find(
                (course) =>
                    course.id === courseId
            )
            || null
        );
    }

    get selectedPaymentMatricula() {
        return (
            this.state.selectedPaymentMatricula
            || null
        );
    }

    get selectedMatriculaPayments() {
        const matricula =
            this.selectedPaymentMatricula;

        if (!matricula) {
            return [];
        }

        return this.state.pagos.filter(
            (pago) => {
                const matriculaId =
                    this.getMany2OneId(
                        pago.matricula_id
                    );

                return (
                    matriculaId === matricula.id
                );
            }
        );
    }

    get canRegisterPayment() {
        const matricula =
            this.selectedPaymentMatricula;

        if (!matricula) {
            return false;
        }

        return (
            Number(
                matricula.saldo_pendiente || 0
            ) > 0
            && [
                "borrador",
                "pendiente_pago",
                "confirmada",
            ].includes(matricula.estado)
        );
    }

    get academicWarning() {
        const student = this.selectedStudent;
        const course = this.selectedCourse;

        if (
            !student
            || !course
            || !student.idioma_principal
            || !course.idioma
        ) {
            return "";
        }

        if (
            student.idioma_principal
            === course.idioma
        ) {
            return "";
        }

        return (
            `El idioma principal del estudiante es ${
                this.getSelectionLabel(
                    "idioma",
                    student.idioma_principal
                )
            }, pero el curso seleccionado es de ${
                this.getSelectionLabel(
                    "idioma",
                    course.idioma
                )
            }. La matrícula se permitirá, pero debes `
            + "verificar que la selección sea correcta."
        );
    }

    get totalMatriculas() {
        return this.state.matriculas.length;
    }

    get pendientesCount() {
        return this.state.matriculas.filter(
            (matricula) =>
                matricula.estado
                    === "pendiente_pago"
        ).length;
    }

    get confirmadasCount() {
        return this.state.matriculas.filter(
            (matricula) =>
                matricula.estado
                    === "confirmada"
        ).length;
    }

    get canceladasCount() {
        return this.state.matriculas.filter(
            (matricula) =>
                matricula.estado
                    === "cancelada"
        ).length;
    }

    openCreateForm() {
        this.state.form = {
            ...EMPTY_FORM,
        };

        this.state.showForm = true;
    }

    closeForm() {
        if (
            this.state.saving
            || this.state.processingId
        ) {
            return;
        }

        this.state.showForm = false;
    }

    updateFormField(field, event) {
        this.state.form[field] =
            event.target.value;
    }

    openPaymentModal(matricula) {
        this.state.selectedPaymentMatricula =
            matricula;

        this.state.paymentForm = {
            ...EMPTY_PAYMENT_FORM,
            monto: String(
                matricula.saldo_pendiente
                || ""
            ),
            fecha_pago: getToday(),
        };

        this.state.showPaymentModal = true;
    }

    closePaymentModal() {
        if (
            this.state.paymentSaving
            || this.state.paymentProcessingId
        ) {
            return;
        }

        this.state.showPaymentModal = false;

        this.state.selectedPaymentMatricula =
            null;

        this.state.paymentForm = {
            ...EMPTY_PAYMENT_FORM,
        };
    }

    updatePaymentField(field, event) {
        const value = event.target.value;

        this.state.paymentForm[field] = value;

        if (
            field === "metodo_pago"
            && value === "efectivo"
        ) {
            this.state.paymentForm.referencia =
                "";
        }
    }

    validateForm() {
        if (!this.state.form.estudiante_id) {
            return (
                "Debes seleccionar un estudiante."
            );
        }

        if (!this.state.form.curso_id) {
            return (
                "Debes seleccionar un curso."
            );
        }

        const student =
            this.selectedStudent;

        if (!student) {
            return (
                "El estudiante seleccionado ya no "
                + "está disponible."
            );
        }

        const course =
            this.selectedCourse;

        if (!course) {
            return (
                "El curso seleccionado ya no está "
                + "disponible."
            );
        }

        if (course.estado !== "abierto") {
            return (
                "El curso ya no tiene las "
                + "inscripciones abiertas."
            );
        }

        if (
            Number(
                course.cupos_disponibles || 0
            ) <= 0
        ) {
            return (
                "El curso ya no tiene cupos."
            );
        }

        const duplicate =
            this.state.matriculas.some(
                (matricula) => {
                    const studentId =
                        this.getMany2OneId(
                            matricula.estudiante_id
                        );

                    const courseId =
                        this.getMany2OneId(
                            matricula.curso_id
                        );

                    return (
                        studentId === student.id
                        && courseId === course.id
                        && [
                            "borrador",
                            "pendiente_pago",
                            "confirmada",
                        ].includes(
                            matricula.estado
                        )
                    );
                }
            );

        if (duplicate) {
            return (
                "El estudiante ya tiene una matrícula "
                + "activa o pendiente para este curso."
            );
        }

        return null;
    }

    async saveMatricula() {
        const validationError =
            this.validateForm();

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

        this.state.saving = true;

        try {
            await this.orm.create(
                "idiomas.matricula",
                [{
                    estudiante_id: Number(
                        this.state.form
                            .estudiante_id
                    ),
                    curso_id: Number(
                        this.state.form.curso_id
                    ),
                    observaciones:
                        this.state.form
                            .observaciones
                            .trim()
                        || false,
                }]
            );

            this.notification.add(
                "La matrícula fue creada y quedó pendiente de pago.",
                {
                    title:
                        "Matrícula registrada",
                    type: "success",
                }
            );

            this.state.showForm = false;

            await this.refreshData();
        } catch (error) {
            console.error(
                "Error creando matrícula:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo registrar la matrícula."
                ),
                {
                    title:
                        "Operación rechazada",
                    type: "danger",
                }
            );
        } finally {
            this.state.saving = false;
        }
    }

    validatePaymentForm() {
        const matricula =
            this.selectedPaymentMatricula;

        if (!matricula) {
            return (
                "No se encontró la matrícula "
                + "seleccionada."
            );
        }

        if (
            ![
                "borrador",
                "pendiente_pago",
                "confirmada",
            ].includes(matricula.estado)
        ) {
            return (
                "La matrícula no admite pagos "
                + "en su estado actual."
            );
        }

        const saldo = Number(
            matricula.saldo_pendiente || 0
        );

        if (saldo <= 0) {
            return (
                "La matrícula ya no tiene saldo "
                + "pendiente."
            );
        }

        const monto = Number(
            this.state.paymentForm.monto
        );

        if (
            !Number.isFinite(monto)
            || monto <= 0
        ) {
            return (
                "El monto debe ser un número "
                + "mayor que cero."
            );
        }

        if (monto > saldo) {
            return (
                "El monto no puede superar el saldo "
                + `pendiente de ${
                    this.formatAmount(saldo)
                }.`
            );
        }

        if (
            !this.state.paymentForm.fecha_pago
        ) {
            return (
                "Debes ingresar la fecha del pago."
            );
        }

        if (
            !this.state.paymentForm.metodo_pago
        ) {
            return (
                "Debes seleccionar un método "
                + "de pago."
            );
        }

        if (
            this.state.paymentForm.metodo_pago
                !== "efectivo"
            && !this.state.paymentForm
                .referencia.trim()
        ) {
            return (
                "Los pagos que no son en efectivo "
                + "requieren un número de operación."
            );
        }

        return null;
    }

    async savePayment() {
        const validationError =
            this.validatePaymentForm();

        if (validationError) {
            this.notification.add(
                validationError,
                {
                    title: "Pago no válido",
                    type: "warning",
                }
            );

            return;
        }

        const matricula =
            this.selectedPaymentMatricula;

        this.state.paymentSaving = true;

        try {
            await this.orm.create(
                "idiomas.pago",
                [{
                    matricula_id:
                        matricula.id,
                    monto: Number(
                        this.state.paymentForm
                            .monto
                    ),
                    fecha_pago:
                        this.state.paymentForm
                            .fecha_pago,
                    metodo_pago:
                        this.state.paymentForm
                            .metodo_pago,
                    referencia:
                        this.state.paymentForm
                            .referencia
                            .trim()
                        || false,
                    observaciones:
                        this.state.paymentForm
                            .observaciones
                            .trim()
                        || false,
                }]
            );

            this.notification.add(
                "El pago fue registrado en borrador. Debes procesarlo para aplicarlo al saldo.",
                {
                    title: "Pago registrado",
                    type: "success",
                }
            );

            const matriculaId =
                matricula.id;

            await this.refreshData();

            this.state.selectedPaymentMatricula =
                this.state.matriculas.find(
                    (item) =>
                        item.id === matriculaId
                )
                || null;

            const matriculaActualizada =
                this.selectedPaymentMatricula;

            this.state.paymentForm = {
                ...EMPTY_PAYMENT_FORM,
                monto: String(
                    matriculaActualizada
                        ?.saldo_pendiente
                    || ""
                ),
                fecha_pago: getToday(),
            };
        } catch (error) {
            console.error(
                "Error registrando pago:",
                error
            );

            this.notification.add(
                this.extractErrorMessage(
                    error,
                    "No se pudo registrar el pago."
                ),
                {
                    title:
                        "Operación rechazada",
                    type: "danger",
                }
            );
        } finally {
            this.state.paymentSaving = false;
        }
    }

    async executeAction(
        matricula,
        method,
        successMessage
    ) {
        this.state.processingId =
            matricula.id;

        try {
            await this.orm.call(
                "idiomas.matricula",
                method,
                [[matricula.id]]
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
            this.state.processingId = null;
        }
    }

    async executePaymentAction(
        pago,
        method,
        successMessage
    ) {
        this.state.paymentProcessingId =
            pago.id;

        try {
            await this.orm.call(
                "idiomas.pago",
                method,
                [[pago.id]]
            );

            this.notification.add(
                successMessage,
                {
                    title:
                        "Proceso completado",
                    type: "success",
                }
            );

            const matriculaId =
                this.selectedPaymentMatricula
                    ?.id;

            await this.refreshData();

            if (matriculaId) {
                this.state
                    .selectedPaymentMatricula =
                    this.state.matriculas.find(
                        (matricula) =>
                            matricula.id
                                === matriculaId
                    )
                    || null;
            }

            const matriculaActualizada =
                this.selectedPaymentMatricula;

            if (matriculaActualizada) {
                this.state.paymentForm.monto =
                    String(
                        matriculaActualizada
                            .saldo_pendiente
                        || ""
                    );
            }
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
            this.state.paymentProcessingId =
                null;
        }
    }

    async processPayment(pago) {
        const confirmed = window.confirm(
            `¿Procesar el pago ${
                pago.codigo
            } por ${
                this.formatAmount(pago.monto)
            }?\n\nEl monto se aplicará al saldo de la matrícula.`
        );

        if (!confirmed) {
            return;
        }

        await this.executePaymentAction(
            pago,
            "action_procesar",
            "El pago fue procesado y el saldo de la matrícula fue actualizado."
        );
    }

    async annulPayment(pago) {
        const confirmed = window.confirm(
            `¿Anular el pago ${
                pago.codigo
            } por ${
                this.formatAmount(pago.monto)
            }?\n\nEl monto dejará de contabilizarse en la matrícula.`
        );

        if (!confirmed) {
            return;
        }

        await this.executePaymentAction(
            pago,
            "action_anular",
            "El pago fue anulado y el estado financiero fue recalculado."
        );
    }

    async cancelMatricula(matricula) {
        const confirmed = window.confirm(
            `¿Cancelar la matrícula ${
                matricula.codigo
            }?\n\nSi estaba confirmada, el cupo será liberado.`
        );

        if (!confirmed) {
            return;
        }

        await this.executeAction(
            matricula,
            "action_cancelar",
            "La matrícula fue cancelada."
        );
    }

    async reactivateMatricula(matricula) {
        await this.executeAction(
            matricula,
            "action_reactivar",
            "La matrícula fue reactivada y quedó pendiente de pago."
        );
    }

    async finishMatricula(matricula) {
        const confirmed = window.confirm(
            `¿Finalizar la matrícula ${
                matricula.codigo
            }?`
        );

        if (!confirmed) {
            return;
        }

        await this.executeAction(
            matricula,
            "action_finalizar",
            "La matrícula fue finalizada."
        );
    }

    getMany2OneId(value) {
        if (
            Array.isArray(value)
            && value.length >= 1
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

        return "—";
    }

    getStatusClass(status) {
        return (
            `ia-status ia-status--matricula-${status}`
        );
    }

    getSelectionLabel(field, value) {
        const labels = {
            estado: {
                borrador: "Borrador",
                pendiente_pago:
                    "Pendiente de pago",
                confirmada: "Confirmada",
                cancelada: "Cancelada",
                finalizada: "Finalizada",
            },

            estado_pago: {
                pendiente: "Pendiente",
                parcial: "Pago parcial",
                pagado: "Pagado",
            },

            estado_pago_registro: {
                borrador: "Borrador",
                procesado: "Procesado",
                anulado: "Anulado",
            },

            metodo_pago: {
                efectivo: "Efectivo",
                transferencia:
                    "Transferencia bancaria",
                tarjeta: "Tarjeta",
                yape_plin: "Yape / Plin",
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
        };

        return (
            labels[field]?.[value]
            || value
            || "—"
        );
    }

    formatAmount(amount) {
        const numericAmount = Number(
            amount || 0
        );

        return new Intl.NumberFormat(
            "es-PE",
            {
                style: "currency",
                currency: "PEN",
                minimumFractionDigits: 2,
            }
        ).format(numericAmount);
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