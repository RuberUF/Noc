from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.http import HttpResponse
import io
import zipfile
from xml.sax.saxutils import escape
from django.core.files.storage import default_storage
from django.db.models import Q
from datetime import datetime, date, timedelta
from .forms import CambiarContrasenaForm
from .forms import FormLoginForm
from . import models
from django.db.models import Sum, Count
from django.db.models.functions import ExtractMonth
from django.core.cache import cache
from django.utils import timezone
import time
from django.contrib.auth.hashers import check_password
from decimal import Decimal, InvalidOperation
import uuid
import unicodedata
import json
from datetime import date

INTENTOS_MAXIMOS = 3
TIEMPO_BLOQUEO = 180  # 3 minutos en segundos


def _columna_excel(numero):
    letras = ''
    while numero:
        numero, resto = divmod(numero - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def _crear_excel_reporte(titulo, encabezados, filas, nombre_archivo):
    """Crea un .xlsx con título, tabla con bordes, filtro y encabezado fijo."""
    cantidad_columnas = len(encabezados)
    ultima_columna = _columna_excel(cantidad_columnas)
    ultima_fila = 4 + len(filas)

    def celda_texto(columna, fila, valor, estilo=0):
        referencia = f'{_columna_excel(columna)}{fila}'
        texto = escape('' if valor is None else str(valor))
        return f'<c r="{referencia}" s="{estilo}" t="inlineStr"><is><t xml:space="preserve">{texto}</t></is></c>'

    fecha_generacion = date.today().strftime('%d/%m/%Y')
    filas_xml = [
        f'<row r="1" ht="30" customHeight="1">{celda_texto(1, 1, titulo, 1)}</row>',
        f'<row r="2" ht="22" customHeight="1">{celda_texto(1, 2, f"Generado el {fecha_generacion}", 2)}</row>',
        '<row r="3"/>',
        f'<row r="4">{"".join(celda_texto(i, 4, nombre, 3) for i, nombre in enumerate(encabezados, 1))}</row>',
    ]
    for numero_fila, fila in enumerate(filas, start=5):
        celdas = ''.join(celda_texto(i, numero_fila, valor, 4) for i, valor in enumerate(fila, 1))
        filas_xml.append(f'<row r="{numero_fila}">{celdas}</row>')

    columnas_xml = ''.join(
        f'<col min="{i}" max="{i}" width="{max(14, min(34, len(str(nombre)) + 5))}" customWidth="1"/>'
        for i, nombre in enumerate(encabezados, 1)
    )
    tabla_columnas = ''.join(
        f'<tableColumn id="{i}" name="{escape(str(nombre), {chr(34): "&quot;"})}"/>'
        for i, nombre in enumerate(encabezados, 1)
    )
    tabla = (
        f'<table xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" id="1" '
        f'name="TablaReporte" displayName="TablaReporte" ref="A4:{ultima_columna}{ultima_fila}" '
        f'totalsRowShown="0"><autoFilter ref="A4:{ultima_columna}{ultima_fila}"/>'
        f'<tableColumns count="{cantidad_columnas}">{tabla_columnas}</tableColumns>'
        '<tableStyleInfo name="TableStyleMedium2" showFirstColumn="0" showLastColumn="0" '
        'showRowStripes="1" showColumnStripes="0"/></table>'
    )
    archivos = {
        '[Content_Types].xml': '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/xl/tables/table1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml"/></Types>''',
        '_rels/.rels': '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>''',
        'xl/workbook.xml': '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Reporte" sheetId="1" r:id="rId1"/></sheets></workbook>''',
        'xl/_rels/workbook.xml.rels': '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>''',
        'xl/styles.xml': '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="3"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="18"/><name val="Calibri"/></font><font><i/><color rgb="FF64748B"/><sz val="10"/><name val="Calibri"/></font></fonts><fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF17365D"/><bgColor indexed="64"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFE8F0F8"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left style="thin"><color rgb="FF000000"/></left><right style="thin"><color rgb="FF000000"/></right><top style="thin"><color rgb="FF000000"/></top><bottom style="thin"><color rgb="FF000000"/></bottom><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" applyFont="1" applyFill="1" xfId="0"/><xf numFmtId="0" fontId="2" fillId="0" borderId="0" applyFont="1" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1" xfId="0"><alignment horizontal="center" vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyBorder="1" xfId="0"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>''',
        'xl/worksheets/sheet1.xml': f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><dimension ref="A1:{ultima_columna}{ultima_fila}"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>{columnas_xml}</cols><sheetData>{''.join(filas_xml)}</sheetData><mergeCells count="2"><mergeCell ref="A1:{ultima_columna}1"/><mergeCell ref="A2:{ultima_columna}2"/></mergeCells><tableParts count="1"><tablePart r:id="rId1"/></tableParts></worksheet>''',
        'xl/worksheets/_rels/sheet1.xml.rels': '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/table" Target="../tables/table1.xml"/></Relationships>''',
        'xl/tables/table1.xml': tabla,
    }
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, 'w', zipfile.ZIP_DEFLATED) as libro:
        for ruta, contenido in archivos.items():
            libro.writestr(ruta, contenido.encode('utf-8'))
    response = HttpResponse(salida.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{nombre_archivo}"'
    return response


def exportar_reporte(request):
    if 'usuario_id' not in request.session or request.session.get('usuario_rol') != 'administrativo':
        return redirect('login')
    reporte = request.GET.get('tipo', 'matriculas')
    if reporte == 'pagos':
        encabezados = ['Estudiante', 'Deporte', 'Periodo', 'Concepto', 'Mes', 'Monto', 'Fecha', 'Estado']
        filas = []
        pagos = models.PagoEstudiantes.objects.values(
            'fk_matriculas__fk_estudiantes__fk_personas__nombres',
            'fk_matriculas__fk_estudiantes__fk_personas__apellido_paterno',
            'fk_matriculas__fk_turnos__fk_deportes__nom_deporte',
            'fk_matriculas__fk_turnos__fk_periodos__nom_periodo',
            'fk_concepto_pago__concepto_pago', 'mes_correspondiente',
            'monto_pago', 'fecha_pago', 'estado_pago',
        )
        for pago in pagos:
            estudiante = ' '.join(filter(None, [
                pago['fk_matriculas__fk_estudiantes__fk_personas__nombres'],
                pago['fk_matriculas__fk_estudiantes__fk_personas__apellido_paterno'],
            ]))
            fecha_pago = pago['fecha_pago']
            filas.append([
                estudiante,
                pago['fk_matriculas__fk_turnos__fk_deportes__nom_deporte'] or '',
                pago['fk_matriculas__fk_turnos__fk_periodos__nom_periodo'] or '',
                pago['fk_concepto_pago__concepto_pago'] or '',
                pago['mes_correspondiente'] or '',
                f'S/ {pago["monto_pago"]:.2f}',
                fecha_pago.strftime('%d/%m/%Y %H:%M') if fecha_pago else '',
                pago['estado_pago'],
            ])
        return _crear_excel_reporte('Reporte de pagos', encabezados, filas, 'reporte_pagos.xlsx')
    else:
        encabezados = ['DNI', 'Estudiante', 'Deporte', 'Periodo', 'Turno', 'Fecha matrícula', 'Estado', 'Monto']
        filas = []
        matriculas = models.Matriculas.objects.values(
            'fk_estudiantes__fk_personas__dni',
            'fk_estudiantes__fk_personas__nombres',
            'fk_estudiantes__fk_personas__apellido_paterno',
            'fk_estudiantes__fk_personas__apellido_materno',
            'fk_turnos__fk_deportes__nom_deporte',
            'fk_turnos__fk_periodos__nom_periodo',
            'fk_turnos__fk_periodos__fecha_fin',
            'fk_turnos__nom_turno', 'fecha_matricula',
            'estado_matricula', 'monto_total',
        )
        hoy = date.today()
        for matricula in matriculas:
            nombre = ' '.join(filter(None, [
                matricula['fk_estudiantes__fk_personas__nombres'],
                matricula['fk_estudiantes__fk_personas__apellido_paterno'],
                matricula['fk_estudiantes__fk_personas__apellido_materno'],
            ]))
            fecha_fin = matricula['fk_turnos__fk_periodos__fecha_fin']
            estado = 'periodo finalizado' if fecha_fin and fecha_fin < hoy else (matricula['estado_matricula'] or 'no validado')
            filas.append([
                matricula['fk_estudiantes__fk_personas__dni'], nombre,
                matricula['fk_turnos__fk_deportes__nom_deporte'] or '',
                matricula['fk_turnos__fk_periodos__nom_periodo'] or '',
                matricula['fk_turnos__nom_turno'] or '',
                matricula['fecha_matricula'].strftime('%d/%m/%Y'),
                estado, f'S/ {matricula["monto_total"]:.2f}',
            ])
        return _crear_excel_reporte('Reporte de matrículas', encabezados, filas, 'reporte_matriculas.xlsx')
from django.views.decorators.cache import never_cache

@never_cache

def login_club(request):
    # 1. Verificación manual de sesión activa al entrar
    if 'usuario_id' in request.session:
        rol_sesion = request.session.get('usuario_rol')
        if rol_sesion == 'administrativo':
            return redirect('admin_dashboard')
        elif rol_sesion == 'entrenador':
            return redirect('entrenador_dashboard')
        elif rol_sesion == 'estudiante':
            return redirect('estudiante_dashboard')
        return redirect('admin_dashboard')

    segundos_restantes = None  # Se usa para el contador visual en el template

    if request.method == 'POST':
        form = FormLoginForm(request.POST)
        if form.is_valid():
            rol_seleccionado = form.cleaned_data.get('rol')
            username = form.cleaned_data.get('usuario')
            password = form.cleaned_data.get('contrasena')

            clave_bloqueo = f"bloqueo_login_{username}"
            clave_intentos = f"intentos_login_{username}"

            # 2. Verificar si el usuario está actualmente bloqueado
            bloqueado_hasta = cache.get(clave_bloqueo)
            if bloqueado_hasta:
                restante = int(bloqueado_hasta - time.time())
                if restante > 0:
                    messages.error(
                        request,
                        "Demasiados intentos fallidos. Espera a que termine el tiempo de bloqueo."
                    )
                    return render(request, "club/login.html", {
                        "form": form,
                        "segundos_restantes": restante,
                    })
                else:
                    cache.delete(clave_bloqueo)
                    cache.delete(clave_intentos)

            try:
                usuario_db = models.Usuarios.objects.get(usuario=username)

                if not usuario_db.check_password(password):
                    raise models.Usuarios.DoesNotExist

                if usuario_db.rol.lower() != rol_seleccionado.lower():
                    messages.error(request, "El usuario no corresponde al rol seleccionado.")
                    return render(request, "club/login.html", {"form": form})

                if usuario_db.estado != 'activo':
                    messages.error(request, f"Este usuario está inactivo (estado: {usuario_db.estado}).")
                    return redirect('login')

                # 3. Login exitoso: limpiamos cualquier intento fallido previo
                cache.delete(clave_intentos)
                cache.delete(clave_bloqueo)

                request.session['usuario_id'] = usuario_db.idusuarios
                request.session['usuario_nombre'] = (
                    f"{usuario_db.fk_personas.nombres} "
                    f"{usuario_db.fk_personas.apellido_paterno} "
                    f"{usuario_db.fk_personas.apellido_materno}"
                )

                rol = usuario_db.rol.lower()
                request.session['usuario_rol'] = rol

                if rol == 'administrativo':
                    return redirect('admin_dashboard')
                elif rol == 'entrenador':
                    return redirect('entrenador_dashboard')
                elif rol == 'estudiante':
                    return redirect('estudiante_dashboard')
                else:
                    messages.error(request, "El rol asignado no cuenta con un panel disponible.")
                    return redirect('login')

            except models.Usuarios.DoesNotExist:
                # 4. Incrementamos el contador de intentos fallidos
                intentos = cache.get(clave_intentos, 0) + 1
                cache.set(clave_intentos, intentos, TIEMPO_BLOQUEO)

                if intentos >= INTENTOS_MAXIMOS:
                    cache.set(clave_bloqueo, time.time() + TIEMPO_BLOQUEO, TIEMPO_BLOQUEO)
                    messages.error(
                        request,
                        "Has superado el número de intentos permitidos. Tu cuenta ha sido bloqueada por 3 minutos."
                    )
                    segundos_restantes = TIEMPO_BLOQUEO
                else:
                    restantes = INTENTOS_MAXIMOS - intentos
                    messages.error(
                        request,
                        f"Usuario o contraseña incorrectos. Te quedan {restantes} intento(s)."
                    )
    else:
        form = FormLoginForm()

    return render(request, "club/login.html", {
        "form": form,
        "segundos_restantes": segundos_restantes,
    })


def admin_dashboard(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para acceder al sistema.")
        return redirect('login')

    # ==========================================
    # 1. CONTADORES PRINCIPALES (Tarjetas)
    # ==========================================
    total_alumnos = models.Estudiantes.objects.count()
    total_entrenadores = models.Entrenadores.objects.count()
    hoy_local = date.today()
    matriculados_vigentes = models.Matriculas.objects.filter(
        fk_turnos__fk_periodos__fecha_inicio__lte=hoy_local,
        fk_turnos__fk_periodos__fecha_fin__gte=hoy_local,
    ).values('fk_estudiantes').distinct().count()
    sin_matricula_vigente = max(total_alumnos - matriculados_vigentes, 0)
    porcentaje_sin_matricula = round(sin_matricula_vigente * 100 / total_alumnos, 1) if total_alumnos else 0
    
    # CORRECCIÓN DE NOMBRES DE MODELOS Y CAMPOS:
    # Cambiamos 'MatriculasPagos' por 'EstudiantesPagos' (o como se llame tu tabla de pagos de alumnos)
    # Cambiamos 'monto_pago' por el atributo real de tu BD (en entrenadores usas 'monto_pago')
    total_ingresos = models.PagoEstudiantes.objects.aggregate(total=Sum('monto_pago'))['total'] or 0
    total_egresos = models.EntrenadoresPagos.objects.aggregate(total=Sum('monto_pago'))['total'] or 0
    balance_neto = total_ingresos - total_egresos

    # ==========================================
    # 2. DATOS PARA GRÁFICO: Balance Mensual
    # ==========================================
    # Corregido también aquí para el gráfico de barras
    ingresos_por_mes = models.PagoEstudiantes.objects.filter(fecha_pago__year=hoy_local.year).annotate(mes=ExtractMonth('fecha_pago'))\
        .values('mes').annotate(total=Sum('monto_pago')).order_by('mes')
        
    egresos_por_mes = models.EntrenadoresPagos.objects.filter(fecha_pago__year=hoy_local.year).annotate(mes=ExtractMonth('fecha_pago'))\
        .values('mes').annotate(total=Sum('monto_pago')).order_by('mes')

    # Mapeo de meses en español
    meses_nombre = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
    
    # Inicializamos listas para los 12 meses del año
    datos_ingresos = [0] * 12
    datos_egresos = [0] * 12

    for ing in ingresos_por_mes:
        if ing['mes']:
            datos_ingresos[ing['mes'] - 1] = float(ing['total'])

    for eg in egresos_por_mes:
        if eg['mes']:
            datos_egresos[eg['mes'] - 1] = float(eg['total'])

    # ==========================================
    # 3. DATOS PARA GRÁFICO: Alumnos por Deporte
    # ==========================================
    alumnos_por_deporte = models.Matriculas.objects.values(
        'fk_turnos__fk_deportes__nom_deporte'
    ).annotate(num_alumnos=Count('fk_estudiantes', distinct=True)).order_by('fk_turnos__fk_deportes__nom_deporte')
    filas_deportes = [
        {'nombre': item['fk_turnos__fk_deportes__nom_deporte'] or 'Sin deporte', 'cantidad': item['num_alumnos']}
        for item in alumnos_por_deporte
    ]
    labels_deportes = [item['nombre'] for item in filas_deportes]
    cantidades_deportes = [item['cantidad'] for item in filas_deportes]
    filas_financieras = [
        {'mes': meses_nombre[i], 'ingresos': datos_ingresos[i], 'egresos': datos_egresos[i], 'balance': datos_ingresos[i] - datos_egresos[i]}
        for i in range(12)
    ]

    contexto = {
        'total_alumnos': total_alumnos,
        'total_entrenadores': total_entrenadores,
        'total_ingresos': total_ingresos,
        'total_egresos': total_egresos,
        'balance_neto': balance_neto,
        'anio_reporte': hoy_local.year,
        'fecha_reporte': hoy_local.strftime('%d/%m/%Y'),
        'filas_financieras': filas_financieras,
        'filas_deportes': filas_deportes,
        'matriculados_vigentes': matriculados_vigentes,
        'porcentaje_sin_matricula': porcentaje_sin_matricula,
        # Convertimos a JSON para que JavaScript los lea sin problemas
        'grafico_meses': json.dumps(meses_nombre),
        'grafico_ingresos': json.dumps(datos_ingresos),
        'grafico_egresos': json.dumps(datos_egresos),
        'labels_deportes': json.dumps(labels_deportes),
        'cantidades_deportes': json.dumps(cantidades_deportes),
    }

    return render(request, 'club/Administradores/administrador-dashboard.html', contexto)

def entrenador_dashboard(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para acceder al sistema.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        # Buscamos al entrenador haciendo el puente mediante la tabla Personas
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        messages.error(request, "No se encontró el perfil de entrenador para este usuario corporativo.")
        return redirect('login')

    # ==========================================
    # 1. CONTADORES PRINCIPALES (Tarjetas)
    # ==========================================
    
    # Obtener la lista de IDs de turnos asignados a este entrenador mediante EntrenadorTurno
    turnos_ids = models.EntrenadorTurno.objects.filter(
        fk_entrenadores=identrenador
    ).values_list('fk_turnos_id', flat=True)

    # Alumnos inscritos: Eliminamos o flexibilizamos 'estado_matricula' para evitar bloqueos
    # Buscamos estados que contengan 'act' (Activo) o 'matri' (Matriculado)
    total_alumnos_cargo = models.Matriculas.objects.filter(
        Q(estado_matricula__icontains='val') | Q(estado_matricula__icontains='matri') | Q(estado_matricula__isnull=True),
        fk_turnos_id__in=turnos_ids
    ).values('fk_estudiantes').distinct().count()

    # Total de turnos asignados
    total_turnos_asignados = len(turnos_ids)

    # Total de honorarios cobrados
    mis_honorarios_totales = models.EntrenadoresPagos.objects.filter(
        fk_entrenadores=identrenador
    ).aggregate(total=Sum('monto_pago'))['total'] or 0

    # ==========================================
    # 2. GRÁFICO 1: Control de Asistencia Mensual - CORREGIDO
    # ==========================================
    # Ajustamos para que cuente tanto si contiene 'asist' como si contiene 'presen' (Presente)
    asistencias_por_mes = models.Asistencias.objects.filter(
        fk_entrenadores=identrenador
    ).filter(
        Q(fk_estado_asistencias__nom_estado__icontains='asist') |
        Q(fk_estado_asistencias__nom_estado__icontains='presen')
    ).annotate(mes=ExtractMonth('fecha_asistencia')).values('mes').annotate(total=Count('idasistencia_estudiantes'))

    meses_nombre = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
    datos_asistencias = [0] * 12

    for asis in asistencias_por_mes:
        # Obtenemos el valor del mes de manera segura
        mes_valor = asis.get('mes')
        
        if mes_valor:
            try:
                # Nos aseguramos de forzarlo a entero por si la BD lo devuelve como string o float
                mes_index = int(mes_valor) - 1
                if 0 <= mes_index < 12:
                    datos_asistencias[mes_index] = int(asis['total'])
            except (ValueError, TypeError):
                pass
    # ==========================================
    # 3. GRÁFICO 2: Alumnos por Categoría
    # ==========================================
    # Agrupamos las matrículas de los turnos del profesor por el nombre de la categoría
    conteos_categorias = models.Matriculas.objects.filter(
        fk_turnos_id__in=turnos_ids
    ).values('fk_categorias__nom_categoria').annotate(num_alumnos=Count('fk_estudiantes', distinct=True))

    labels_categorias = []
    cantidades_categorias = []

    for item in conteos_categorias:
        if item['fk_categorias__nom_categoria']:
            labels_categorias.append(str(item['fk_categorias__nom_categoria']))
            cantidades_categorias.append(item['num_alumnos'])

    contexto = {
        'total_alumnos_cargo': total_alumnos_cargo,
        'total_turnos_asignados': total_turnos_asignados,
        'mis_honorarios_totales': mis_honorarios_totales,
        'grafico_meses': json.dumps(meses_nombre),
        'grafico_asistencias': json.dumps(datos_asistencias),
        'labels_categorias': json.dumps(labels_categorias),
        'cantidades_categorias': json.dumps(cantidades_categorias),
    }

    return render(request, 'club/Entrenadores/entrenador-dashboard.html', context=contexto)

def estudiantes(request):
    # Verificar sesión
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    # Procesar formularios (POST)
    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR
            # ======================
            if accion == 'registrar':
                dni = request.POST.get('dni')

                if models.Estudiantes.objects.filter(fk_personas__dni=dni).exists():
                    messages.error(request, "Ese DNI ya está registrado como estudiante.")
                    return redirect('modulo_estudiantes')

                if models.Entrenadores.objects.filter(fk_personas__dni=dni).exists():
                    messages.error(
                        request,
                        "Esta persona ya está registrada como entrenador y no puede registrarse como estudiante."
                    )
                    return redirect('modulo_estudiantes')

                if models.Personas.objects.filter(dni=dni).exists():
                    persona = models.Personas.objects.get(dni=dni)
                    models.Estudiantes.objects.create(
                        fk_personas=persona,
                        apellidos_apoderado=request.POST.get('apellidos_apoderado'),
                        nombres_apoderado=request.POST.get('nombres_apoderado'),
                        telf_apoderado=request.POST.get('telefono_apoderado'),
                        dir_apoderado=request.POST.get('direccion_apoderado')
                    )
                    messages.success(request, "Estudiante registrado correctamente.")
                    return redirect('modulo_estudiantes')

                # Si la persona no existe, se crea primero la persona y luego el estudiante
                persona = models.Personas.objects.create(
                    dni=dni,
                    apellido_paterno=request.POST.get('apellido_paterno'),
                    apellido_materno=request.POST.get('apellido_materno'),
                    nombres=request.POST.get('nombres'),
                    fecha_nacimiento=request.POST.get('fecha_nacimiento'),
                    genero=request.POST.get('genero')
                )

                models.Estudiantes.objects.create(
                    fk_personas=persona,
                    apellidos_apoderado=request.POST.get('apellidos_apoderado'),
                    nombres_apoderado=request.POST.get('nombres_apoderado'),
                    telf_apoderado=request.POST.get('telefono_apoderado'),
                    dir_apoderado=request.POST.get('direccion_apoderado')
                )

                messages.success(request, "Estudiante registrado correctamente.")
                return redirect('modulo_estudiantes')

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':
                estudiante = models.Estudiantes.objects.select_related('fk_personas').get(
                    idestudiantes=request.POST.get('edit_id')
                )
                persona = estudiante.fk_personas
                dni = request.POST.get('dni')

                # Validar DNI duplicado excluyendo al mismo registro
                if models.Personas.objects.filter(dni=dni).exclude(idpersonas=persona.idpersonas).exists():
                    messages.error(request, "Ya existe una persona con ese DNI.")
                    return redirect('modulo_estudiantes')

                # Actualizar datos de Persona
                persona.dni = dni
                persona.apellido_paterno = request.POST.get('apellido_paterno')
                persona.apellido_materno = request.POST.get('apellido_materno')
                persona.nombres = request.POST.get('nombres')
                persona.fecha_nacimiento = request.POST.get('fecha_nacimiento')
                persona.genero = request.POST.get('genero')
                persona.save()

                # Actualizar datos de Estudiante
                estudiante.nombres_apoderado = request.POST.get('nombres_apoderado')
                estudiante.apellidos_apoderado = request.POST.get('apellidos_apoderado')
                estudiante.telf_apoderado = request.POST.get('telefono_apoderado')
                estudiante.dir_apoderado = request.POST.get('direccion_apoderado')
                estudiante.save()

                messages.success(request, "Estudiante actualizado correctamente.")
                # CORREGIDO: Faltaba esta redirección tras editar con éxito
                return redirect('modulo_estudiantes')

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':
                estudiante = models.Estudiantes.objects.get(
                    idestudiantes=request.POST.get('id')
                )

                # Limpiar asistencias asociadas antes de borrar para evitar conflictos de FK
                models.Asistencias.objects.filter(fk_estudiantes=estudiante).delete()
                estudiante.delete()

                messages.success(request, "Estudiante eliminado correctamente.")
                return redirect('modulo_estudiantes')

        except Exception as e:
            messages.error(request, f"Error en la operación: {e}")
            return redirect('modulo_estudiantes')

    # ======================
    # MOSTRAR LISTADO (GET)
    # ======================
    estudiantes_db = models.Estudiantes.objects.select_related('fk_personas').all()

    for e in estudiantes_db:
        # Buscamos la matrícula del estudiante para obtener su categoría y estado
        matricula = models.Matriculas.objects.filter(fk_estudiantes=e).select_related(
            'fk_categorias', 'fk_turnos'
        ).first()

        if matricula:
            e.categoria = matricula.fk_categorias.nom_categoria
            e.estado_pago = matricula.estado_matricula
        else:
            e.categoria = "Sin categoría"
            e.estado_pago = "Sin pago"

    contexto = {
        'lista_estudiantes': estudiantes_db
    }

    return render(request, 'club/Administradores/administrador-estudiantes.html', contexto)


# --- CERRAR SESIÓN ---
def logout_club(request):
    # 1. Destruye todos los datos de la sesión del usuario en el servidor
    request.session.flush()

    # 2. Preparamos la redirección al login
    respuesta = redirect('login')
    
    # 3. Forzamos al navegador a borrar la cookie CSRF vieja para que genere una limpia
    respuesta.delete_cookie('csrftoken')

    return respuesta

def buscar_estudiantes(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(fk_personas__dni__icontains=palabra) |
            Q(fk_personas__nombres__icontains=palabra) |
            Q(fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_personas__apellido_materno__icontains=palabra)
        )

    estudiantes = models.Estudiantes.objects.select_related(
        'fk_personas'
    ).filter(filtro)

    datos = []

    for e in estudiantes:
        # 1. Traemos la matrícula usando relaciones válidas (eliminamos fk_pago_estudiantes)
        matricula = models.Matriculas.objects.filter(
            fk_estudiantes=e
        ).select_related('fk_categorias').first()

        if matricula:
            categoria = matricula.fk_categorias.nom_categoria
            
            # 2. Como el pago ahora apunta a la matrícula, buscamos el último pago registrado para ella
            ultimo_pago = models.PagoEstudiantes.objects.filter(
                fk_matriculas=matricula
            ).order_by('-fecha_pago').first()
            
            if ultimo_pago:
                estado_pago = ultimo_pago.estado_pago
            else:
                estado_pago = "Pendiente" # O el estado por defecto que uses
        else:
            categoria = "Sin categoría"
            estado_pago = "Sin pago"

        datos.append({
            'id': e.idestudiantes,
            'dni': e.fk_personas.dni,
            'apellido_paterno': e.fk_personas.apellido_paterno,
            'apellido_materno': e.fk_personas.apellido_materno,
            'nombres': e.fk_personas.nombres,
            'nombre': f"{e.fk_personas.apellido_paterno} {e.fk_personas.apellido_materno}, {e.fk_personas.nombres}",
            'fecha': e.fk_personas.fecha_nacimiento.strftime('%d/%m/%Y') if e.fk_personas.fecha_nacimiento else '-',
            'fecha_iso': e.fk_personas.fecha_nacimiento.strftime('%Y-%m-%d') if e.fk_personas.fecha_nacimiento else '-',
            'genero': e.fk_personas.genero,
            'nombres_apoderado': e.nombres_apoderado,
            'apellidos_apoderado': e.apellidos_apoderado,
            'apoderado': f"{e.nombres_apoderado} {e.apellidos_apoderado}",
            'telefono': e.telf_apoderado,
            'direccion': e.dir_apoderado or '-',
            'categoria': categoria,
            'estado_pago': estado_pago,
        })

    return JsonResponse(datos, safe=False)

def buscar_persona_por_dni(request):
    dni = request.GET.get('dni')

    try:
        persona = models.Personas.objects.get(dni=dni)

        data = {
            'encontrado': True,
            'apellido_paterno': persona.apellido_paterno,
            'apellido_materno': persona.apellido_materno,
            'nombres': persona.nombres,
            'fecha_nacimiento': persona.fecha_nacimiento,
            'genero': persona.genero,
        }

    except models.Personas.DoesNotExist:
        data = {'encontrado': False}

    return JsonResponse(data)

def buscar_entrenadores(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(fk_personas__dni__icontains=palabra) |
            Q(fk_personas__nombres__icontains=palabra) |
            Q(fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_personas__apellido_materno__icontains=palabra)
        )

    entrenadores = models.Entrenadores.objects.select_related(
        'fk_personas', 'fk_deportes'
    ).filter(filtro)

    datos = []

    for et in entrenadores:
        datos.append({
            'id': et.identrenadores,
            'dni': et.fk_personas.dni,
            'apellido_paterno': et.fk_personas.apellido_paterno,
            'apellido_materno': et.fk_personas.apellido_materno,
            'nombres': et.fk_personas.nombres,
            'nombre': f"{et.fk_personas.apellido_paterno} {et.fk_personas.apellido_materno}, {et.fk_personas.nombres}",
            'fecha': et.fk_personas.fecha_nacimiento.strftime('%d/%m/%Y'),
            'fecha_iso': et.fk_personas.fecha_nacimiento.strftime('%Y-%m-%d'),
            'genero': et.fk_personas.genero,
            'telefono': et.telf_entrenador,
            'url_entrenador': et.foto_entrenador_url,
            'deporte': et.fk_deportes.nom_deporte,
            'deporte_id': et.fk_deportes.iddeportes,
            'sueldo': str(et.sueldo_base),
        })

    return JsonResponse(datos, safe=False)

def buscar_categorias(request):

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(nom_categoria__icontains=palabra)
        )

    categorias = models.Categorias.objects.filter(filtro)

    datos = []

    for c in categorias:
        datos.append({
            'id': c.idcategorias,
            'nom_categoria': c.nom_categoria,
            'edad_min': c.edad_min,
            'edad_max': c.edad_max,
        })

    return JsonResponse(datos, safe=False)

def buscar_deportes(request):

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(nom_deporte__icontains=palabra)
        )

    deportes = models.Deportes.objects.filter(filtro)

    datos = []

    for d in deportes:
        datos.append({
            'id': d.iddeportes,
            'nom_deporte': d.nom_deporte,
        })

    return JsonResponse(datos, safe=False)

def buscar_turnos(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(nom_turno__icontains=palabra) |
            Q(dias_turno__icontains=palabra) |
            Q(fk_deportes__nom_deporte__icontains=palabra) |
            Q(fk_categorias__nom_categoria__icontains=palabra)
        )

    turnos = models.Turnos.objects.select_related(
        'fk_deportes',
        'fk_periodos',
        'fk_categorias'
    ).filter(filtro)

    datos = []

    for t in turnos:
        ini = t.horario_inic.strftime('%H:%M') if t.horario_inic else ''
        fin = t.horario_fin.strftime('%H:%M') if t.horario_fin else ''

        horario_completo = f"{ini} - {fin}" if ini and fin else "Sin horario"

        datos.append({
            'id': t.idturnos,
            'nom_turno': t.nom_turno,
            'dias_turno': t.dias_turno,
            'deporte_id': t.fk_deportes.iddeportes if t.fk_deportes else '',
            'deporte_texto': t.fk_deportes.nom_deporte if t.fk_deportes else 'Sin deporte',
            'categoria_texto': t.fk_categorias.nom_categoria if t.fk_categorias else 'Sin categoría',
            'periodo_texto': t.fk_periodos.nom_periodo if t.fk_periodos else 'Sin periodo',
            'periodo_id': t.fk_periodos.idperiodos if t.fk_periodos else '',
            'horario_inic': ini,
            'horario_fin': fin,
            'horario_texto': horario_completo,
        })

    return JsonResponse(datos, safe=False)

def entrenadores(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        print(request.POST)
        accion = request.POST.get('accion')

        try:

            # ======================
            # REGISTRAR
            # ======================
            if accion == 'registrar':

                dni = request.POST['dni']

                if models.Entrenadores.objects.filter(fk_personas__dni=dni).exists():
                    messages.error(request, "Ese DNI ya está registrado como entrenador")
                    return redirect('modulo_entrenadores')

                if models.Estudiantes.objects.filter(fk_personas__dni=dni).exists():
                    messages.error(
                        request,
                        "Esta persona ya está registrada como estudiante y no puede registrarse como entrenador."
                    )
                    return redirect('modulo_entrenadores')
                    
                if models.Personas.objects.filter(
                    dni=request.POST['dni']
                ).exists():
                    persona = models.Personas.objects.get(dni=request.POST['dni'])
                    foto = request.FILES.get('foto_entrenador')
                    foto_path = default_storage.save(f'entrenadores/{foto.name}', foto) if foto else ''
                    models.Entrenadores.objects.create(
                    fk_personas=persona,
                    telf_entrenador=request.POST['telefono_entrenador'],
                    foto_entrenador_url=foto_path,
                    fk_deportes_id=request.POST['deporte'],
                    sueldo_base=request.POST['sueldo_base']
                    )

                    messages.success(
                    request,
                    "Entrenador registrado correctamente."
                    )

                    return redirect('modulo_entrenadores')

                persona = models.Personas.objects.create(
                    dni=request.POST['dni'],
                    apellido_paterno=request.POST['apellido_paterno'],
                    apellido_materno=request.POST['apellido_materno'],
                    nombres=request.POST['nombres'],
                    fecha_nacimiento=request.POST['fecha_nacimiento'],
                    genero=request.POST['genero']
                )

                foto = request.FILES.get('foto_entrenador')
                foto_path = default_storage.save(f'entrenadores/{foto.name}', foto) if foto else ''
                models.Entrenadores.objects.create(
                    fk_personas=persona,
                    telf_entrenador=request.POST['telefono_entrenador'],
                    foto_entrenador_url=foto_path,
                    fk_deportes_id=request.POST['deporte'],
                    sueldo_base=request.POST['sueldo_base']
                )

                messages.success(
                    request,
                    "Entrenador registrado correctamente."
                )

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':

                entrenadores = models.Entrenadores.objects.select_related(
                    'fk_personas'
                ).get(
                    identrenadores=request.POST['edit_id']
                )

                persona = entrenadores.fk_personas

                # Validar DNI duplicado excluyendo al mismo registro
                if models.Personas.objects.filter(
                    dni=request.POST['dni']
                ).exclude(
                    idpersonas=persona.idpersonas
                ).exists():

                    messages.error(
                        request,
                        "Ya existe una persona con ese DNI."
                    )

                    return redirect('modulo_entrenadores')

                persona.dni = request.POST['dni']
                persona.apellido_paterno = request.POST['apellido_paterno']
                persona.apellido_materno = request.POST['apellido_materno']
                persona.nombres = request.POST['nombres']
                persona.fecha_nacimiento = request.POST['fecha_nacimiento']
                persona.genero = request.POST['genero']

                persona.save()

                entrenadores.telf_entrenador = request.POST['telefono_entrenador']
                foto = request.FILES.get('foto_entrenador')
                if foto:
                    entrenadores.foto_entrenador_url = default_storage.save(f'entrenadores/{foto.name}', foto)
                entrenadores.fk_deportes_id = request.POST['deporte']
                entrenadores.sueldo_base = request.POST['sueldo_base']

                entrenadores.save()

                messages.success(
                    request,
                    "Entrenador actualizado correctamente."
                )

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':

                entrenadores = models.Entrenadores.objects.get(
                    identrenadores=request.POST['id']
                )

                models.Asistencias.objects.filter(
                    fk_entrenadores=entrenadores
                    ).delete()

                entrenadores.delete()

                messages.success(
                    request,
                    "Entrenador eliminado correctamente."
                )

                return redirect('modulo_entrenadores')
            
        except Exception as e:
            import traceback
            traceback.print_exc()

            messages.error(
                request,
                f"Error: {e}"
            )

        return redirect('modulo_entrenadores')

    entrenadores_db = models.Entrenadores.objects.select_related('fk_personas').all()
    deportes_db = models.Deportes.objects.all()
 
    contexto = {
        'lista_entrenadores': entrenadores_db,
        'lista_deportes': deportes_db
    }

    return render(request, 'club/Administradores/administrador-entrenadores.html', contexto)


def categorias(request):
    if 'usuario_id' not in request.session:
        messages.warning(
            request,
            "Debes iniciar sesión para ver esta sección."
        )
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR
            # ======================
            if accion == 'registrar':

                categoria = request.POST.get('categoria', '').strip()

                if models.Categorias.objects.filter(
                    nom_categoria=categoria
                ).exists():
                    messages.error(
                        request,
                        "Categoría ya registrada anteriormente."
                    )
                    return redirect('modulo_categorias')

                # Validar edades
                try:
                    edad_min = int(request.POST.get('edad_minima', ''))
                    edad_max = int(request.POST.get('edad_maxima', ''))
                except (TypeError, ValueError):
                    messages.error(
                        request,
                        "Las edades deben ser números enteros."
                    )
                    return redirect('modulo_categorias')

                if edad_min < 0 or edad_max < 0:
                    messages.error(
                        request,
                        "Las edades no pueden ser negativas."
                    )
                    return redirect('modulo_categorias')

                if edad_min > edad_max:
                    messages.error(
                        request,
                        "La edad mínima no puede ser mayor que la edad máxima."
                    )
                    return redirect('modulo_categorias')

                models.Categorias.objects.create(
                    nom_categoria=categoria,
                    edad_min=edad_min,
                    edad_max=edad_max
                )

                messages.success(
                    request,
                    "Categoría registrada correctamente."
                )

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':

                categoria_obj = models.Categorias.objects.get(
                    idcategorias=request.POST['edit_id']
                )

                categoria = request.POST.get('categoria', '').strip()

                if models.Categorias.objects.filter(
                    nom_categoria=categoria
                ).exclude(
                    idcategorias=request.POST['edit_id']
                ).exists():
                    messages.error(
                        request,
                        "Ya existe esa categoría."
                    )
                    return redirect('modulo_categorias')

                # Validar edades
                try:
                    edad_min = int(request.POST.get('edad_minima', ''))
                    edad_max = int(request.POST.get('edad_maxima', ''))
                except (TypeError, ValueError):
                    messages.error(
                        request,
                        "Las edades deben ser números enteros."
                    )
                    return redirect('modulo_categorias')

                if edad_min < 0 or edad_max < 0:
                    messages.error(
                        request,
                        "Las edades no pueden ser negativas."
                    )
                    return redirect('modulo_categorias')

                if edad_min > edad_max:
                    messages.error(
                        request,
                        "La edad mínima no puede ser mayor que la edad máxima."
                    )
                    return redirect('modulo_categorias')

                categoria_obj.nom_categoria = categoria
                categoria_obj.edad_min = edad_min
                categoria_obj.edad_max = edad_max
                categoria_obj.save()

                messages.success(
                    request,
                    "Categoría actualizada correctamente."
                )

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':

                categoria_obj = models.Categorias.objects.get(
                    idcategorias=request.POST['id']
                )

                categoria_obj.delete()

                messages.success(
                    request,
                    "Categoría eliminada correctamente."
                )

                return redirect('modulo_categorias')

            else:
                messages.error(
                    request,
                    "La acción solicitada no es válida."
                )

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_categorias')

    categorias_db = models.Categorias.objects.all()
    contexto = {
        'lista_categorias': categorias_db
    }
    return render(
        request,
        'club/Administradores/administrador-categorias.html',
        contexto
    )


def deportes(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        
        print(request.POST)
        accion = request.POST.get('accion')

        try:

            if accion == 'registrar':

                deporte = request.POST['deporte']

                if models.Deportes.objects.filter(nom_deporte=deporte).exists():
                    messages.error(request, "Deporte ya registrado anteriomente")
                    return redirect('modulo_deportes')

                models.Deportes.objects.create(
                    nom_deporte=request.POST['deporte']
                )

                messages.success(
                    request,
                    "Deporte registrado correctamente."
                )

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':

                deportes = models.Deportes.objects.get(
                    iddeportes=request.POST['edit_id']
                )

                if models.Deportes.objects.filter(nom_deporte=request.POST['deporte']).exclude(iddeportes=request.POST['edit_id']).exists():

                    messages.error(
                        request,
                        "Ya existe ese deporte."
                    )

                    return redirect('modulo_deportes')

                deportes.nom_deporte = request.POST['deporte']

                deportes.save()

                messages.success(
                    request,
                    "Deporte actualizado correctamente."
                )

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':

                deportes = models.Deportes.objects.get(
                    iddeportes=request.POST['id']
                )

                deportes.delete()

                messages.success(
                    request,
                    "Deporte eliminado correctamente."
                )

                return redirect('modulo_deportes')
            
        except Exception as e:

            messages.error(
                request,
                f"Error: {e}"
            )

            return redirect('modulo_deportes')

    deportes_db = models.Deportes.objects.all()
 
    contexto = {
        'lista_deportes': deportes_db
    }

    return render(request, 'club/Administradores/administrador-deportes.html', contexto)


def turnos(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            if accion == 'registrar':
                nombre = request.POST['nom_turno']
                hora_inicio = request.POST.get('horario_inic')
                hora_fin = request.POST.get('horario_fin')

                if models.Turnos.objects.filter(nom_turno=nombre).exists():
                    messages.error(request, "Ese turno ya ha sido registrado.")
                    return redirect('modulo_turnos')

                dias_seleccionados = request.POST.getlist('dias_turno')

                if not dias_seleccionados:
                    messages.error(request, "Debes seleccionar al menos un día.")
                    return redirect('modulo_turnos')

                if not hora_inicio or not hora_fin:
                    messages.error(request, "Debes seleccionar la hora de inicio y fin.")
                    return redirect('modulo_turnos')

                inicio = datetime.strptime(hora_inicio, '%H:%M').time()
                fin = datetime.strptime(hora_fin, '%H:%M').time()

                if inicio >= fin:
                    messages.error(request, "La hora de inicio debe ser anterior a la hora de fin.")
                    return redirect('modulo_turnos')

                periodo_id = request.POST.get('periodo')
                if not periodo_id:
                    messages.error(request, "Selecciona el periodo al que pertenece este turno.")
                    return redirect('modulo_turnos')
                periodo = models.Periodos.objects.get(pk=periodo_id)

                models.Turnos.objects.create(
                    nom_turno=nombre,
                    dias_turno=', '.join(dias_seleccionados),
                    horario_inic=inicio,
                    horario_fin=fin,
                    fk_deportes_id=request.POST['deporte'],
                    fk_periodos=periodo,
                    fk_categorias_id=request.POST['categoria'],
                )

                messages.success(request, "Turno registrado correctamente.")

            elif accion == 'editar':
                turno = models.Turnos.objects.get(
                    idturnos=request.POST['edit_id']
                )

                nombre = request.POST['turno']
                hora_inicio = request.POST.get('horario_inic')
                hora_fin = request.POST.get('horario_fin')

                if models.Turnos.objects.filter(
                    nom_turno=nombre
                ).exclude(idturnos=turno.idturnos).exists():
                    messages.error(request, "Ya existe un turno con ese nombre.")
                    return redirect('modulo_turnos')

                dias_seleccionados = request.POST.getlist('dias_turno')

                if not dias_seleccionados:
                    messages.error(request, "Debes seleccionar al menos un día.")
                    return redirect('modulo_turnos')

                if not hora_inicio or not hora_fin:
                    messages.error(request, "Debes seleccionar la hora de inicio y fin.")
                    return redirect('modulo_turnos')

                inicio = datetime.strptime(hora_inicio, '%H:%M').time()
                fin = datetime.strptime(hora_fin, '%H:%M').time()

                if inicio >= fin:
                    messages.error(request, "La hora de inicio debe ser anterior a la hora de fin.")
                    return redirect('modulo_turnos')

                turno.nom_turno = nombre
                turno.dias_turno = ', '.join(dias_seleccionados)
                turno.horario_inic = inicio
                turno.horario_fin = fin
                turno.fk_deportes_id = request.POST['deporte']
                turno.fk_categorias_id = request.POST['categoria']
                turno.fk_periodos_id = request.POST['periodo']

                turno.save()

                messages.success(request, "Turno actualizado correctamente.")

            elif accion == 'eliminar':
                turno = models.Turnos.objects.get(
                    idturnos=request.POST['id']
                )

                turno.delete()
                messages.success(request, "Turno eliminado correctamente.")
                return redirect('modulo_turnos')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_turnos')

        return redirect('modulo_turnos')

    turnos_db = models.Turnos.objects.select_related(
        'fk_deportes',
        'fk_periodos',
        'fk_categorias'
    ).all()

    deportes_db = models.Deportes.objects.all()
    categorias_db = models.Categorias.objects.all()

    dias_semana = [
        'Lunes', 'Martes', 'Miércoles', 'Jueves',
        'Viernes', 'Sábado', 'Domingo'
    ]

    contexto = {
        'lista_turnos': turnos_db,
        'lista_deportes': deportes_db,
        'lista_periodos': models.Periodos.objects.all(),
        'lista_categorias': categorias_db,
        'dias_semana': dias_semana,
    }

    return render(
        request,
        'club/Administradores/administrador-turnos.html',
        contexto
    )


def matriculas(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')
        
        try:
            if accion == 'registrar':
                estudiante_id = request.POST.get('estudiante_id')
                turno_id = request.POST.get('turno_id')
                fecha_matricula = request.POST.get('fecha_matricula')

                estudiante = models.Estudiantes.objects.get(
                    idestudiantes=estudiante_id
                )

                turno = models.Turnos.objects.select_related(
                    'fk_periodos'
                ).get(idturnos=turno_id)

                periodo = turno.fk_periodos

                duplicada = models.Matriculas.objects.filter(
                    fk_estudiantes=estudiante,
                    fk_turnos__fk_periodos=periodo,
                    fk_turnos__fk_deportes=turno.fk_deportes,
                ).exists()
                if duplicada:
                    raise Exception('El estudiante ya está matriculado en este deporte durante ese periodo.')

                print("PERIODO:", periodo.nom_periodo)
                print("FECHA FIN:", periodo.fecha_fin)
                print("FECHA ACTUAL:", date.today())
                print("¿PERIODO VENCIDO?:", periodo.fecha_fin < date.today())
                
                # Impedir matrículas en periodos vencidos
                if periodo.fecha_fin < date.today():
                    raise Exception(
                        f"No se puede registrar la matrícula. "
                        f"El periodo '{periodo.nom_periodo}' ya finalizó "
                        f"el {periodo.fecha_fin.strftime('%d/%m/%Y')}."
                    )
                
                # Cálculo de categoría por edad
                nacimiento = estudiante.fk_personas.fecha_nacimiento
                if not nacimiento: raise Exception("El estudiante no tiene fecha de nacimiento.")
                hoy = date.today()
                edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))

                categoria_obj = models.Categorias.objects.filter(edad_min__lte=edad, edad_max__gte=edad).first()
                if not categoria_obj: raise Exception(f"Sin categoría para {edad} años.")
                
                models.Matriculas.objects.create(
                    fk_estudiantes=estudiante,
                    fk_turnos=turno,
                    fk_categorias=categoria_obj,
                    fecha_matricula=fecha_matricula,
                    monto_total=turno.fk_periodos.costo_matricula,         
                    estado_matricula='no validado'
                )
                messages.success(request, "Matrícula registrada con éxito.")
                return redirect('modulo_matriculas')

            elif accion == 'editar':
                id_mat = request.POST.get('id')
                estudiante_id = request.POST.get('estudiante_id')
                turno_id = request.POST.get('turno_id')
                fecha_matricula = request.POST.get('fecha_matricula')

                estudiante = models.Estudiantes.objects.get(idestudiantes=estudiante_id)
                turno = models.Turnos.objects.get(idturnos=turno_id)
                
                # Recalcular categoría
                nacimiento = estudiante.fk_personas.fecha_nacimiento
                hoy = date.today()
                edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                categoria_obj = models.Categorias.objects.filter(edad_min__lte=edad, edad_max__gte=edad).first()

                matricula = models.Matriculas.objects.get(idmatriculas=id_mat)
                if models.Matriculas.objects.filter(
                    fk_estudiantes=estudiante, fk_turnos__fk_periodos=turno.fk_periodos,
                    fk_turnos__fk_deportes=turno.fk_deportes
                ).exclude(pk=matricula.pk).exists():
                    raise Exception('Ya existe una matrícula para ese deporte y periodo.')
                matricula.fk_estudiantes = estudiante
                matricula.fk_turnos = turno
                if categoria_obj:
                    matricula.fk_categorias = categoria_obj
                matricula.fecha_matricula = fecha_matricula
                matricula.monto_total = turno.fk_periodos.costo_matricula
                matricula.save()

                messages.success(request, "Datos de la matrícula modificados con éxito.")
                return redirect('modulo_matriculas')

            elif accion == 'editar_estado':
                id_mat = request.POST.get('id')
                nuevo_estado = request.POST.get('estado_matricula')
                
                matricula = models.Matriculas.objects.get(idmatriculas=id_mat)
                matricula.estado_matricula = nuevo_estado
                matricula.save()

                messages.success(request, f"Estado de matrícula cambiado a '{nuevo_estado}' con éxito.")
                return redirect('modulo_matriculas')

            elif accion == 'eliminar':
                id_mat = request.POST.get('id')
                models.Matriculas.objects.get(idmatriculas=id_mat).delete()
                messages.success(request, "La matrícula ha sido eliminada correctamente.")
                return redirect('modulo_matriculas')

        except Exception as e:
            messages.error(request, f"Ocurrió un error: {e}")
            return redirect('modulo_matriculas')

    # --- Flujo GET ---
    # Traemos el periodo haciendo el salto relacional correcto: 'fk_turnos__fk_periodos'
    matriculas_db = models.Matriculas.objects.select_related(
        'fk_estudiantes__fk_personas', 
        'fk_turnos__fk_periodos', 
        'fk_categorias'
    ).all()

    turnos_disponibles = models.Turnos.objects.select_related(
        'fk_deportes',
        'fk_periodos'
    ).all()
    periodos_db = models.Periodos.objects.all()
    fecha_actual_iso = datetime.now().strftime('%Y-%m-%d')

    contexto = {
        'lista_matriculas': matriculas_db,
        'lista_turnos': turnos_disponibles,
        'lista_periodos': periodos_db,
        'fecha_hoy': fecha_actual_iso
    }
    return render(request, 'club/Administradores/administrador-matriculas.html', contexto)



def cargar_turnos_estudiante_ajax(request):
    estudiante_id = request.GET.get('estudiante_id')

    if not estudiante_id:
        return JsonResponse([], safe=False)

    try:
        estudiante = models.Estudiantes.objects.select_related(
            'fk_personas'
        ).get(idestudiantes=estudiante_id)

        nacimiento = estudiante.fk_personas.fecha_nacimiento

        if not nacimiento:
            return JsonResponse([], safe=False)

        hoy = date.today()
        edad = hoy.year - nacimiento.year - (
            (hoy.month, hoy.day) < (nacimiento.month, nacimiento.day)
        )

        # Buscar la categoría correspondiente a la edad
        categoria = models.Categorias.objects.filter(
            edad_min__lte=edad,
            edad_max__gte=edad
        ).first()

        if not categoria:
            return JsonResponse([], safe=False)

        # Buscar únicamente los turnos de esa categoría
        turnos = models.Turnos.objects.select_related(
            'fk_deportes',
            'fk_periodos',
            'fk_categorias'
        ).filter(
            fk_categorias=categoria
        ).order_by('nom_turno')

        data = []

        for turno in turnos:
            hora_inicio = turno.horario_inic.strftime('%H:%M') if turno.horario_inic else ''
            hora_fin = turno.horario_fin.strftime('%H:%M') if turno.horario_fin else ''

            data.append({
                'id': turno.idturnos,
                'texto': (
                    f"{turno.nom_turno} / "
                    f"{turno.fk_deportes.nom_deporte} / "
                    f"{hora_inicio} - {hora_fin}"
                ),
                'costo_matricula': str(turno.fk_periodos.costo_matricula),
                'periodo_id': turno.fk_periodos.idperiodos,
                'periodo_nombre': turno.fk_periodos.nom_periodo,
                'categoria_nombre': turno.fk_categorias.nom_categoria
            })

        return JsonResponse(data, safe=False)

    except models.Estudiantes.DoesNotExist:
        return JsonResponse([], safe=False)

    except Exception as e:
        print(f"Error al cargar turnos del estudiante: {e}")
        return JsonResponse([], safe=False)


def buscar_estudiante_ajax(request):
    """ Filtra estudiantes discriminando por DNI o Nombres según el combo selectivo """
    texto = request.GET.get('q', '').strip()
    tipo = request.GET.get('tipo', 'dni')
    resultados = []

    if len(texto) >= 2:
        filtro = Q()
        
        if tipo == 'dni':
            filtro = Q(fk_personas__dni__icontains=texto)
        else:
            # Separamos las palabras para buscar por nombre o apellidos
            palabras = texto.split()
            for palabra in palabras:
                filtro &= (
                    Q(fk_personas__nombres__icontains=palabra) |
                    Q(fk_personas__apellido_paterno__icontains=palabra) |
                    Q(fk_personas__apellido_materno__icontains=palabra)
                )
        
        try:
            # Consultamos trayendo la relación de la tabla Personas
            estudiantes = models.Estudiantes.objects.select_related('fk_personas').filter(filtro)[:8]
            
            for est in estudiantes:
                p = est.fk_personas
                
                # Guardamos los datos de forma segura en el diccionario
                resultados.append({
                    'id': est.idestudiantes,  # Usamos directamente el nombre de tu campo primario
                    'dni': p.dni,
                    'nombre_completo': f"{p.apellido_paterno} {p.apellido_materno}, {p.nombres}"
                })
        except Exception as e:
            # Si ocurre cualquier error interno, devolvemos el error en formato JSON en vez de colapsar con HTML
            return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse(resultados, safe=False)

def buscar_matriculas_ajax(request):
    """ Filtra las matrículas en tiempo real por Estudiante, DNI o Período (A través de Turno) """
    texto = request.GET.get('q', '').strip()
    
    # Se optimiza la consulta pidiendo también los datos del periodo adjunto al turno
    consulta = models.Matriculas.objects.select_related(
        'fk_estudiantes__fk_personas', 
        'fk_turnos__fk_periodos', 
        'fk_categorias'
    )

    if texto:
        palabras = texto.split()
        filtro = Q()
        for palabra in palabras:
            filtro &= (
                Q(fk_estudiantes__fk_personas__dni__icontains=palabra) |
                Q(fk_estudiantes__fk_personas__nombres__icontains=palabra) |
                Q(fk_estudiantes__fk_personas__apellido_paterno__icontains=palabra) |
                Q(fk_estudiantes__fk_personas__apellido_materno__icontains=palabra) |
                # 🌟 SOLUCIÓN: Buscamos en el nombre del periodo usando el camino relacional correcto
                Q(fk_turnos__fk_periodos__nom_periodo__icontains=palabra)
            )
        matriculas_filtradas = consulta.filter(filtro)
    else:
        matriculas_filtradas = consulta.all()

    datos = []
    for m in matriculas_filtradas:
        # 1. Validar Estudiante
        if m.fk_estudiantes and m.fk_estudiantes.fk_personas:
            p = m.fk_estudiantes.fk_personas
            nombre_estudiante = f"{p.apellido_paterno} {p.apellido_materno}, {p.nombres}"
            dni_estudiante = p.dni
        else:
            nombre_estudiante = "Estudiante no asignado"
            dni_estudiante = "-"

        # 2. Validar Turno
        turno_horario = f"{m.fk_turnos.nom_turno}" if m.fk_turnos else "-"

        # 3. Validar Categoría
        categoria_disciplina = m.fk_categorias.nom_categoria if m.fk_categorias else "-"

        # 4. Extraer Período de Forma Dinámica Real
        # Extrae el periodo usando la cadena de relaciones segura: Matrícula -> Turno -> Período
        if m.fk_turnos and m.fk_turnos.fk_periodos:
            periodo_texto = m.fk_turnos.fk_periodos.nom_periodo
        else:
            periodo_texto = "-"

        # 5. Formatear Fecha
        fecha_texto = m.fecha_matricula.strftime('%d/%m/%Y') if m.fecha_matricula else '-'

        datos.append({
            'id': m.idmatriculas,
            'dni': dni_estudiante,
            'estudiante': nombre_estudiante,
            'turno_horario': turno_horario,
            'categoria_disciplina': categoria_disciplina,
            'periodo': periodo_texto,  # ¡Ahora sí mostrará los datos reales de la BD!
            'fecha_matricula': fecha_texto,
            'monto': str(m.monto_total) if m.monto_total is not None else "0.00",
            'estado_pago': m.estado_matricula if m.estado_matricula else "Pendiente",
        })

    return JsonResponse(datos, safe=False)


def periodos(request):
    if 'usuario_id' not in request.session:
        messages.warning(
            request,
            "Debes iniciar sesión para ver esta sección."
        )
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            if accion in ['registrar', 'editar']:
                nombre = request.POST.get('nom_periodo', '').strip()
                fecha_inicio = request.POST.get('fecha_inicio', '')
                fecha_fin = request.POST.get('fecha_fin', '')

                try:
                    costo_matricula = Decimal(
                        request.POST.get('costo_matricula', '')
                    )
                    costo_mensualidad = Decimal(
                        request.POST.get('costo_mensualidad', '')
                    )
                except (InvalidOperation, TypeError):
                    messages.error(request, "Ingresa costos válidos.")
                    return redirect('modulo_periodos')

                if (
                    not nombre or not fecha_inicio or not fecha_fin
                    or costo_matricula < 0 or costo_mensualidad < 0
                ):
                    messages.error(
                        request,
                        "Completa todos los campos y verifica que los costos no sean negativos."
                    )
                    return redirect('modulo_periodos')

                if fecha_fin < fecha_inicio:
                    messages.error(
                        request,
                        "La fecha de fin no puede ser anterior a la fecha de inicio."
                    )
                    return redirect('modulo_periodos')

                if accion == 'registrar':
                    if models.Periodos.objects.filter(
                        nom_periodo=nombre
                    ).exists():
                        messages.error(
                            request,
                            "Ese periodo ya ha sido registrado."
                        )
                        return redirect('modulo_periodos')

                    models.Periodos.objects.create(
                        nom_periodo=nombre,
                        fecha_inicio=fecha_inicio,
                        fecha_fin=fecha_fin,
                        costo_matricula=costo_matricula,
                        costo_mensualidad=costo_mensualidad
                    )

                    messages.success(
                        request,
                        "Periodo registrado correctamente."
                    )

                else:
                    periodo_id = request.POST.get('edit_id')

                    periodo = models.Periodos.objects.get(
                        idperiodos=periodo_id
                    )

                    if models.Periodos.objects.filter(
                        nom_periodo=nombre
                    ).exclude(
                        idperiodos=periodo_id
                    ).exists():
                        messages.error(
                            request,
                            "Ya existe un periodo con ese nombre."
                        )
                        return redirect('modulo_periodos')

                    periodo.nom_periodo = nombre
                    periodo.fecha_inicio = fecha_inicio
                    periodo.fecha_fin = fecha_fin
                    periodo.costo_matricula = costo_matricula
                    periodo.costo_mensualidad = costo_mensualidad
                    periodo.save()

                    messages.success(
                        request,
                        "Periodo actualizado correctamente."
                    )

                return redirect('modulo_periodos')

            elif accion == 'eliminar':
                periodo = models.Periodos.objects.get(
                    idperiodos=request.POST['id']
                )
                periodo.delete()

                messages.success(
                    request,
                    "Periodo eliminado correctamente."
                )
                return redirect('modulo_periodos')

            else:
                messages.error(
                    request,
                    "La acción solicitada no es válida."
                )
                return redirect('modulo_periodos')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_periodos')

    periodos_db = models.Periodos.objects.all().order_by('-fecha_inicio')

    for p in periodos_db:
        print(
            p.nom_periodo,
            p.costo_matricula,
            p.costo_mensualidad
        )

    contexto = {
        'lista_periodos': periodos_db,
    }

    return render(
        request,
        'club/Administradores/administrador-periodos.html',
        contexto
    )



def buscar_periodos(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(nom_periodo__icontains=palabra)
        )

    periodos = models.Periodos.objects.filter(filtro).prefetch_related('turnos_set__fk_deportes').order_by('-fecha_inicio')

    datos = []
    for p in periodos:
        datos.append({
            'id': p.idperiodos,
            'nom_periodo': p.nom_periodo,
            # Cadenas legibles para pintarlas directo en los tags <td>
            'fecha_inicio_texto': p.fecha_inicio.strftime('%d/%m/%Y') if p.fecha_inicio else '-',
            'fecha_fin_texto': p.fecha_fin.strftime('%d/%m/%Y') if p.fecha_fin else '-',
            # Cadenas en formato ISO necesarias para poblar los inputs de tipo date al editar
            'fecha_inicio_iso': p.fecha_inicio.strftime('%Y-%m-%d') if p.fecha_inicio else '',
            'fecha_fin_iso': p.fecha_fin.strftime('%Y-%m-%d') if p.fecha_fin else '',
            'costo_matricula': str(p.costo_matricula),
            'costo_mensualidad': str(p.costo_mensualidad),
            'turnos_texto': ', '.join(f"{t.nom_turno} ({t.fk_deportes.nom_deporte})" for t in p.turnos_set.all()) or 'Sin turnos asignados',
        })

    return JsonResponse(datos, safe=False)

def materiales(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        print(request.POST)
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR
            # ======================
            if accion == 'registrar':
                nombre = request.POST['nom_material'].strip()
                cantidad = request.POST['cant_material']
                fecha_ingreso = request.POST['fechaing_material']

                if models.Materiales.objects.filter(nom_material=nombre).exists():
                    messages.error(request, "Ese material ya ha sido registrado.")
                    return redirect('modulo_materiales')

                models.Materiales.objects.create(
                    nom_material=nombre,
                    cant_material=cantidad,
                    fechaing_material=fecha_ingreso,
                )

                messages.success(request, "Material registrado correctamente.")
                return redirect('modulo_materiales')

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':
                material_id = request.POST['edit_id']
                nombre_nuevo = request.POST['nom_material'].strip()

                material = models.Materiales.objects.get(idmateriales=material_id)

                # Validar duplicados excluyendo el registro actual
                if models.Materiales.objects.filter(nom_material=nombre_nuevo).exclude(idmateriales=material_id).exists():
                    messages.error(request, "Ya existe un material con ese nombre.")
                    return redirect('modulo_materiales')

                material.nom_material = nombre_nuevo
                material.cant_material = request.POST['cant_material']
                material.fechaing_material = request.POST['fechaing_material']
                material.save()

                messages.success(request, "Material actualizado correctamente.")
                return redirect('modulo_materiales')

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':
                material = models.Materiales.objects.get(idmateriales=request.POST['id'])
                material.delete()

                messages.success(request, "Material eliminado correctamente.")
                return redirect('modulo_materiales')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_materiales')

    # Carga inicial del template
    materiales_db = models.Materiales.objects.all().order_by('-fechaing_material')

    contexto = {
        'lista_materiales': materiales_db,
    }
    return render(request, 'club/Administradores/administrador-materiales.html', contexto)


def buscar_materiales(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(nom_material__icontains=palabra)
        )

    materiales = models.Materiales.objects.filter(filtro).order_by('-fechaing_material')

    datos = []
    for m in materiales:
        datos.append({
            'id': m.idmateriales,
            'nom_material': m.nom_material,
            'cant_material': m.cant_material,
            # Cadena legible para pintarla directo en el <td>
            'fechaing_texto': m.fechaing_material.strftime('%d/%m/%Y') if m.fechaing_material else '-',
            # Cadena ISO necesaria para poblar el input type="date" al editar
            'fechaing_iso': m.fechaing_material.strftime('%Y-%m-%d') if m.fechaing_material else '',
        })

    return JsonResponse(datos, safe=False)

def entrenador_turno(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        print(request.POST)
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR (asignar turno)
            # ======================
            if accion == 'registrar':
                fk_entrenador = request.POST['fk_entrenadores']
                fk_turno = request.POST['fk_turnos']

                if models.EntrenadorTurno.objects.filter(
                    fk_entrenadores=fk_entrenador,
                    fk_turnos=fk_turno
                ).exists():
                    messages.error(request, "Ese entrenador ya tiene asignado ese turno.")
                    return redirect('modulo_entrenador_turno')

                models.EntrenadorTurno.objects.create(
                    fk_entrenadores_id=fk_entrenador,
                    fk_turnos_id=fk_turno,
                )

                messages.success(request, "Turno asignado correctamente.")
                return redirect('modulo_entrenador_turno')

            # ======================
            # EDITAR (cambiar la asignación)
            # ======================
            elif accion == 'editar':
                asignacion_id = request.POST['edit_id']
                fk_entrenador = request.POST['fk_entrenadores']
                fk_turno = request.POST['fk_turnos']

                if models.EntrenadorTurno.objects.filter(
                    fk_entrenadores=fk_entrenador,
                    fk_turnos=fk_turno
                ).exclude(identrenador_turno=asignacion_id).exists():
                    messages.error(request, "Ese entrenador ya tiene asignado ese turno.")
                    return redirect('modulo_entrenador_turno')

                asignacion = models.EntrenadorTurno.objects.get(identrenador_turno=asignacion_id)
                asignacion.fk_entrenadores_id = fk_entrenador
                asignacion.fk_turnos_id = fk_turno
                asignacion.save()

                messages.success(request, "Asignación actualizada correctamente.")
                return redirect('modulo_entrenador_turno')

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':
                asignacion = models.EntrenadorTurno.objects.get(identrenador_turno=request.POST['id'])
                asignacion.delete()

                messages.success(request, "Asignación eliminada correctamente.")
                return redirect('modulo_entrenador_turno')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_entrenador_turno')

    # Carga inicial del template
    asignaciones_db = models.EntrenadorTurno.objects.select_related(
        'fk_entrenadores__fk_personas',
        'fk_turnos__fk_deportes',
    ).all().order_by('fk_entrenadores')

    entrenadores_db = models.Entrenadores.objects.select_related('fk_personas').all()

    turnos_db = models.Turnos.objects.select_related(
        'fk_deportes'
    ).all()

    contexto = {
        'lista_asignaciones': asignaciones_db,
        'lista_entrenadores': entrenadores_db,
        'lista_turnos': turnos_db,
    }
    return render(request, 'club/Administradores/administrador-entrenador-turno.html', contexto)


def buscar_entrenador_turno(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(fk_entrenadores__fk_personas__nombres__icontains=palabra) |
            Q(fk_entrenadores__fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_entrenadores__fk_personas__apellido_materno__icontains=palabra) |
            Q(fk_turnos__nom_turno__icontains=palabra)
        )

    asignaciones = models.EntrenadorTurno.objects.select_related(
        'fk_entrenadores__fk_personas',
        'fk_turnos__fk_deportes',
    ).filter(filtro).order_by('fk_entrenadores')

    datos = []
    for a in asignaciones:
        entrenador = a.fk_entrenadores
        persona = entrenador.fk_personas
        turno = a.fk_turnos

        datos.append({
            'id': a.identrenador_turno,
            'nombre_entrenador': f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}",
            'fk_entrenadores_id': entrenador.identrenadores,
            'fk_turnos_id': turno.idturnos,
            'nom_turno': turno.nom_turno,
            'nom_deporte': turno.fk_deportes.nom_deporte,
            'dias_turno': turno.dias_turno or '-',
            'horario': f"{turno.horario_inic.strftime('%H:%M')} - {turno.horario_fin.strftime('%H:%M')}",
        })

    return JsonResponse(datos, safe=False)

def material_deporte(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        print(request.POST)
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR (asignar material a deporte)
            # ======================
            if accion == 'registrar':
                fk_deporte = request.POST['fk_deportes']
                fk_material = request.POST['fk_materiales']

                if models.DetalleDeporteMaterial.objects.filter(
                    fk_deportes=fk_deporte,
                    fk_materiales=fk_material
                ).exists():
                    messages.error(request, "Ese material ya está asignado a ese deporte.")
                    return redirect('modulo_material_deporte')

                models.DetalleDeporteMaterial.objects.create(
                    fk_deportes_id=fk_deporte,
                    fk_materiales_id=fk_material,
                )

                messages.success(request, "Material asignado correctamente.")
                return redirect('modulo_material_deporte')

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':
                detalle_id = request.POST['edit_id']
                fk_deporte = request.POST['fk_deportes']
                fk_material = request.POST['fk_materiales']

                if models.DetalleDeporteMaterial.objects.filter(
                    fk_deportes=fk_deporte,
                    fk_materiales=fk_material
                ).exclude(iddetalle_deporte_material=detalle_id).exists():
                    messages.error(request, "Ese material ya está asignado a ese deporte.")
                    return redirect('modulo_material_deporte')

                detalle = models.DetalleDeporteMaterial.objects.get(iddetalle_deporte_material=detalle_id)
                detalle.fk_deportes_id = fk_deporte
                detalle.fk_materiales_id = fk_material
                detalle.save()

                messages.success(request, "Asignación actualizada correctamente.")
                return redirect('modulo_material_deporte')

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':
                detalle = models.DetalleDeporteMaterial.objects.get(iddetalle_deporte_material=request.POST['id'])
                detalle.delete()

                messages.success(request, "Asignación eliminada correctamente.")
                return redirect('modulo_material_deporte')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_material_deporte')

    # Carga inicial del template
    asignaciones_db = models.DetalleDeporteMaterial.objects.select_related(
        'fk_deportes', 'fk_materiales'
    ).all().order_by('fk_deportes')

    deportes_db = models.Deportes.objects.all()
    materiales_db = models.Materiales.objects.all()

    contexto = {
        'lista_asignaciones': asignaciones_db,
        'lista_deportes': deportes_db,
        'lista_materiales': materiales_db,
    }
    return render(request, 'club/Administradores/administrador-material-deporte.html', contexto)


def buscar_material_deporte(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            Q(fk_deportes__nom_deporte__icontains=palabra) |
            Q(fk_materiales__nom_material__icontains=palabra)
        )

    asignaciones = models.DetalleDeporteMaterial.objects.select_related(
        'fk_deportes', 'fk_materiales'
    ).filter(filtro).order_by('fk_deportes')

    datos = []
    for a in asignaciones:
        datos.append({
            'id': a.iddetalle_deporte_material,
            'fk_deportes_id': a.fk_deportes.iddeportes,
            'fk_materiales_id': a.fk_materiales.idmateriales,
            'nom_deporte': a.fk_deportes.nom_deporte,
            'nom_material': a.fk_materiales.nom_material,
            'cant_material': a.fk_materiales.cant_material,
        })

    return JsonResponse(datos, safe=False)

def asistencia_entrenadores(request):
    if 'usuario_id' not in request.session or request.session.get('usuario_rol') != 'administrativo':
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR LISTA (pase de lista completo)
            # ======================
            if accion == 'registrar_lista':
                fecha = request.POST['fecha_asistencia']
                turno_id = request.POST['fk_turnos']
                entradas = json.loads(request.POST['entradas'])

                creados = 0
                actualizados = 0

                for entrada in entradas:
                    entrenador_id = entrada['fk_entrenadores']

                    _, creado = models.Asistencias.objects.update_or_create(
                        fk_entrenadores_id=entrenador_id,
                        fk_turnos_id=turno_id,
                        fecha_asistencia=fecha,
                        defaults={
                            'hora_asistencia': timezone.now().time(),
                            'fk_estado_asistencias_id': entrada['fk_estado_asistencias'],
                            'fk_estudiantes': None,
                            'rendimiento': entrada.get('rendimiento', ''),
                            'observacion': entrada.get('observacion', ''),
                        },
                    )
                    creados += int(creado)
                    actualizados += int(not creado)

                messages.success(request, f"Se registraron {creados} asistencias y se actualizaron {actualizados}.")
                return redirect('modulo_asistencia_entrenadores')

            # ======================
            # EDITAR (registro individual del historial)
            # ======================
            elif accion == 'editar':
                asistencia_id = request.POST['edit_id']
                asistencia = models.Asistencias.objects.get(idasistencia_estudiantes=asistencia_id)
                asistencia.fk_estado_asistencias_id = request.POST['fk_estado_asistencias']
                asistencia.rendimiento = request.POST.get('rendimiento', '')
                asistencia.observacion = request.POST.get('observacion', '')
                asistencia.save()

                messages.success(request, "Asistencia actualizada correctamente.")
                return redirect('modulo_asistencia_entrenadores')

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':
                asistencia = models.Asistencias.objects.get(idasistencia_estudiantes=request.POST['id'])
                asistencia.delete()

                messages.success(request, "Registro de asistencia eliminado.")
                return redirect('modulo_asistencia_entrenadores')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_asistencia_entrenadores')

    # Carga inicial del template
    turnos_db = models.Turnos.objects.select_related('fk_deportes').all()
    estados_db = models.EstadoAsistencias.objects.all()

    historial_db = models.Asistencias.objects.select_related(
        'fk_entrenadores__fk_personas', 'fk_turnos', 'fk_estado_asistencias'
    ).filter(fk_entrenadores__isnull=False).order_by('-fecha_asistencia', '-hora_asistencia')

    contexto = {
        'lista_turnos': turnos_db,
        'lista_estados': estados_db,
        'historial_asistencias': historial_db,
        'fecha_hoy': date.today().isoformat(),
    }
    return render(request, 'club/Administradores/administrador-asistencia-entrenadores.html', contexto)


def obtener_entrenadores_turno(request):
    """AJAX: devuelve los entrenadores asignados a un turno específico"""
    turno_id = request.GET.get('turno_id')

    asignaciones = models.EntrenadorTurno.objects.select_related(
        'fk_entrenadores__fk_personas'
    ).filter(fk_turnos=turno_id)

    datos = []
    for a in asignaciones:
        persona = a.fk_entrenadores.fk_personas
        datos.append({
            'fk_entrenadores': a.fk_entrenadores.identrenadores,
            'nombre_completo': f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}",
        })

    return JsonResponse(datos, safe=False)


def buscar_asistencia_entrenadores(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q(fk_entrenadores__isnull=False)
    for palabra in palabras:
        filtro &= (
            Q(fk_entrenadores__fk_personas__nombres__icontains=palabra) |
            Q(fk_entrenadores__fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_entrenadores__fk_personas__apellido_materno__icontains=palabra) |
            Q(fk_turnos__nom_turno__icontains=palabra) |
            Q(fk_estado_asistencias__nom_estado__icontains=palabra)
        )

    historial = models.Asistencias.objects.select_related(
        'fk_entrenadores__fk_personas', 'fk_turnos', 'fk_estado_asistencias'
    ).filter(filtro).order_by('-fecha_asistencia', '-hora_asistencia')

    datos = []
    for h in historial:
        persona = h.fk_entrenadores.fk_personas
        datos.append({
            'id': h.idasistencia_estudiantes,
            'nombre_entrenador': f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}",
            'nom_turno': h.fk_turnos.nom_turno,
            'fecha_texto': h.fecha_asistencia.strftime('%d/%m/%Y'),
            'estado': h.fk_estado_asistencias.nom_estado,
            'fk_estado_asistencias_id': h.fk_estado_asistencias.idestado_asistencias,
            'rendimiento': h.rendimiento or '',
            'observacion': h.observacion or '',
        })

    return JsonResponse(datos, safe=False)

def asistencia_estudiantes(request):
    if 'usuario_id' not in request.session or request.session.get('usuario_rol') != 'administrativo':
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR LISTA (pase de lista completo)
            # ======================
            if accion == 'registrar_lista':
                fecha = request.POST['fecha_asistencia']
                turno_id = request.POST['fk_turnos']
                entradas = json.loads(request.POST['entradas'])

                creados = 0
                actualizados = 0

                for entrada in entradas:
                    estudiante_id = entrada['fk_estudiantes']

                    _, creado = models.Asistencias.objects.update_or_create(
                        fk_estudiantes_id=estudiante_id,
                        fk_turnos_id=turno_id,
                        fecha_asistencia=fecha,
                        defaults={
                            'hora_asistencia': timezone.now().time(),
                            'fk_estado_asistencias_id': entrada['fk_estado_asistencias'],
                            'fk_entrenadores': None,
                            'rendimiento': entrada.get('rendimiento', ''),
                            'observacion': entrada.get('observacion', ''),
                        },
                    )
                    creados += int(creado)
                    actualizados += int(not creado)

                messages.success(request, f"Se registraron {creados} asistencias y se actualizaron {actualizados}.")
                return redirect('modulo_asistencia_estudiantes')

            # ======================
            # EDITAR
            # ======================
            elif accion == 'editar':
                asistencia_id = request.POST['edit_id']
                asistencia = models.Asistencias.objects.get(idasistencia_estudiantes=asistencia_id)
                asistencia.fk_estado_asistencias_id = request.POST['fk_estado_asistencias']
                asistencia.rendimiento = request.POST.get('rendimiento', '')
                asistencia.observacion = request.POST.get('observacion', '')
                asistencia.save()

                messages.success(request, "Asistencia actualizada correctamente.")
                return redirect('modulo_asistencia_estudiantes')

            # ======================
            # ELIMINAR
            # ======================
            elif accion == 'eliminar':
                asistencia = models.Asistencias.objects.get(idasistencia_estudiantes=request.POST['id'])
                asistencia.delete()

                messages.success(request, "Registro de asistencia eliminado.")
                return redirect('modulo_asistencia_estudiantes')

        except Exception as e:
            messages.error(request, f"Error: {e}")
            return redirect('modulo_asistencia_estudiantes')

    # Carga inicial del template
    turnos_db = models.Turnos.objects.select_related('fk_deportes').all()
    estados_db = models.EstadoAsistencias.objects.all()

    historial_db = models.Asistencias.objects.select_related(
        'fk_estudiantes__fk_personas', 'fk_turnos', 'fk_estado_asistencias'
    ).filter(fk_estudiantes__isnull=False).order_by('-fecha_asistencia', '-hora_asistencia')

    contexto = {
        'lista_turnos': turnos_db,
        'lista_estados': estados_db,
        'historial_asistencias': historial_db,
        'fecha_hoy': date.today().isoformat(),
    }
    return render(request, 'club/Administradores/administrador-asistencia-estudiantes.html', contexto)


def obtener_estudiantes_turno(request):
    """AJAX: devuelve los estudiantes matriculados (validados) en un turno específico"""
    turno_id = request.GET.get('turno_id')

    matriculas = models.Matriculas.objects.select_related(
        'fk_estudiantes__fk_personas'
    ).filter(fk_turnos=turno_id, estado_matricula='validado')

    datos = []
    vistos = set()  # evita duplicados si un estudiante tiene 2 matrículas en el mismo turno
    for m in matriculas:
        if m.fk_estudiantes.idestudiantes in vistos:
            continue
        vistos.add(m.fk_estudiantes.idestudiantes)

        persona = m.fk_estudiantes.fk_personas
        datos.append({
            'fk_estudiantes': m.fk_estudiantes.idestudiantes,
            'nombre_completo': f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}",
        })

    return JsonResponse(datos, safe=False)


def buscar_asistencia_estudiantes(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q(fk_estudiantes__isnull=False)
    for palabra in palabras:
        filtro &= (
            Q(fk_estudiantes__fk_personas__nombres__icontains=palabra) |
            Q(fk_estudiantes__fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_estudiantes__fk_personas__apellido_materno__icontains=palabra) |
            Q(fk_turnos__nom_turno__icontains=palabra) |
            Q(fk_estado_asistencias__nom_estado__icontains=palabra)
        )

    historial = models.Asistencias.objects.select_related(
        'fk_estudiantes__fk_personas', 'fk_turnos', 'fk_estado_asistencias'
    ).filter(filtro).order_by('-fecha_asistencia', '-hora_asistencia')

    datos = []
    for h in historial:
        persona = h.fk_estudiantes.fk_personas
        datos.append({
            'id': h.idasistencia_estudiantes,
            'nombre_estudiante': f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}",
            'nom_turno': h.fk_turnos.nom_turno,
            'fecha_texto': h.fecha_asistencia.strftime('%d/%m/%Y'),
            'estado': h.fk_estado_asistencias.nom_estado,
            'fk_estado_asistencias_id': h.fk_estado_asistencias.idestado_asistencias,
            'rendimiento': h.rendimiento or '',
            'observacion': h.observacion or '',
        })

    return JsonResponse(datos, safe=False)

def mi_cuenta(request):
    if 'usuario_id' not in request.session:
        return redirect('login_club')

    try:
        # CAMBIO AQUÍ: Agregamos "models." antes de Usuarios
        usuario_db = models.Usuarios.objects.get(idusuarios=request.session['usuario_id'])
    except models.Usuarios.DoesNotExist: # CAMBIO AQUÍ TAMBIÉN
        return redirect('login_club')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'cambiar_password':
            form = CambiarContrasenaForm(request.POST)
            if form.is_valid():
                password_actual = form.cleaned_data['password_actual']
                password_nueva = form.cleaned_data['password_nueva']

                if usuario_db.contrasena == password_actual:
                    usuario_db.contrasena = password_nueva
                    usuario_db.save()
                    messages.success(request, "¡Contraseña actualizada con éxito!")
                    return redirect('mi_cuenta')
                else:
                    messages.error(request, "La contraseña actual es incorrecta.")
            else:
                for error in form.non_field_errors():
                    messages.error(request, error)
    else:
        form = CambiarContrasenaForm()

    return render(request, 'club/mi_cuenta.html', {
        'usuario': usuario_db,
        'form': form
    })

def pagos_estudiantes(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')
    return render(request, 'club/Administradores/administrador-pagos-estudiantes.html')

def pagos_entrenadores(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')
    return render(request, 'club/Administradores/administrador-pagos-entrenadores.html')

def configuraciones(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')
    return render(request, 'club/Administradores/administrador-configuraciones.html')


def buscar_pagos_estudiantes(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()

    for palabra in palabras:
        filtro &= (
            Q(fk_matriculas__fk_estudiantes__fk_personas__nombres__icontains=palabra) |
            Q(fk_matriculas__fk_estudiantes__fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_matriculas__fk_estudiantes__fk_personas__apellido_materno__icontains=palabra) |
            Q(comprobante_nro__icontains=palabra) |
            Q(codigo_pago__icontains=palabra) |
            Q(estado_pago__icontains=palabra) |
            Q(fk_matriculas__fk_turnos__fk_deportes__nom_deporte__icontains=palabra) |
            Q(fk_periodos__nom_periodo__icontains=palabra) |
            Q(fk_concepto_pago__concepto_pago__icontains=palabra) |
            Q(fk_tipo_pago__tipo_pago__icontains=palabra)
        )

    pagos = models.PagoEstudiantes.objects.filter(filtro).select_related(
        'fk_matriculas__fk_estudiantes__fk_personas',
        'fk_matriculas__fk_turnos__fk_deportes',
        'fk_tipo_pago',
        'fk_concepto_pago',
        'fk_periodos'
    ).order_by('-fecha_pago', '-idpago_estudiantes')

    meses_nombres = {
        1: "Enero",
        2: "Febrero",
        3: "Marzo",
        4: "Abril",
        5: "Mayo",
        6: "Junio",
        7: "Julio",
        8: "Agosto",
        9: "Septiembre",
        10: "Octubre",
        11: "Noviembre",
        12: "Diciembre"
    }

    datos = []

    for p in pagos:
        persona = p.fk_matriculas.fk_estudiantes.fk_personas
        nom_completo = (
            f"{persona.nombres} "
            f"{persona.apellido_paterno} "
            f"{persona.apellido_materno}"
        ).strip()

        deporte = p.fk_matriculas.fk_turnos.fk_deportes.nom_deporte

        mes_txt = (
            meses_nombres.get(p.mes_correspondiente, "N/A")
            if p.mes_correspondiente
            else "N/A"
        )

        datos.append({
            'id': p.idpago_estudiantes,
            'estudiante': nom_completo,
            'deporte': deporte,

            # Código interno y comprobante
            'codigo_pago': p.codigo_pago or 'N/A',
            'comprobante': p.comprobante_nro or '',

            # Información económica
            'monto': str(p.monto_pago),

            # Fecha y estado
            'fecha': (
                p.fecha_pago.strftime('%d/%m/%Y %H:%M')
                if p.fecha_pago
                else 'N/A'
            ),
            'estado': p.estado_pago,

            # Tipo de pago
            'tipo_pago': p.fk_tipo_pago.tipo_pago,
            'id_tipo_pago': p.fk_tipo_pago.idtipo_pago,

            # Concepto
            'concepto': p.fk_concepto_pago.concepto_pago,
            'id_concepto_pago': p.fk_concepto_pago.idconcepto_pago,

            # Matrícula
            'id_matricula': p.fk_matriculas.idmatriculas,

            # Período académico
            'periodo': (
                p.fk_periodos.nom_periodo
                if p.fk_periodos
                else 'N/A'
            ),
            'id_periodo': (
                p.fk_periodos.idperiodos
                if p.fk_periodos
                else ''
            ),

            # Mes correspondiente
            'mes_num': p.mes_correspondiente,
            'mes_txt': mes_txt,
        })

    return JsonResponse(datos, safe=False)




def pagos_estudiantes(request):
    if 'usuario_id' not in request.session:
        messages.warning(
            request,
            "Debes iniciar sesión para ver esta sección."
        )
        return redirect('login')

    # Identifica si el concepto corresponde a matrícula o mensualidad.
    def clasificar_concepto(concepto):
        nombre = unicodedata.normalize(
            'NFD', concepto.concepto_pago
        )
        nombre = ''.join(
            c for c in nombre
            if unicodedata.category(c) != 'Mn'
        ).lower().strip()

        if 'matr' in nombre:
            return 'matricula'
        if 'mensual' in nombre:
            return 'mensualidad'
        return None

    # Valida si ya existe un pago equivalente.
    def pago_duplicado(matricula, periodo, clase, mes, excluir_id=None):
        pagos = models.PagoEstudiantes.objects.filter(
            fk_matriculas__fk_estudiantes_id=matricula.fk_estudiantes_id,
            fk_periodos_id=periodo.idperiodos,
            fk_matriculas__fk_turnos__fk_deportes_id=matricula.fk_turnos.fk_deportes_id
        ).select_related('fk_concepto_pago')

        if excluir_id is not None:
            pagos = pagos.exclude(
                idpago_estudiantes=excluir_id
            )

        for existente in pagos:
            clase_existente = clasificar_concepto(
                existente.fk_concepto_pago
            )

            if clase_existente != clase:
                continue

            if clase == 'matricula':
                return True

            if (
                clase == 'mensualidad'
                and existente.mes_correspondiente == mes
            ):
                return True

        return False

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            # Eliminar un pago existente.
            if accion == 'eliminar':
                pago = models.PagoEstudiantes.objects.get(
                    idpago_estudiantes=request.POST.get('id')
                )
                matricula_pago = pago.fk_matriculas
                pago.delete()
                matricula_pago.estado_matricula = 'validado' if matricula_pago.estado_actual == 'validado' else 'no validado'
                matricula_pago.save(update_fields=['estado_matricula'])

                messages.success(
                    request,
                    "Registro de pago eliminado del sistema."
                )
                return redirect('modulo_pagos_estudiantes')

            # Solo se aceptan estas acciones para registrar o editar.
            if accion not in ('registrar', 'editar'):
                messages.error(request, "La acción solicitada no es válida.")
                return redirect('modulo_pagos_estudiantes')

            # Obtener el registro actual si estamos editando.
            pago = None
            if accion == 'editar':
                pago = models.PagoEstudiantes.objects.get(
                    idpago_estudiantes=request.POST.get('edit_id')
                )

            # Validar campos obligatorios.
            comprobante = request.POST.get(
                'comprobante_nro', ''
            ).strip()

            if not comprobante:
                messages.error(
                    request,
                    "Ingresa el número de comprobante u operación."
                )
                return redirect('modulo_pagos_estudiantes')

            # El comprobante debe ser único.
            comprobantes = models.PagoEstudiantes.objects.filter(
                comprobante_nro=comprobante
            )
            if pago:
                comprobantes = comprobantes.exclude(
                    idpago_estudiantes=pago.idpago_estudiantes
                )

            if comprobantes.exists():
                messages.error(
                    request,
                    f"El comprobante '{comprobante}' ya está registrado."
                )
                return redirect('modulo_pagos_estudiantes')

            # Obtener matrícula, periodo y concepto seleccionados.
            matricula = models.Matriculas.objects.get(
                pk=request.POST.get('fk_matricula')
            )

            periodo = matricula.fk_turnos.fk_periodos

            concepto = models.ConceptoPago.objects.get(
                pk=request.POST.get('fk_concepto_pago')
            )

            tipo_pago = models.TipoPago.objects.get(
                pk=request.POST.get('fk_tipo_pago')
            )

            clase = clasificar_concepto(concepto)

            if clase is None:
                messages.error(
                    request,
                    "El concepto debe ser Matrícula o Mensualidad."
                )
                return redirect('modulo_pagos_estudiantes')

            # Los importes se establecen en el servidor.
            if clase == 'matricula':
                monto = periodo.costo_matricula

            elif clase == 'mensualidad':
                monto = periodo.costo_mensualidad

            else:
                messages.error(request, 'Concepto de pago no válido.')
                return redirect('modulo_pagos')

            # La matrícula no tiene mes; la mensualidad sí.
            mes_texto = request.POST.get(
                'mes_correspondiente', ''
            ).strip()

            if clase == 'matricula':
                mes = None
            else:
                try:
                    mes = int(mes_texto)
                    if mes < 1 or mes > 12:
                        raise ValueError
                except (ValueError, TypeError):
                    messages.error(
                        request,
                        "Selecciona un mes válido para la mensualidad."
                    )
                    return redirect('modulo_pagos_estudiantes')

            # Evitar duplicar matrícula o mensualidad.
            if pago_duplicado(
                matricula,
                periodo,
                clase,
                mes,
                excluir_id=(
                    pago.idpago_estudiantes if pago else None
                )
            ):
                if clase == 'matricula':
                    mensaje = (
                        "Este estudiante ya tiene un pago de matrícula "
                        "registrado para ese periodo."
                    )
                else:
                    mensaje = (
                        "Este estudiante ya tiene una mensualidad "
                        "registrada para ese mes y periodo."
                    )

                messages.error(request, mensaje)
                return redirect('modulo_pagos_estudiantes')

            # Estado permitido.
            estado = request.POST.get('estado_pago', '').strip() or 'validado'
            estados_validos = {
                'pendiente',
                'validado',
                'no validado'
            }

            if estado not in estados_validos:
                messages.error(
                    request,
                    "Selecciona un estado de pago válido."
                )
                return redirect('modulo_pagos_estudiantes')

            # Crear o actualizar el pago.
            if accion == 'registrar':
                codigo = (
                    f"PG-{timezone.now():%Y%m%d%H%M%S}-"
                    f"{uuid.uuid4().hex[:6].upper()}"
                )

                models.PagoEstudiantes.objects.create(
                    monto_pago=monto,
                    fecha_pago=timezone.now(),
                    fk_tipo_pago=tipo_pago,
                    fk_concepto_pago=concepto,
                    fk_matriculas=matricula,
                    fk_periodos=periodo,
                    mes_correspondiente=mes,
                    comprobante_nro=comprobante,
                    codigo_pago=codigo,
                    estado_pago=estado
                )
                if clase == 'matricula' and estado == 'validado':
                    matricula.estado_matricula = 'validado'
                    matricula.save(update_fields=['estado_matricula'])

                messages.success(
                    request,
                    f"Pago registrado correctamente. Código interno: {codigo}"
                )

            else:
                pago.monto_pago = monto
                pago.fk_tipo_pago = tipo_pago
                pago.fk_concepto_pago = concepto
                pago.fk_matriculas = matricula
                pago.fk_periodos = periodo
                pago.mes_correspondiente = mes
                pago.comprobante_nro = comprobante
                pago.estado_pago = estado
                pago.save()
                if clase == 'matricula':
                    matricula.estado_matricula = 'validado' if matricula.estado_actual == 'validado' else 'no validado'
                    matricula.save(update_fields=['estado_matricula'])

                messages.success(
                    request,
                    "El registro de pago se actualizó correctamente."
                )

        except models.Periodos.DoesNotExist:
            messages.error(
                request,
                "El periodo seleccionado no existe."
            )
        except models.Matriculas.DoesNotExist:
            messages.error(
                request,
                "La matrícula seleccionada no existe."
            )
        except models.ConceptoPago.DoesNotExist:
            messages.error(
                request,
                "El concepto de pago seleccionado no existe."
            )
        except models.TipoPago.DoesNotExist:
            messages.error(
                request,
                "El tipo de pago seleccionado no existe."
            )
        except models.PagoEstudiantes.DoesNotExist:
            messages.error(
                request,
                "El registro de pago solicitado no existe."
            )
        except (InvalidOperation, ValueError, TypeError):
            messages.error(
                request,
                "Revisa los datos ingresados e inténtalo nuevamente."
            )
        except Exception as e:
            # Registrar el detalle en la consola del servidor.
            print(f"Error en pagos_estudiantes: {e}")
            messages.error(
                request,
                "No se pudo procesar el pago. Verifica los datos e inténtalo nuevamente."
            )

        return redirect('modulo_pagos_estudiantes')

    # Cargar la tabla y los datos de los formularios.
    lista_pagos = (
        models.PagoEstudiantes.objects.all()
        .select_related(
            'fk_matriculas__fk_estudiantes__fk_personas',
            'fk_matriculas__fk_turnos__fk_deportes',
            'fk_tipo_pago',
            'fk_concepto_pago',
            'fk_periodos'
        )
        .order_by('-idpago_estudiantes')
    )

    tipos_pago = models.TipoPago.objects.all()
    conceptos = models.ConceptoPago.objects.all()
    periodos = models.Periodos.objects.all().order_by('-fecha_inicio')

    matriculas = (
        models.Matriculas.objects.all()
        .select_related(
            'fk_estudiantes__fk_personas',
            'fk_turnos__fk_deportes'
        )
    )

    contexto = {
        'lista_pagos': lista_pagos,
        'tipos_pago': tipos_pago,
        'conceptos': conceptos,
        'matriculas': matriculas,
        'periodos': periodos,
    }

    return render(
        request,
        'club/Administradores/administrador-pagos-estudiantes.html',
        contexto
    )


def buscar_matricula_ajax(request):
    if 'usuario_id' not in request.session:
        return JsonResponse({'error': 'No autorizado'}, status=403)

    criterio = request.GET.get('criterio', '')
    valor = request.GET.get('valor', '').strip()

    if not valor:
        return JsonResponse({'resultados': []})

    if criterio == 'dni':
        filtros = Q(
            fk_estudiantes__fk_personas__dni__icontains=valor
        )
    else:
        palabras = valor.split()
        filtros = Q()

        for palabra in palabras:
            filtros &= (
                Q(fk_estudiantes__fk_personas__nombres__icontains=palabra) |
                Q(fk_estudiantes__fk_personas__apellido_paterno__icontains=palabra) |
                Q(fk_estudiantes__fk_personas__apellido_materno__icontains=palabra)
            )

    matriculas_filtradas = (
        models.Matriculas.objects
        .filter(filtros)
        .select_related(
            'fk_estudiantes__fk_personas',
            'fk_turnos__fk_deportes',
            'fk_turnos__fk_periodos'
        )
        .distinct()[:10]
    )

    resultados = []

    for m in matriculas_filtradas:
        persona = m.fk_estudiantes.fk_personas
        deporte = m.fk_turnos.fk_deportes.nom_deporte
        periodo = m.fk_turnos.fk_periodos

        resultados.append({
            'id': m.idmatriculas,
            'nombre_completo': (
                f"{persona.nombres} "
                f"{persona.apellido_paterno} "
                f"{persona.apellido_materno}"
            ),
            'dni': persona.dni,
            'deporte': deporte,

            # Datos del periodo
            'periodo_id': periodo.idperiodos,
            'periodo_nombre': periodo.nom_periodo,

            # Costos del periodo
            'costo_matricula': str(periodo.costo_matricula),
            'costo_mensualidad': str(periodo.costo_mensualidad)
        })

    return JsonResponse({'resultados': resultados})


def buscar_pagos_entrenadores(request):
    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q()
    for palabra in palabras:
        filtro &= (
            # Búsqueda por datos personales del entrenador (tabla Personas)
            Q(fk_entrenadores__fk_personas__nombres__icontains=palabra) |
            Q(fk_entrenadores__fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_entrenadores__fk_personas__apellido_materno__icontains=palabra) |
            # Búsqueda por número de boleta o tipo de pago
            Q(nro_boletae__icontains=palabra) |
            Q(codigo_pago__icontains=palabra) |
            Q(fk_tipo_pago__tipo_pago__icontains=palabra)
        )

    pagos = models.EntrenadoresPagos.objects.filter(filtro).select_related(
        'fk_entrenadores__fk_personas',
        'fk_entrenadores__fk_deportes',
        'fk_tipo_pago'
    )

    datos = []
    for p in pagos:
        persona = p.fk_entrenadores.fk_personas
        nom_completo = f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}"
        deporte = p.fk_entrenadores.fk_deportes.nom_deporte

        datos.append({
            'id': p.identrenadores_pagos,
            'entrenador': nom_completo,
            'deporte': deporte,
            'sueldo_base': str(p.fk_entrenadores.sueldo_base), # <--- AGREGADO AQUÍ
            'monto': str(p.monto_pago), 
            'fecha': p.fecha_pago.strftime('%d/%m/%Y %H:%M'),
            'tipo_pago': p.fk_tipo_pago.tipo_pago,
            'id_tipo_pago': p.fk_tipo_pago.idtipo_pago,
            'id_entrenador': p.fk_entrenadores.identrenadores, # Ajustado a mayúscula si aplica
            'nro_boletaE': p.nro_boletae,
            'codigo_pago': p.codigo_pago or '',
        })

    return JsonResponse(datos, safe=False)

def pagos_entrenadores(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            # ======================
            # REGISTRAR PAGO
            # ======================
            if accion == 'registrar':
                boleta = request.POST.get('nro_boletaE', '').strip()
                entrenador_id = request.POST.get('fk_entrenador')
                mes_texto = request.POST.get('mes_pago') or date.today().strftime('%Y-%m')
                mes_pago = datetime.strptime(mes_texto, '%Y-%m').date().replace(day=1)
                if models.EntrenadoresPagos.objects.filter(fk_entrenadores_id=entrenador_id, mes_pago=mes_pago).exists():
                    messages.error(request, 'Ya existe un pago registrado para ese entrenador y mes.')
                    return redirect('modulo_pagos_entrenadores')
                entrenador = models.Entrenadores.objects.get(pk=entrenador_id)
                monto_calculado = entrenador.sueldo_base
                
                if models.EntrenadoresPagos.objects.filter(nro_boletae=boleta).exists():
                    messages.error(request, f"El número de boleta '{boleta}' ya fue registrado anteriormente.")
                    return redirect('modulo_pagos_entrenadores')

                models.EntrenadoresPagos.objects.create(
                    monto_pago=monto_calculado,
                    fecha_pago=timezone.now(),
                    nro_boletae=boleta,
                    fk_tipo_pago_id=request.POST['fk_tipo_pago'],      
                    fk_entrenadores=entrenador,
                    mes_pago=mes_pago,
                    codigo_pago=f"ENT-{mes_pago:%Y%m}-{uuid.uuid4().hex[:8].upper()}"
                )
                messages.success(request, "Pago a entrenador registrado correctamente.")
                return redirect('modulo_pagos_entrenadores') # Redirección para limpiar el flujo POST

            # ======================
            # EDITAR PAGO
            # ======================
            elif accion == 'editar':
                edit_id = request.POST.get('edit_id')
                
                try:
                    pago = models.EntrenadoresPagos.objects.get(identrenadores_pagos=edit_id)
                except models.EntrenadoresPagos.DoesNotExist:
                    messages.error(request, f"El pago con ID '{edit_id}' no existe o no fue enviado correctamente.")
                    return redirect('modulo_pagos_entrenadores')

                boleta = request.POST.get('nro_boletaE', '').strip()

                if models.EntrenadoresPagos.objects.filter(nro_boletae=boleta).exclude(identrenadores_pagos=pago.identrenadores_pagos).exists():
                    messages.error(request, f"La boleta '{boleta}' ya está asignada a otro pago.")
                    return redirect('modulo_pagos_entrenadores')

                nuevo_entrenador = models.Entrenadores.objects.get(pk=request.POST['fk_entrenador'])
                pago.monto_pago = nuevo_entrenador.sueldo_base
                pago.nro_boletae = boleta
                pago.fk_tipo_pago_id = request.POST['fk_tipo_pago']
                pago.fk_entrenadores = nuevo_entrenador
                
                pago.save()
                messages.success(request, "El registro de pago al entrenador ha sido actualizado.")
                return redirect('modulo_pagos_entrenadores') # Redirección para limpiar el flujo POST

        except Exception as e:
            messages.error(request, f"Ocurrió un error inesperado: {str(e)}")
            return redirect('modulo_pagos_entrenadores')
            
    # ================================================================
    # FLUJO GET: Aquí es donde traemos los datos para renderizar la página
    # ================================================================
    # Usamos select_related para traer los datos relacionados de un solo golpe (optimiza tu BD)
    lista_pagos = models.EntrenadoresPagos.objects.all().select_related(
        'fk_entrenadores__fk_personas', 
        'fk_entrenadores__fk_deportes', 
        'fk_tipo_pago'
    )
    
    entrenadores = models.Entrenadores.objects.all().select_related('fk_personas', 'fk_deportes')
    
    # NOTA: Cambia 'TipoPago' por el nombre exacto de tu modelo de tipos de pago si varía
    tipos_pago = models.TipoPago.objects.all() 

    # Empaquetamos todo en el contexto
    context = {
        'lista_pagos': lista_pagos,
        'entrenadores': entrenadores,
        'tipos_pago': tipos_pago,
        'fecha_hoy': date.today().isoformat(),
    }

    # Enviamos el contexto al HTML
    return render(request, 'club/Administradores/administrador-pagos-entrenadores.html', context)

def configuraciones_sistema(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para acceder al sistema.")
        return redirect('login')
        
    return render(request, 'club/configuraciones.html')


def gestion_usuarios(request):
    if 'usuario_id' not in request.session or request.session.get('usuario_rol') != 'administrativo':
        messages.error(request, 'Solo el administrador puede gestionar las cuentas.')
        return redirect('login')
    if request.method == 'POST':
        try:
            cuenta = models.Usuarios.objects.get(pk=request.POST.get('id'))
            accion = request.POST.get('accion')
            if accion == 'editar':
                nuevo_usuario = request.POST.get('usuario', '').strip()
                nuevo_rol = request.POST.get('rol', '')
                if not nuevo_usuario or models.Usuarios.objects.filter(usuario=nuevo_usuario).exclude(pk=cuenta.pk).exists():
                    raise ValueError('El nombre de usuario está vacío o ya está en uso.')
                if nuevo_rol not in dict(models.Usuarios.ROL_CHOICES):
                    raise ValueError('Selecciona un rol válido.')
                nuevo_estado = request.POST.get('estado', cuenta.estado)
                if nuevo_estado not in dict(models.Usuarios.ESTADO_CHOICES):
                    raise ValueError('Selecciona un estado válido.')
                cuenta.usuario = nuevo_usuario
                cuenta.rol = nuevo_rol
                cuenta.estado = nuevo_estado
                cuenta.save()
                messages.success(request, 'Cuenta actualizada.')
            elif accion == 'contrasena':
                password = request.POST.get('contrasena', '')
                if len(password) < 8:
                    raise ValueError('La contraseña debe tener al menos 8 caracteres.')
                cuenta.set_password(password)
                cuenta.save(update_fields=['contrasena'])
                messages.success(request, 'Contraseña actualizada.')
            else:
                raise ValueError('Acción no reconocida.')
        except (models.Usuarios.DoesNotExist, ValueError) as exc:
            messages.error(request, str(exc))
        return redirect('modulo_usuarios')
    cuentas = models.Usuarios.objects.select_related('fk_personas').order_by('rol', 'usuario')
    return render(request, 'club/Administradores/administrador-usuarios.html', {'cuentas': cuentas, 'roles': models.Usuarios.ROL_CHOICES, 'estados': models.Usuarios.ESTADO_CHOICES})


def auditoria(request):
    if 'usuario_id' not in request.session or request.session.get('usuario_rol') != 'administrativo':
        messages.error(request, 'Solo el administrador puede consultar la auditoría.')
        return redirect('login')
    registros = models.Auditorias.objects.order_by('-fecha', '-idauditorias')
    return render(request, 'club/Administradores/administrador-auditoria.html', {'registros': registros})

def entrenador_asistencia_estudiantes(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    # 1. Identificar al entrenador conectado
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        messages.error(request, "No se encontró el perfil de entrenador.")
        return redirect('login')

    # Obtener los IDs de los turnos asignados a este entrenador
    turnos_ids = models.EntrenadorTurno.objects.filter(
        fk_entrenadores=identrenador
    ).values_list('fk_turnos_id', flat=True)

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion in ('editar', 'eliminar'):
            messages.error(request, 'Las asistencias registradas no se pueden editar ni eliminar.')
            return redirect('entrenador_asistencia_estudiantes')

        try:
            # ==========================================
            # REGISTRAR LISTA (Pase de lista completo)
            # ==========================================
            if accion == 'registrar_lista':
                fecha = request.POST['fecha_asistencia']
                turno_id = int(request.POST['fk_turnos'])
                entradas = json.loads(request.POST['entradas'])

                # Seguridad: Validar que el turno pertenezca al entrenador
                if turno_id not in turnos_ids:
                    messages.error(request, "No tienes permisos para registrar asistencia en este turno.")
                    return redirect('entrenador_asistencia_estudiantes')
                _validar_ventana_asistencia(models.Turnos.objects.get(pk=turno_id), fecha)

                creados = 0
                omitidos = 0

                for entrada in entradas:
                    estudiante_id = entrada['fk_estudiantes']

                    if models.Asistencias.objects.filter(
                        fk_estudiantes=estudiante_id,
                        fk_turnos=turno_id,
                        fecha_asistencia=fecha
                    ).exists():
                        omitidos += 1
                        continue

                    models.Asistencias.objects.create(
                        fecha_asistencia=fecha,
                        hora_asistencia=timezone.now().time(),
                        fk_estado_asistencias_id=entrada['fk_estado_asistencias'],
                        fk_estudiantes_id=estudiante_id,
                        fk_entrenadores=entrenador,  # Guardamos qué entrenador pasó la lista
                        fk_turnos_id=turno_id,
                        rendimiento=entrada.get('rendimiento', ''),
                        observacion=entrada.get('observacion', ''),
                    )
                    creados += 1

                if omitidos > 0:
                    messages.warning(request, f"Se registraron {creados} asistencias. {omitidos} ya existían para esa fecha y turno.")
                else:
                    messages.success(request, f"Se registraron {creados} asistencias correctamente.")
                return redirect('entrenador_asistencia_estudiantes')

            # ==========================================
            # EDITAR ASISTENCIA
            # ==========================================
            elif accion == 'editar':
                asistencia_id = request.POST['edit_id']
                # Seguridad: Solo editar si pertenece a uno de sus turnos
                asistencia = models.Asistencias.objects.get(
                    idasistencia_estudiantes=asistencia_id, 
                    fk_turnos_id__in=turnos_ids
                )
                asistencia.fk_estado_asistencias_id = request.POST['fk_estado_asistencias']
                asistencia.rendimiento = request.POST.get('rendimiento', '')
                asistencia.observacion = request.POST.get('observacion', '')
                asistencia.save()

                messages.success(request, "Asistencia actualizada correctamente.")
                return redirect('entrenador_asistencia_estudiantes')

            # ==========================================
            # ELIMINAR ASISTENCIA
            # ==========================================
            elif accion == 'eliminar':
                asistencia = models.Asistencias.objects.get(
                    idasistencia_estudiantes=request.POST['id'], 
                    fk_turnos_id__in=turnos_ids
                )
                asistencia.delete()

                messages.success(request, "Registro de asistencia eliminado.")
                return redirect('entrenador_asistencia_estudiantes')

        except Exception as e:
            messages.error(request, f"Error en la operación: {e}")
            return redirect('entrenador_asistencia_estudiantes')

    # Carga inicial del template (Filtrado solo para el entrenador)
    turnos_db = models.Turnos.objects.filter(
        idturnos__in=turnos_ids
    ).select_related('fk_deportes')
    estados_db = models.EstadoAsistencias.objects.all()

    historial_db = models.Asistencias.objects.select_related(
        'fk_estudiantes__fk_personas', 'fk_turnos', 'fk_estado_asistencias'
    ).filter(
        fk_estudiantes__isnull=False, 
        fk_turnos_id__in=turnos_ids
    ).order_by('-fecha_asistencia', '-hora_asistencia')

    contexto = {
        'lista_turnos': turnos_db,
        'lista_estados': estados_db,
        'historial_asistencias': historial_db,
        'fecha_hoy': date.today().isoformat(),
    }
    return render(request, 'club/Entrenadores/entrenador-asistencia-estudiantes.html', contexto)


def buscar_asistencia_entrenador(request):
    """Buscador asíncrono limitado al historial del entrenador conectado"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        turnos_ids = models.EntrenadorTurno.objects.filter(
            fk_entrenadores=entrenador.identrenadores
        ).values_list('fk_turnos_id', flat=True)
    except models.Entrenadores.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    # El filtro base obliga a que pertenezca a sus turnos asignados
    filtro = Q(fk_estudiantes__isnull=False, fk_turnos_id__in=turnos_ids)
    
    for palabra in palabras:
        filtro &= (
            Q(fk_estudiantes__fk_personas__nombres__icontains=palabra) |
            Q(fk_estudiantes__fk_personas__apellido_paterno__icontains=palabra) |
            Q(fk_estudiantes__fk_personas__apellido_materno__icontains=palabra) |
            Q(fk_turnos__nom_turno__icontains=palabra) |
            Q(fk_estado_asistencias__nom_estado__icontains=palabra)
        )

    historial = models.Asistencias.objects.select_related(
        'fk_estudiantes__fk_personas', 'fk_turnos', 'fk_estado_asistencias'
    ).filter(filtro).order_by('-fecha_asistencia', '-hora_asistencia')

    datos = []
    for h in historial:
        persona = h.fk_estudiantes.fk_personas
        datos.append({
            'id': h.idasistencia_estudiantes,
            'nombre_estudiante': f"{persona.nombres} {persona.apellido_paterno} {persona.apellido_materno}",
            'nom_turno': h.fk_turnos.nom_turno,
            'fecha_texto': h.fecha_asistencia.strftime('%d/%m/%Y'),
            'estado': h.fk_estado_asistencias.nom_estado,
            'fk_estado_asistencias_id': h.fk_estado_asistencias.idestado_asistencias,
            'rendimiento': h.rendimiento or '',
            'observacion': h.observacion or '',
        })

    return JsonResponse(datos, safe=False)


def obtener_estudiantes_turno_entrenador(request):
    """Retorna los estudiantes matriculados en un turno específico (Verificando propiedad)"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    turno_id = request.GET.get('turno_id')
    usuario_id = request.session['usuario_id']

    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        # Verificamos si el entrenador realmente tiene asignado este turno
        tiene_permiso = models.EntrenadorTurno.objects.filter(
            fk_entrenadores=entrenador.identrenadores, 
            fk_turnos_id=turno_id
        ).exists()

        if not tiene_permiso:
            return JsonResponse([], safe=False)

        # Buscamos a los estudiantes mediante las Matrículas activas en dicho turno
        matriculas = models.Matriculas.objects.filter(
            fk_turnos_id=turno_id,
            estado_matricula='validado',
            fk_turnos__fk_periodos__fecha_fin__gte=date.today(),
        ).select_related('fk_estudiantes__fk_personas')

        datos = []
        for m in matriculas:
            p = m.fk_estudiantes.fk_personas
            datos.append({
                'fk_estudiantes': m.fk_estudiantes.idestudiantes,
                'nombre_completo': f"{p.apellido_paterno} {p.apellido_materno}, {p.nombres}"
            })
        return JsonResponse(datos, safe=False)

    except Exception:
        return JsonResponse([], safe=False)
    
def entrenador_mi_asistencia(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    # Identificar al entrenador conectado
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        messages.error(request, "No se encontró el perfil de entrenador.")
        return redirect('login')

    # Obtener el historial de asistencias del propio entrenador
    # Filtramos donde fk_estudiantes sea null para asegurarnos de que es la asistencia del docente
    historial_propio = models.Asistencias.objects.select_related(
        'fk_turnos', 'fk_estado_asistencias'
    ).filter(
        fk_entrenadores=identrenador,
        fk_estudiantes__isnull=True
    ).order_by('-fecha_asistencia', '-hora_asistencia')

    contexto = {
        'historial_asistencias': historial_propio,
    }
    return render(request, 'club/Entrenadores/entrenador-mi-asistencia.html', contexto)


def buscar_mi_asistencia_entrenador(request):
    """Buscador asíncrono para el propio historial de asistencia del entrenador"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    # Filtro base: asistencia propia del entrenador
    filtro = Q(fk_entrenadores=identrenador, fk_estudiantes__isnull=True)
    
    for palabra in palabras:
        filtro &= (
            Q(fk_turnos__nom_turno__icontains=palabra) |
            Q(fk_estado_asistencias__nom_estado__icontains=palabra)
        )

    historial = models.Asistencias.objects.select_related(
        'fk_turnos', 'fk_estado_asistencias'
    ).filter(filtro).order_by('-fecha_asistencia', '-hora_asistencia')

    datos = []
    for h in historial:
        datos.append({
            'nom_turno': h.fk_turnos.nom_turno if h.fk_turnos else 'General / Administrativo',
            'fecha_texto': h.fecha_asistencia.strftime('%d/%m/%Y'),
            'hora_texto': h.hora_asistencia.strftime('%H:%M') if h.hora_asistencia else '-',
            'estado': h.fk_estado_asistencias.nom_estado,
            'observacion': h.observacion or '-',
        })

    return JsonResponse(datos, safe=False)

def entrenador_mis_horarios(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        messages.error(request, "No se encontró el perfil de entrenador.")
        return redirect('login')

    turnos_asignados = models.EntrenadorTurno.objects.select_related(
        'fk_turnos__fk_deportes'
    ).filter(
        fk_entrenadores=identrenador
    ).order_by('fk_turnos__horario_inic')

    contexto = {
        'turnos_asignados': turnos_asignados,
    }
    return render(request, 'club/Entrenadores/entrenador-mis-horarios.html', contexto)


def buscar_mis_horarios_entrenador(request):
    """Buscador asíncrono corrigiendo las relaciones de campos"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q(fk_entrenadores=identrenador)
    for palabra in palabras:
        filtro &= (
            Q(fk_turnos__nom_turno__icontains=palabra) |
            Q(fk_turnos__dias_turno__icontains=palabra)  # Usamos dias_turno que sí existe según las opciones
        )

    turnos = models.Entrenadorturno.objects.select_related(
        'fk_turnos__fk_deportes'
    ).filter(filtro).order_by('fk_turnos__horario_inic')

    datos = []
    for t in turnos:
        if t.fk_turnos:
            datos.append({
                'nom_turno': t.fk_turnos.nom_turno,
                'deporte': t.fk_turnos.fk_deportes.nom_deporte if t.fk_turnos.fk_deportes else '-',
                'hora_inicio': t.fk_turnos.horario_inic.strftime('%H:%M') if t.fk_turnos.horario_inic else '-',
                'hora_fin': t.fk_turnos.horario_fin.strftime('%H:%M') if t.fk_turnos.horario_fin else '-',
                'dias': t.fk_turnos.dias_turno or '-',
            })

    return JsonResponse(datos, safe=False)

def entrenador_mis_categorias(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        messages.error(request, "No se encontró el perfil de entrenador.")
        return redirect('login')

    # Corrección: Eliminamos la descripción inexistente de la consulta values()
    categorias_asignadas = models.EntrenadorTurno.objects.filter(
        fk_entrenadores=identrenador,
        fk_turnos__fk_deportes__isnull=False
    ).values(
        'fk_turnos__fk_deportes__iddeportes',
        'fk_turnos__fk_deportes__nom_deporte'
    ).distinct().order_by('fk_turnos__fk_deportes__nom_deporte')

    contexto = {
        'categorias_asignadas': categorias_asignadas,
    }
    return render(request, 'club/Entrenadores/entrenador-mis-categorias.html', contexto)


def buscar_mis_categorias_entrenador(request):
    """Buscador asíncrono corregido sin el campo descripción"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q(fk_entrenadores=identrenador, fk_turnos__fk_deportes__isnull=False)
    for palabra in palabras:
        filtro &= Q(fk_turnos__fk_deportes__nom_deporte__icontains=palabra)

    categorias = models.EntrenadorTurno.objects.filter(filtro).values(
        'fk_turnos__fk_deportes__nom_deporte'
    ).distinct().order_by('fk_turnos__fk_deportes__nom_deporte')

    datos = []
    for c in categorias:
        datos.append({
            'nom_deporte': c['fk_turnos__fk_deportes__nom_deporte'],
        })

    return JsonResponse(datos, safe=False)

def entrenador_mis_honorarios(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver esta sección.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        # Traemos el perfil del entrenador con su sueldo base
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        messages.error(request, "No se encontró el perfil de entrenador.")
        return redirect('login')

    # Consultamos los pagos históricos usando tu tabla real 'EntrenadoresPagos'
    mis_pagos = models.EntrenadoresPagos.objects.select_related('fk_tipo_pago').filter(
        fk_entrenadores=identrenador
    ).order_by('-fecha_pago')

    contexto = {
        'entrenador': entrenador,
        'mis_pagos': mis_pagos,
    }
    return render(request, 'club/Entrenadores/entrenador-mis-honorarios.html', contexto)


def buscar_mis_honorarios_entrenador(request):
    """Buscador asíncrono adaptado a la tabla entrenadores_pagos"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        entrenador = models.Entrenadores.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        identrenador = entrenador.identrenadores
    except models.Entrenadores.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q(fk_entrenadores=identrenador)
    for palabra in palabras:
        filtro &= (
            Q(nro_boletae__icontains=palabra) |
            Q(fk_tipo_pago__nom_tipo__icontains=palabra)  # Cambia 'nom_tipo' si tu tabla TipoPago usa otro campo para el nombre
        )

    pagos = models.EntrenadoresPagos.objects.select_related('fk_tipo_pago').filter(filtro).order_by('-fecha_pago')

    datos = []
    for p in pagos:
        # Asumimos que TipoPago tiene un campo para su descripción/nombre. Si se llama diferente, ajústalo aquí.
        tipo_pago_nombre = p.fk_tipo_pago.nom_tipo if hasattr(p.fk_tipo_pago, 'nom_tipo') else str(p.fk_tipo_pago)
        
        datos.append({
            'nro_boleta': p.nro_boletae,
            'monto': str(p.monto_pago),
            'fecha_pago': p.fecha_pago.strftime('%d/%m/%Y %H:%M') if p.fecha_pago else '-',
            'tipo_pago': tipo_pago_nombre,
        })

    return JsonResponse(datos, safe=False)

def estudiante_dashboard(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ingresar al portal.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        # Identificar al estudiante mediante el usuario en sesión
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        messages.error(request, "No se encontró un perfil de estudiante asociado a esta cuenta.")
        return redirect('login')

    # 1. Obtener Matrícula Activa (si existe)
    # Ajusta 'Matriculas' o el campo de estado si varía en tu base de datos
    matricula_activa = models.Matriculas.objects.filter(
        fk_estudiantes=idestudiante
    ).order_by('-idmatriculas').first()

    # 2. Resumen de Asistencias del Alumno
    # Contamos cuántas veces ha asistido vs el total
    total_asistencias = models.Asistencias.objects.filter(fk_estudiantes=idestudiante).count()
    
    # Contamos tanto si contiene 'asist' como si contiene 'presen'
    asistió_count = models.Asistencias.objects.filter(
        fk_estudiantes=idestudiante
    ).filter(
        Q(fk_estado_asistencias__nom_estado__icontains='asist') |
        Q(fk_estado_asistencias__nom_estado__icontains='presen')
    ).count()

    porcentaje_asistencia = 0
    if total_asistencias > 0:
        porcentaje_asistencia = round((asistió_count / total_asistencias) * 100)

    # 3. Obtener el Horario/Turno del alumno (vía Matrícula)
    turno_alumno = None
    if matricula_activa and hasattr(matricula_activa, 'fk_turnos'):
        turno_alumno = matricula_activa.fk_turnos

    # 4. Verificar si tiene deudas o pagos registrados (Simulación o lectura según tu tabla de pagos de alumnos)
    # Si tienes una tabla PagosEstudiantes puedes contar los pendientes aquí.

    contexto = {
        'estudiante': estudiante,
        'matricula': matricula_activa,
        'porcentaje_asistencia': porcentaje_asistencia,
        'total_asistencias': total_asistencias,
        'turno': turno_alumno,
    }
    return render(request, 'club/Estudiantes/estudiante-dashboard.html', contexto)

def mis_asistencias_estudiante(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver tus asistencias.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        messages.error(request, "No se encontró el perfil de estudiante.")
        return redirect('login')

    # Ajustado con los campos reales: fecha_asistencia y fk_turnos
    historial_asistencias = models.Asistencias.objects.select_related(
        'fk_estado_asistencias',
        'fk_turnos'
    ).filter(
        fk_estudiantes=idestudiante
    ).order_by('-fecha_asistencia')

    # Estadísticas para los contadores superiores
    total = historial_asistencias.count()
    
    # Buscamos si dice 'asist' (Asistió) O si dice 'presen' (Presente)
    from django.db.models import Q
    asistencias = historial_asistencias.filter(
        Q(fk_estado_asistencias__nom_estado__icontains='asist') | 
        Q(fk_estado_asistencias__nom_estado__icontains='presen')
    ).count()
    
    faltas = historial_asistencias.filter(fk_estado_asistencias__nom_estado__icontains='ause').count()
    
    porcentaje = round((asistencias / total) * 100) if total > 0 else 0

    contexto = {
        'historial': historial_asistencias,
        'total': total,
        'asistencias': asistencias,
        'faltas': faltas,
        'porcentaje': porcentaje,
    }
    return render(request, 'club/Estudiantes/mis-asistencias-estudiante.html', contexto)


def buscar_asistencias_estudiante(request):
    """Buscador asíncrono corregido para filtrar por campos reales"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    palabras = texto.split()

    filtro = Q(fk_estudiantes=idestudiante)
    for palabra in palabras:
        filtro &= (
            Q(fk_estado_asistencias__nom_estado__icontains=palabra) |
            Q(fk_turnos__nom_turno__icontains=palabra)
        )

    # Ajustado con fk_turnos y fecha_asistencia
    historial = models.Asistencias.objects.select_related(
        'fk_estado_asistencias',
        'fk_turnos'
    ).filter(filtro).order_by('-fecha_asistencia')

    datos = []
    for a in historial:
        fecha_str = a.fecha_asistencia.strftime('%d/%m/%Y') if a.fecha_asistencia else '-'

        datos.append({
            'fecha': fecha_str,
            'turno': a.fk_turnos.nom_turno if a.fk_turnos else '-',
            'estado': a.fk_estado_asistencias.nom_estado if a.fk_estado_asistencias else 'No registrado',
        })

    return JsonResponse(datos, safe=False)

def mi_matricula_estudiante(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver tu matrícula.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        messages.error(request, "No se encontró el perfil de estudiante.")
        return redirect('login')

    # Traemos la matrícula más reciente del alumno con toda su información relacionada
    matricula = models.Matriculas.objects.select_related(
        'fk_turnos__fk_deportes',
    ).filter(fk_estudiantes=idestudiante).order_by('-idmatriculas').first()

    contexto = {
        'matricula': matricula,
        'estudiante': estudiante,
    }
    return render(request, 'club/Estudiantes/mi-matricula-estudiante.html', contexto)

def mis_horarios_estudiante(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para ver tus horarios.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        messages.error(request, "No se encontró el perfil de estudiante.")
        return redirect('login')

    # Obtenemos el turno actual del alumno mediante su matrícula más reciente
    matricula = models.Matriculas.objects.select_related(
        'fk_turnos__fk_deportes'
    ).filter(fk_estudiantes=idestudiante).order_by('-idmatriculas').first()

    contexto = {
        'matricula': matricula,
        'turno': matricula.fk_turnos if matricula else None,
    }
    return render(request, 'club/Estudiantes/mis-horarios-estudiante.html', contexto)

def mis_pagos_estudiante(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para revisar tus pagos.")
        return redirect('login')

    usuario_id = request.session['usuario_id']

    try:
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        messages.error(request, "No se encontró el perfil de estudiante.")
        return redirect('login')

    # Filtramos los pagos cruzando la relación a través de fk_matriculas
    historial_pagos = models.PagoEstudiantes.objects.select_related(
        'fk_concepto_pago',
        'fk_matriculas'
    ).filter(
        fk_matriculas__fk_estudiantes=idestudiante
    ).order_by('-fecha_pago')

    # Cálculos rápidos usando las columnas reales: monto_pago y estado_pago
    total_pagado = 0
    pendientes_count = 0

    for pago in historial_pagos:
        monto = pago.monto_pago if pago.monto_pago else 0
        estado_str = str(pago.estado_pago).lower() if pago.estado_pago else ''
        
        # 1. Si el estado contiene 'valida' (Validado), se suma al total abonado
        if 'valida' in estado_str and 'no' not in estado_str:
            total_pagado += monto
            
        # 2. Si el estado contiene 'no' (No validado) o los clásicos 'pend' / 'deb'
        elif 'no' in estado_str or 'pend' in estado_str or 'deb' in estado_str:
            pendientes_count += 1

    contexto = {
        'historial': historial_pagos,
        'total_pagado': total_pagado,
        'pendientes_count': pendientes_count,
    }
    return render(request, 'club/Estudiantes/mis-pagos-estudiante.html', contexto)


def buscar_pagos_estudiante(request):
    """Buscador asíncrono corregido con los campos reales del modelo"""
    if 'usuario_id' not in request.session:
        return JsonResponse([], safe=False)

    usuario_id = request.session['usuario_id']
    try:
        estudiante = models.Estudiantes.objects.get(fk_personas__usuarios__idusuarios=usuario_id)
        idestudiante = estudiante.idestudiantes
    except models.Estudiantes.DoesNotExist:
        return JsonResponse([], safe=False)

    texto = request.GET.get('q', '').strip()
    
    filtro = Q(fk_matriculas__fk_estudiantes=idestudiante)
    if texto:
        filtro &= (
            Q(fk_concepto_pago__nom_concepto__icontains=texto) | 
            Q(estado_pago__icontains=texto)
        )

    historial = models.PagoEstudiantes.objects.select_related('fk_concepto_pago').filter(filtro).order_by('-fecha_pago')

    datos = []
    for p in historial:
        fecha_str = p.fecha_pago.strftime('%d/%m/%Y') if p.fecha_pago else '-'
        
        # Obtenemos el nombre del concepto si existe la llave foránea
        concepto_nombre = p.fk_concepto_pago.nom_concepto if p.fk_concepto_pago else "Pago General"
        
        datos.append({
            'id': p.idpago_estudiantes,
            'concepto': concepto_nombre,
            'monto': float(p.monto_pago) if p.monto_pago else 0.0,
            'fecha': fecha_str,
            'estado': p.estado_pago if p.estado_pago else 'Desconocido',
        })

    return JsonResponse(datos, safe=False)

def configuraciones_entrenador(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para acceder al sistema.")
        return redirect('login')
        
    return render(request, 'club/Entrenadores/configuraciones-entrenadores.html')

def configuraciones_estudiante(request):
    if 'usuario_id' not in request.session:
        messages.warning(request, "Debes iniciar sesión para acceder al sistema.")
        return redirect('login')
        
    return render(request, 'club/Estudiantes/configuraciones-estudiantes.html')

def mi_cuenta_estudiante(request):
    if 'usuario_id' not in request.session:
        return redirect('login_club')

    try:
        # CAMBIO AQUÍ: Agregamos "models." antes de Usuarios
        usuario_db = models.Usuarios.objects.get(idusuarios=request.session['usuario_id'])
    except models.Usuarios.DoesNotExist: # CAMBIO AQUÍ TAMBIÉN
        return redirect('login_club')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'cambiar_password':
            form = CambiarContrasenaForm(request.POST)
            if form.is_valid():
                password_actual = form.cleaned_data['password_actual']
                password_nueva = form.cleaned_data['password_nueva']

                if usuario_db.contrasena == password_actual:
                    usuario_db.contrasena = password_nueva
                    usuario_db.save()
                    messages.success(request, "¡Contraseña actualizada con éxito!")
                    return redirect('mi_cuenta')
                else:
                    messages.error(request, "La contraseña actual es incorrecta.")
            else:
                for error in form.non_field_errors():
                    messages.error(request, error)
    else:
        form = CambiarContrasenaForm()

    return render(request, 'club/Estudiantes/mi_cuenta_estudiante.html', {
        'usuario': usuario_db,
        'form': form
    })

def mi_cuenta_entrenador(request):
    if 'usuario_id' not in request.session:
        return redirect('login_club')

    try:
        # CAMBIO AQUÍ: Agregamos "models." antes de Usuarios
        usuario_db = models.Usuarios.objects.get(idusuarios=request.session['usuario_id'])
    except models.Usuarios.DoesNotExist: # CAMBIO AQUÍ TAMBIÉN
        return redirect('login_club')

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'cambiar_password':
            form = CambiarContrasenaForm(request.POST)
            if form.is_valid():
                password_actual = form.cleaned_data['password_actual']
                password_nueva = form.cleaned_data['password_nueva']

                if usuario_db.contrasena == password_actual:
                    usuario_db.contrasena = password_nueva
                    usuario_db.save()
                    messages.success(request, "¡Contraseña actualizada con éxito!")
                    return redirect('mi_cuenta')
                else:
                    messages.error(request, "La contraseña actual es incorrecta.")
            else:
                for error in form.non_field_errors():
                    messages.error(request, error)
    else:
        form = CambiarContrasenaForm()

    return render(request, 'club/Entrenadores/mi_cuenta_entrenador.html', {
        'usuario': usuario_db,
        'form': form
    })
