-- VER EMPLEADOS Y DOCENTES --
SELECT
    he.id AS empleado_id,
    rr.name AS nombre,
    he.work_email AS correo_laboral,
    he.work_phone AS telefono_laboral,
    he.active AS activo
FROM hr_employee he
LEFT JOIN resource_resource rr
    ON rr.id = he.resource_id
ORDER BY he.id DESC;

SELECT
    he.id AS empleado_id,
    rr.name AS docente,
    he.work_email AS correo,
    he.work_phone AS telefono,
    he.active AS activo
FROM hr_employee he
LEFT JOIN resource_resource rr
    ON rr.id = he.resource_id
WHERE rr.name ILIKE '%Ana Torres%';

--CONTACTOS, ESTUDIANTES Y PROVEEDORES
SELECT
    id,
    name,
    email,
    phone,
    CASE
        WHEN is_company THEN 'Empresa'
        ELSE 'Persona'
    END AS tipo_contacto,
    active
FROM res_partner
WHERE name IN (
    'Juan Pérez Gómez',
    'Librería San Martín'
)
ORDER BY name;

-- OPORTUNIDADES CRM -- 
SELECT
    cl.id,
    cl.name AS oportunidad,
    rp.name AS contacto,
    cl.expected_revenue AS ingreso_esperado,
    cl.probability AS probabilidad,
    cl.active,
    cl.create_date
FROM crm_lead cl
LEFT JOIN res_partner rp
    ON rp.id = cl.partner_id
ORDER BY cl.id DESC;

SELECT
    cl.name AS oportunidad,
    rp.name AS interesado,
    cl.expected_revenue,
    cl.probability
FROM crm_lead cl
LEFT JOIN res_partner rp
    ON rp.id = cl.partner_id
WHERE cl.name ILIKE '%Inglés%';

-- Productos: cursos y materiales --


SELECT
    COALESCE(
        pt.name ->> 'es_PE',
        pt.name ->> 'es_ES',
        pt.name ->> 'en_US'
    ) AS producto,
    pt.default_code AS codigo,
    pt.list_price AS precio,
    pt.type AS tipo
FROM product_template pt
WHERE pt.default_code IN (
    'ING-B1',
    'ING-I1',
    'FRA-B1',
    'POR-B1',
    'CERT',
    'LIB-ING-B1',
    'LIB-FRA-B1',
    'MAT-001'
)
ORDER BY pt.default_code;

-- MATRICULAS como ventas --
SELECT
    so.name AS numero_orden,
    rp.name AS estudiante,
    so.state AS estado,
    so.amount_untaxed AS subtotal,
    so.amount_total AS total,
    so.date_order AS fecha
FROM sale_order so
JOIN res_partner rp
    ON rp.id = so.partner_id
ORDER BY so.id DESC;

-- MATRICULAS como curso --
SELECT
    so.name AS orden,
    rp.name AS estudiante,
    COALESCE(
        pt.name ->> 'es_PE',
        pt.name ->> 'es_ES',
        pt.name ->> 'en_US'
    ) AS curso,
    sol.product_uom_qty AS cantidad,
    sol.price_unit AS precio_unitario,
    sol.price_subtotal AS subtotal
FROM sale_order_line sol
JOIN sale_order so
    ON so.id = sol.order_id
JOIN res_partner rp
    ON rp.id = so.partner_id
JOIN product_product pp
    ON pp.id = sol.product_id
JOIN product_template pt
    ON pt.id = pp.product_tmpl_id
WHERE sol.display_type IS NULL
ORDER BY sol.id DESC;

--ORDENES DE COMPRA --
SELECT
    po.name AS orden_compra,
    rp.name AS proveedor,
    po.state AS estado,
    po.amount_total AS total,
    po.date_order AS fecha
FROM purchase_order po
JOIN res_partner rp
    ON rp.id = po.partner_id
ORDER BY po.id DESC;

SELECT
    po.name AS orden_compra,
    rp.name AS proveedor,
    COALESCE(
        pt.name ->> 'es_PE',
        pt.name ->> 'es_ES',
        pt.name ->> 'en_US'
    ) AS producto,
    pol.product_qty AS cantidad,
    pol.price_unit AS costo_unitario,
    pol.price_subtotal AS subtotal
FROM purchase_order_line pol
JOIN purchase_order po
    ON po.id = pol.order_id
JOIN res_partner rp
    ON rp.id = po.partner_id
JOIN product_product pp
    ON pp.id = pol.product_id
JOIN product_template pt
    ON pt.id = pp.product_tmpl_id
ORDER BY pol.id DESC;

-- INVENTARIO --
SELECT
    sp.name AS recepcion,
    sp.origin AS documento_origen,
    sp.state AS estado,
    sp.scheduled_date AS fecha_programada,
    sp.date_done AS fecha_completada
FROM stock_picking sp
ORDER BY sp.id DESC;

-- STOCK --
SELECT
    COALESCE(
        pt.name ->> 'es_PE',
        pt.name ->> 'es_ES',
        pt.name ->> 'en_US'
    ) AS producto,
    pt.default_code AS codigo,
    sq.quantity AS cantidad,
    sl.complete_name AS ubicacion
FROM stock_quant sq
JOIN product_product pp
    ON pp.id = sq.product_id
JOIN product_template pt
    ON pt.id = pp.product_tmpl_id
JOIN stock_location sl
    ON sl.id = sq.location_id
WHERE sl.usage = 'internal'
ORDER BY sq.quantity DESC;

SELECT
    COALESCE(
        pt.name ->> 'es_PE',
        pt.name ->> 'es_ES',
        pt.name ->> 'en_US'
    ) AS producto,
    pt.default_code AS codigo,
    sq.quantity AS stock_actual,
    sl.complete_name AS ubicacion
FROM stock_quant sq
JOIN product_product pp
    ON pp.id = sq.product_id
JOIN product_template pt
    ON pt.id = pp.product_tmpl_id
JOIN stock_location sl
    ON sl.id = sq.location_id
WHERE pt.default_code = 'LIB-ING-B1'
  AND sl.usage = 'internal';

-- PROYECTOS OPERATIVOS --
SELECT
    id,
    name AS proyecto,
    active,
    create_date
FROM project_project
ORDER BY id DESC;



-- TAREAS DEL CURSO--
SELECT
    pt.id,
    pt.name AS tarea,
    pp.name AS proyecto,
    ps.name AS etapa,
    pt.active,
    pt.create_date
FROM project_task pt
LEFT JOIN project_project pp
    ON pp.id = pt.project_id
LEFT JOIN project_task_type ps
    ON ps.id = pt.stage_id
ORDER BY pt.id DESC;

-- CONSULTAS GENERALES --
-- 1. Marketing
SELECT name, expected_revenue, probability
FROM crm_lead
ORDER BY id DESC
LIMIT 5;

-- 2. Ventas / matrículas
SELECT
    so.name,
    rp.name AS estudiante,
    so.state,
    so.amount_total
FROM sale_order so
JOIN res_partner rp ON rp.id = so.partner_id
ORDER BY so.id DESC;

-- 3. Logística e inventario
SELECT
    COALESCE(
        pt.name ->> 'es_PE',
        pt.name ->> 'es_ES',
        pt.name ->> 'en_US'
    ) AS producto,
    sq.quantity
FROM stock_quant sq
JOIN product_product pp ON pp.id = sq.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.usage = 'internal';

-- 4. Producción y operaciones
SELECT
    pt.name AS tarea,
    pp.name AS proyecto,
    ps.name AS etapa
FROM project_task pt
LEFT JOIN project_project pp ON pp.id = pt.project_id
LEFT JOIN project_task_type ps ON ps.id = pt.stage_id
ORDER BY pt.id DESC;