# Sistema inteligente de gestión de finanzas personales

Proyecto integrador de la asignatura **Lógica de programación**.

## Integrante

- Leonardo Morán León

## Fecha

12 de diciembre de 2026.

## Descripción del proyecto

El sistema es una aplicación de escritorio desarrollada en Python que permite organizar las finanzas personales mediante el registro de ingresos y gastos, el control de presupuestos mensuales y la planificación del ahorro. Su propósito es facilitar la administración de los recursos económicos y fomentar la educación financiera mediante el uso de herramientas tecnológicas.

## Objetivo del sistema

Desarrollar una aplicación funcional que permita registrar, organizar y analizar ingresos y gastos personales, controlar presupuestos mensuales y estimar la capacidad de ahorro mediante reglas lógicas y cálculos automáticos, aplicando los conocimientos adquiridos durante la asignatura.

## Funcionalidades principales

| Funcionalidad | Descripción |
| --- | --- |
| Gestión de ingresos y gastos | Registrar, consultar, editar y eliminar movimientos financieros con fecha, categoría, monto en USD y descripción. |
| Presupuestos mensuales | Establecer y actualizar límites de gastos por categoría y período. |
| Alertas automáticas | Identificar cuándo se alcanza o supera un límite presupuestario. |
| Resumen financiero | Calcular los ingresos, gastos, saldo neto y ahorro disponible del mes seleccionado. |
| Gráficos estadísticos | Visualizar la distribución de gastos por categoría mediante gráficos de barras. |
| Proyección de ahorro | Estimar el ahorro acumulado a partir de un aporte mensual constante y un número de meses, sin considerar intereses ni rendimientos. |
| Filtro mensual | Consultar movimientos, presupuestos y resúmenes de un período específico. |
| Validación de datos | Verificar fechas, montos, categorías y campos obligatorios para evitar registros incorrectos. |
| Almacenamiento local | Guardar automáticamente los movimientos y presupuestos en `data/datos.json`. El repositorio incluye registros ficticios de ingresos, gastos y presupuestos en ese mismo archivo para facilitar la demostración del sistema. No se deben publicar datos financieros reales. |

## Tecnologías utilizadas

- **Python:** lenguaje de programación y lógica del sistema.
- **Tkinter:** interfaz gráfica de escritorio, formularios, tablas y gráficos.
- **JSON:** almacenamiento local de la información.
- **GitHub:** repositorio del proyecto y control de versiones.
