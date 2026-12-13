
import json
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from uuid import uuid4
from copy import deepcopy
import re

carpeta_data = Path(__file__).resolve().parent / 'data'
archivo = carpeta_data / 'datos.json'
categorias = {
    'Ingreso': ('Salario', 'Ventas', 'Beca', 'Otros ingresos'),
    'Gasto': ('Alimentación', 'Transporte', 'Vivienda', 'Servicios',
              'Educación', 'Salud', 'Entretenimiento', 'Otros gastos')
}
cero = Decimal('0.00')

def cargar_datos(ruta=archivo):
    if not ruta.exists():
        return {'movimientos': [], 'presupuestos': []}
    with ruta.open(encoding='utf-8') as archivo:
        datos = json.load(archivo)
    if not isinstance(datos, dict) or not all(
        isinstance(datos.get(k), list) for k in ('movimientos', 'presupuestos')
    ):
        raise ValueError('El archivo de datos no tiene el formato esperado.')
    ids = set()
    for m in datos['movimientos']:
        if not isinstance(m['id'], str) or not m['id'] or m['id'] in ids:
            raise ValueError('Identificador inválido o duplicado.')
        ids.add(m['id'])
        validar_movimiento(m['tipo'], m['fecha'], m['categoria'],
                           m['monto'], m['descripcion'])
    claves = set()
    for p in datos['presupuestos']:
        validar_mes(p['mes'])
        if p['categoria'] not in categorias['Gasto']:
            raise ValueError('Categoría de presupuesto inválida.')
        validar_monto(p['limite'])
        clave = (p['mes'], p['categoria'])
        if clave in claves:
            raise ValueError('Presupuesto duplicado.')
        claves.add(clave)
    return datos

def guardar_datos(datos, ruta=archivo):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix('.tmp')
    with temporal.open('w', encoding='utf-8') as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=4)
    temporal.replace(ruta)

def validar_monto(texto, permitir_cero=False):
    texto = str(texto).strip().replace(',', '.')
    if not re.fullmatch(r'\d{1,12}(?:\.\d{1,2})?', texto):
        raise ValueError('Ingrese un monto válido con hasta dos decimales.')
    monto = Decimal(texto).quantize(Decimal('0.01'))
    if monto < 0 or (monto == 0 and not permitir_cero):
        raise ValueError('El monto debe ser mayor que cero.' if not permitir_cero
                         else 'El monto no puede ser negativo.')
    return monto

def validar_mes(mes):
    if not re.fullmatch(r'\d{4}-\d{2}', mes):
        raise ValueError('El mes debe tener formato AAAA-MM.')
    date.fromisoformat(mes + '-01')
    return mes

def validar_movimiento(tipo, fecha, categoria, monto, descripcion):
    if tipo not in categorias or categoria not in categorias[tipo]:
        raise ValueError('Seleccione un tipo y una categoría válidos.')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', fecha):
        raise ValueError('La fecha debe tener formato AAAA-MM-DD.')
    try:
        date.fromisoformat(fecha)
    except ValueError:
        raise ValueError('La fecha no existe en el calendario.') from None
    if not descripcion.strip():
        raise ValueError('Ingrese una descripción.')
    return {'tipo': tipo, 'fecha': fecha, 'categoria': categoria,
            'monto': str(validar_monto(monto)), 'descripcion': descripcion.strip()}

def buscar_movimiento(datos, identificador):
    for movimiento in datos['movimientos']:
        if movimiento['id'] == identificador:
            return movimiento
    raise ValueError('Seleccione un movimiento existente.')

def registrar_movimiento(datos, tipo, fecha, categoria, monto, descripcion,
                          identificador=None):
    movimiento = validar_movimiento(tipo, fecha, categoria, monto, descripcion)
    if identificador is None:
        movimiento['id'] = uuid4().hex
        datos['movimientos'].append(movimiento)
    else:
        anterior = buscar_movimiento(datos, identificador)
        anterior.update(movimiento)
        movimiento = anterior
    return movimiento['id']

def eliminar_movimiento(datos, identificador):
    datos['movimientos'].remove(buscar_movimiento(datos, identificador))

def resumen_financiero(datos, mes):
    validar_mes(mes)
    ingresos, gastos = cero, cero
    categorias = {}
    for movimiento in datos['movimientos']:
        if movimiento['fecha'][:7] != mes:
            continue
        monto = Decimal(movimiento['monto'])
        if movimiento['tipo'] == 'Ingreso':
            ingresos += monto
        else:
            gastos += monto
            categoria = movimiento['categoria']
            categorias[categoria] = categorias.get(categoria, cero) + monto
    saldo = ingresos - gastos
    return {'ingresos': ingresos, 'gastos': gastos, 'saldo': saldo,
            'ahorro': max(saldo, cero), 'categorias': categorias}

def establecer_presupuesto(datos, mes, categoria, limite):
    validar_mes(mes)
    if categoria not in categorias['Gasto']:
        raise ValueError('Seleccione una categoría de gasto.')
    limite = str(validar_monto(limite))
    for presupuesto in datos['presupuestos']:
        if presupuesto['mes'] == mes and presupuesto['categoria'] == categoria:
            presupuesto['limite'] = limite
            break 
    else:
        datos['presupuestos'].append({'mes': mes, 'categoria': categoria,
                                      'limite': limite})

def evaluar_presupuesto(datos, mes, categoria):
    for presupuesto in datos['presupuestos']:
        if presupuesto['mes'] == mes and presupuesto['categoria'] == categoria:
            limite = Decimal(presupuesto['limite'])
            break
    else:
        return None 
    total = resumen_financiero(datos, mes)['categorias'].get(categoria, cero)
    if total > limite:
        estado = 'Límite superado'
    elif total == limite:
        estado = 'Límite alcanzado'
    else:
        estado = 'Dentro del presupuesto'
    return {'total': total, 'limite': limite, 'disponible': limite-total,
            'estado': estado}

def proyectar_ahorro(aporte, meses):
    aporte = validar_monto(aporte, permitir_cero=True)
    if not re.fullmatch(r'\d{1,5}', str(meses).strip()) or not 1 <= int(meses) <= 1200:
        raise ValueError('Ingrese un número entero de meses entre 1 y 1200.')
    return aporte * int(meses)

def dinero(valor):
    return f'${Decimal(valor):,.2f}'

class Aplicacion:
    def __init__(self, ventana, datos, ruta=archivo):
        self.ventana, self.datos, self.ruta = ventana, datos, ruta
        self.editando = None
        self.mes = tk.StringVar(value=date.today().isoformat()[:7])
        self.periodo = self.mes.get()
        ventana.title('Finanzas personales | Gestión inteligente')
        ventana.geometry('1000x710')
        ventana.minsize(820, 630)
        estilo = ttk.Style(ventana)
        estilo.theme_use('clam')
        estilo.configure('TButton', padding=6)
        estilo.configure('Treeview', rowheight=26)
        estilo.configure('Title.TLabel', font=('Segoe UI', 19, 'bold'))
        estilo.configure('KPI.TLabel', font=('Segoe UI', 16, 'bold'))
        marco = ttk.Frame(ventana, padding=16)
        marco.pack(fill='both', expand=True)
        ttk.Label(marco, text='Finanzas personales', style='Title.TLabel').pack(anchor='w')
        ttk.Label(marco, text='Organiza tus movimientos, controla tus gastos y planifica tu ahorro.').pack(anchor='w', pady=(2, 12))
        filtro = ttk.Frame(marco)
        filtro.pack(fill='x', pady=(0, 10))
        ttk.Label(filtro, text='Período (AAAA-MM):').pack(side='left')
        ttk.Entry(filtro, textvariable=self.mes, width=12).pack(side='left', padx=7)
        ttk.Button(filtro, text='Consultar mes', command=self.cambiar_mes).pack(side='left')
        ttk.Button(filtro, text='Salir', command=ventana.destroy).pack(side='right')
        self.tabs = ttk.Notebook(marco)
        self.tabs.pack(fill='both', expand=True)
        self.crear_movimientos()
        self.crear_presupuestos()
        self.crear_resumen()
        self.crear_proyeccion()
        self.estado = tk.StringVar(value='Datos almacenados localmente en data/datos.json')
        ttk.Label(marco, textvariable=self.estado, wraplength=900).pack(anchor='w', pady=(10,0))
        self.actualizar()

    def campo(self, marco, etiqueta, variable, columna, opciones=None, ancho=17):
        ttk.Label(marco, text=etiqueta).grid(row=0, column=columna, sticky='w', padx=5)
        if opciones is None:
            widget = ttk.Entry(marco, textvariable=variable, width=ancho)
        else:
            widget = ttk.Combobox(marco, textvariable=variable, values=opciones,
                                  state='readonly', width=ancho)
        widget.grid(row=1, column=columna, sticky='ew', padx=5, pady=(3,8))
        marco.columnconfigure(columna, weight=1)
        return widget

    def tabla(self, marco, columnas, anchos):
        contenedor = ttk.Frame(marco)
        contenedor.pack(fill='both', expand=True, pady=8)
        tabla = ttk.Treeview(contenedor, columns=columnas, show='headings', selectmode='browse')
        scroll = ttk.Scrollbar(contenedor, orient='vertical', command=tabla.yview)
        tabla.configure(yscrollcommand=scroll.set)
        for nombre, ancho in zip(columnas, anchos):
            tabla.heading(nombre, text=nombre)
            tabla.column(nombre, width=ancho, minwidth=55, anchor='w')
        tabla.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        return tabla

    def pestana(self, nombre):
        marco = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(marco, text=nombre)
        return marco

    def crear_movimientos(self):
        marco = self.pestana('Movimientos')
        formulario = ttk.LabelFrame(marco, text='Registrar o editar movimiento', padding=10)
        formulario.pack(fill='x')
        self.tipo = tk.StringVar(value='Gasto')
        self.fecha = tk.StringVar(value=date.today().isoformat())
        self.categoria = tk.StringVar(value=categorias['Gasto'][0])
        self.monto = tk.StringVar()
        self.descripcion = tk.StringVar()
        tipo = self.campo(formulario, 'Tipo', self.tipo, 0, tuple(categorias), 10)
        self.campo(formulario, 'Fecha (AAAA-MM-DD)', self.fecha, 1, ancho=13)
        self.combo_categoria = self.campo(formulario, 'Categoría', self.categoria, 2, categorias['Gasto'], 16)
        self.campo(formulario, 'Monto (USD)', self.monto, 3, ancho=10)
        tipo.bind('<<ComboboxSelected>>', lambda _: self.cambiar_tipo())
        ttk.Label(formulario, text='Descripción').grid(row=2, column=0, sticky='w', padx=5)
        ttk.Entry(formulario, textvariable=self.descripcion).grid(row=3, column=0, columnspan=4, sticky='ew', padx=5, pady=4)
        acciones = ttk.Frame(marco)
        acciones.pack(fill='x', pady=(8, 0))
        self.boton_guardar = ttk.Button(acciones, text='Registrar', command=self.guardar_movimiento)
        self.boton_guardar.pack(side='left')
        ttk.Button(acciones, text='Limpiar / cancelar', command=self.limpiar).pack(side='left', padx=5)
        ttk.Button(acciones, text='Editar seleccionado', command=self.editar).pack(side='left', padx=5)
        ttk.Button(acciones, text='Eliminar seleccionado', command=self.eliminar).pack(side='left', padx=5)
        self.movimientos = self.tabla(marco, ('Fecha', 'Tipo', 'Categoría', 'Monto', 'Descripción'), (110, 90, 150, 100, 280))
        self.movimientos.bind('<Double-1>', lambda _: self.editar())

    def crear_presupuestos(self):
        marco = self.pestana('Presupuestos y alertas')
        ttk.Label(marco, text='Define un límite de gasto por categoría para el período seleccionado.').pack(anchor='w')
        formulario = ttk.Frame(marco)
        formulario.pack(fill='x', pady=10)
        self.cat_pres = tk.StringVar(value=categorias['Gasto'][0])
        self.limite = tk.StringVar()
        self.campo(formulario, 'Categoría', self.cat_pres, 0, categorias['Gasto'])
        self.campo(formulario, 'Límite (USD)', self.limite, 1)
        ttk.Button(formulario, text='Guardar / actualizar límite', command=self.guardar_presupuesto).grid(row=1, column=2, padx=8)
        self.presupuestos = self.tabla(marco, ('Categoría', 'Límite', 'Gastado', 'Disponible', 'Estado'), (140, 110, 110, 110, 220))
        self.presupuestos.tag_configure('superado', foreground='#a42424')
        self.presupuestos.tag_configure('alcanzado', foreground='#9a5900')
        self.presupuestos.tag_configure('normal', foreground='#176344')
        self.alertas = tk.StringVar()
        ttk.Label(marco, textvariable=self.alertas, wraplength=750).pack(anchor='w')

    def crear_resumen(self):
        marco = self.pestana('Resumen y gráficos')
        fila = ttk.Frame(marco)
        fila.pack(fill='x')
        self.kpis = {}
        for i, (clave, titulo) in enumerate((('ingresos','Ingresos'), ('gastos','Gastos'), ('saldo','Saldo neto'), ('ahorro','Ahorro disponible'))):
            caja = ttk.LabelFrame(fila, text=titulo, padding=10)
            caja.grid(row=0, column=i, sticky='ew', padx=3)
            fila.columnconfigure(i, weight=1)
            self.kpis[clave] = tk.StringVar(value='$0.00')
            ttk.Label(caja, textvariable=self.kpis[clave], style='KPI.TLabel').pack()
        ttk.Label(marco, text='Distribución de gastos por categoría', font=('Segoe UI', 12, 'bold')).pack(anchor='w', pady=(16,5))
        self.grafico = tk.Canvas(marco, bg='white', highlightthickness=0, height=320)
        self.grafico.pack(fill='both', expand=True)
        self.grafico.bind('<Configure>', lambda _: self.dibujar_grafico())

    def crear_proyeccion(self):
        marco = self.pestana('Proyección de ahorro')
        ttk.Label(marco, text='Calcula cuánto podrías acumular con un aporte mensual constante.').pack(anchor='w')
        formulario = ttk.Frame(marco)
        formulario.pack(anchor='w', pady=16)
        self.aporte = tk.StringVar(value='100')
        self.meses = tk.StringVar(value='12')
        self.campo(formulario, 'Aporte mensual (USD)', self.aporte, 0)
        self.campo(formulario, 'Número de meses', self.meses, 1)
        ttk.Button(formulario, text='Calcular', command=self.calcular_proyeccion).grid(row=1, column=2, padx=8)
        self.resultado = tk.StringVar(value='Ingrese el aporte y el plazo.')
        ttk.Label(marco, textvariable=self.resultado, style='KPI.TLabel').pack(anchor='w', pady=15)

    def cambiar_mes(self):
        try:
            self.periodo = validar_mes(self.mes.get().strip())
            self.mes.set(self.periodo)
            self.limpiar()
            self.actualizar()
            self.estado.set('Período consultado: ' + self.periodo)
        except ValueError as error:
            self.mes.set(self.periodo)
            messagebox.showerror('Mes inválido', str(error), parent=self.ventana)

    def cambiar_tipo(self):
        opciones = categorias[self.tipo.get()]
        self.combo_categoria.configure(values=opciones)
        self.categoria.set(opciones[0])

    def limpiar(self):
        self.editando = None
        self.tipo.set('Gasto')
        self.cambiar_tipo()
        hoy = date.today().isoformat()
        self.fecha.set(hoy if hoy[:7] == self.periodo else self.periodo + '-01')
        self.monto.set('')
        self.descripcion.set('')
        self.boton_guardar.configure(text='Registrar')

    def guardar_cambio(self, nuevos):
        guardar_datos(nuevos, self.ruta)
        self.datos = nuevos
        self.actualizar()

    def guardar_movimiento(self):
        try:
            nuevos = deepcopy(self.datos)
            id_mov = registrar_movimiento(nuevos, self.tipo.get(), self.fecha.get().strip(), self.categoria.get(), self.monto.get(), self.descripcion.get(), self.editando)
            mov = buscar_movimiento(nuevos, id_mov)
            guardar_datos(nuevos, self.ruta)
            self.datos = nuevos
            self.periodo = mov['fecha'][:7]
            self.mes.set(self.periodo)
            self.limpiar()
            self.actualizar()
            self.estado.set('Movimiento guardado correctamente.')
            if mov['tipo'] == 'Gasto':
                alerta = evaluar_presupuesto(self.datos, self.periodo, mov['categoria'])
                if alerta and alerta['estado'] != 'Dentro del presupuesto':
                    messagebox.showwarning('Alerta de presupuesto', f"{mov['categoria']}: {alerta['estado']}. Gastado: {dinero(alerta['total'])}", parent=self.ventana)
        except (ValueError, OSError) as error:
            messagebox.showerror('No se pudo guardar', str(error), parent=self.ventana)

    def seleccionado(self):
        seleccion = self.movimientos.selection()
        if not seleccion:
            raise ValueError('Seleccione un movimiento de la tabla.')
        return seleccion[0]

    def editar(self):
        try:
            mov = buscar_movimiento(self.datos, self.seleccionado())
            self.editando = mov['id']
            self.tipo.set(mov['tipo'])
            self.cambiar_tipo()
            self.fecha.set(mov['fecha'])
            self.categoria.set(mov['categoria'])
            self.monto.set(mov['monto'])
            self.descripcion.set(mov['descripcion'])
            self.boton_guardar.configure(text='Guardar edición')
        except ValueError as error:
            messagebox.showerror('Editar', str(error), parent=self.ventana)

    def eliminar(self):
        try:
            identificador = self.seleccionado()
            if not messagebox.askyesno('Confirmar', '¿Eliminar el movimiento seleccionado?', parent=self.ventana):
                return
            nuevos = deepcopy(self.datos)
            eliminar_movimiento(nuevos, identificador)
            self.guardar_cambio(nuevos)
            self.limpiar()
            self.estado.set('Movimiento eliminado; resumen y presupuestos recalculados.')
        except (ValueError, OSError) as error:
            messagebox.showerror('Eliminar', str(error), parent=self.ventana)

    def guardar_presupuesto(self):
        try:
            nuevos = deepcopy(self.datos)
            establecer_presupuesto(nuevos, self.periodo, self.cat_pres.get(), self.limite.get())
            self.guardar_cambio(nuevos)
            self.limite.set('')
            self.estado.set('Presupuesto guardado correctamente.')
        except (ValueError, OSError) as error:
            messagebox.showerror('Presupuesto', str(error), parent=self.ventana)

    def actualizar(self):
        self.movimientos.delete(*self.movimientos.get_children())
        for mov in sorted(self.datos['movimientos'], key=lambda m: m['fecha'], reverse=True):
            if mov['fecha'][:7] != self.periodo:
                continue
            self.movimientos.insert('', 'end', iid=mov['id'], values=(mov['fecha'], mov['tipo'], mov['categoria'], dinero(mov['monto']), mov['descripcion']))
        self.presupuestos.delete(*self.presupuestos.get_children())
        alertas = []
        for categoria in categorias['Gasto']:
            p = evaluar_presupuesto(self.datos, self.periodo, categoria)
            if p is None:
                continue
            estado = p['estado']
            tag = 'superado' if p['total'] > p['limite'] else 'alcanzado' if p['total'] == p['limite'] else 'normal'
            self.presupuestos.insert('', 'end', values=(categoria, dinero(p['limite']), dinero(p['total']), dinero(p['disponible']), estado), tags=(tag,))
            if tag != 'normal':
                alertas.append(f'{categoria}: {estado.lower()}')
        self.alertas.set('Alertas: ' + '; '.join(alertas) if alertas else 'No hay alertas de presupuesto en este período.')
        resumen = resumen_financiero(self.datos, self.periodo)
        for clave, variable in self.kpis.items():
            variable.set(dinero(resumen[clave]))
        self.dibujar_grafico()

    def dibujar_grafico(self):
        canvas = self.grafico
        canvas.delete('all')
        categorias = resumen_financiero(self.datos, self.periodo)['categorias']
        if not categorias:
            canvas.create_text(20, 25, text='No hay gastos registrados para este mes.', anchor='w', fill='#516175')
            return
        ancho = max(canvas.winfo_width(), 500)
        alto = max(canvas.winfo_height(), 300)
        maximo = max(categorias.values())
        paso = min(48, (alto-24)/len(categorias))
        for i, (categoria, monto) in enumerate(sorted(categorias.items(), key=lambda par: par[1], reverse=True)):
            y = 14 + i * paso
            longitud = float(monto/maximo) * max(30, ancho-290)
            canvas.create_text(12, y+10, text=categoria, anchor='w', fill='#24364b')
            canvas.create_rectangle(145, y, 145+longitud, y+20, fill='#367aa5', outline='')
            canvas.create_text(155+longitud, y+10, text=dinero(monto), anchor='w', fill='#24364b')

    def calcular_proyeccion(self):
        try:
            total = proyectar_ahorro(self.aporte.get(), self.meses.get())
            self.resultado.set(f'Ahorro estimado: {dinero(total)}')
        except ValueError as error:
            self.resultado.set('Ingrese datos válidos para calcular.')
            messagebox.showerror('Proyección', str(error), parent=self.ventana)

def main():
    ventana = tk.Tk()
    ventana.withdraw()
    try:
        datos = cargar_datos()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, InvalidOperation) as error:
        messagebox.showerror('Error al cargar datos', f'No se modificó data/datos.json. Revise el archivo.\n{error}', parent=ventana)
        ventana.destroy()
        return
    Aplicacion(ventana, datos)
    ventana.deiconify()
    ventana.mainloop()  

if __name__ == '__main__':
    main()
