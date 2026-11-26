
import json
from datetime import date, datetime, time, timedelta

import pytest
from django.urls import reverse
from django.contrib.messages import get_messages

import club.views as views
from club.models import (
    Personas,
    Deportes,
    Entrenadores,
    Periodos,
    Turnos,
    EstadoAsistencias,
    Asistencias,
    EntrenadorTurno,
)


# =====================================================
# FIXTURES
# =====================================================

@pytest.fixture
def cliente_autenticado(client):
    session = client.session
    session["usuario_id"] = 1
    session["usuario_rol"] = "administrativo"
    session.save()
    return client


@pytest.fixture
def deporte(db):
    return Deportes.objects.create(nom_deporte="Fútbol")


@pytest.fixture
def persona(db):
    return Personas.objects.create(
        dni="12345678",
        apellido_paterno="Perez",
        apellido_materno="Lopez",
        nombres="Carlos",
        fecha_nacimiento=date(1990, 5, 15),
        genero="Masculino",
    )


@pytest.fixture
def entrenador(db, persona, deporte):
    return Entrenadores.objects.create(
        fk_personas=persona,
        fk_deportes=deporte,
        telf_entrenador="987654321",
        sueldo_base="1500.00",
    )


@pytest.fixture
def periodo(db):
    return Periodos.objects.create(
        nom_periodo="Periodo de prueba",
        fecha_inicio=date.today() - timedelta(days=30),
        fecha_fin=date.today() + timedelta(days=30),
    )


@pytest.fixture
def turno(db, deporte, periodo):
    dias = [
        "lunes", "martes", "miercoles", "jueves",
        "viernes", "sabado", "domingo"
    ]

    return Turnos.objects.create(
        nom_turno="Turno mañana",
        dias_turno=dias[date.today().weekday()],
        horario_inic=time(0, 0),
        horario_fin=time(23, 59, 59),
        fk_deportes=deporte,
        fk_periodos=periodo,
    )


@pytest.fixture
def estado_presente(db):
    return EstadoAsistencias.objects.create(
        nom_estado="Presente"
    )


@pytest.fixture
def estado_tardanza(db):
    return EstadoAsistencias.objects.create(
        nom_estado="Tardanza"
    )


@pytest.fixture
def asistencia(db, entrenador, turno, estado_presente):
    return Asistencias.objects.create(
        fecha_asistencia=date.today(),
        hora_asistencia=time(9, 0),
        fk_estado_asistencias=estado_presente,
        fk_entrenadores=entrenador,
        fk_turnos=turno,
        rendimiento="Bueno",
        observacion="Sin observaciones",
    )


# =====================================================
# ACCESO AL MÓDULO
# =====================================================

@pytest.mark.django_db
def test_acceso_sin_sesion_redirige_login(client):
    respuesta = client.get(
        reverse("modulo_asistencia_entrenadores")
    )

    assert respuesta.status_code == 302
    assert respuesta.url == reverse("login")


@pytest.mark.django_db
def test_acceso_con_sesion_muestra_modulo(
    cliente_autenticado,
):
    respuesta = cliente_autenticado.get(
        reverse("modulo_asistencia_entrenadores")
    )

    assert respuesta.status_code == 200
    assert "lista_turnos" in respuesta.context
    assert "lista_estados" in respuesta.context
    assert "historial_asistencias" in respuesta.context
    assert "fecha_hoy" in respuesta.context


@pytest.mark.django_db
def test_historial_muestra_asistencias_de_entrenadores(
    cliente_autenticado,
    asistencia,
):
    respuesta = cliente_autenticado.get(
        reverse("modulo_asistencia_entrenadores")
    )

    historial = respuesta.context["historial_asistencias"]

    assert asistencia in historial


@pytest.mark.django_db
def test_historial_no_muestra_asistencias_de_estudiantes(
    cliente_autenticado,
    entrenador,
    turno,
    estado_presente,
):
    Asistencias.objects.create(
        fecha_asistencia=date.today(),
        hora_asistencia=time(10, 0),
        fk_estado_asistencias=estado_presente,
        fk_entrenadores=None,
        fk_estudiantes=None,
        fk_turnos=turno,
    )

    respuesta = cliente_autenticado.get(
        reverse("modulo_asistencia_entrenadores")
    )

    historial = respuesta.context["historial_asistencias"]

    assert historial.count() == 0


# =====================================================
# REGISTRO DE ASISTENCIAS
# =====================================================

@pytest.mark.django_db
def test_registrar_lista_correctamente(
    cliente_autenticado,
    entrenador,
    turno,
    estado_presente,
):
    datos = {
        "accion": "registrar_lista",
        "fecha_asistencia": date.today().isoformat(),
        "fk_turnos": turno.pk,
        "entradas": json.dumps([
            {
                "fk_entrenadores": entrenador.pk,
                "fk_estado_asistencias": estado_presente.pk,
                "rendimiento": "Excelente",
                "observacion": "Buen desempeño",
            }
        ]),
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302

    registro = Asistencias.objects.get(
        fk_entrenadores=entrenador,
        fk_turnos=turno,
        fecha_asistencia=date.today(),
    )

    assert registro.rendimiento == "Excelente"
    assert registro.observacion == "Buen desempeño"
    assert registro.fk_estado_asistencias == estado_presente


@pytest.mark.django_db
def test_no_registrar_asistencia_duplicada(
    cliente_autenticado,
    entrenador,
    turno,
    estado_presente,
    asistencia,
):
    datos = {
        "accion": "registrar_lista",
        "fecha_asistencia": date.today().isoformat(),
        "fk_turnos": turno.pk,
        "entradas": json.dumps([
            {
                "fk_entrenadores": entrenador.pk,
                "fk_estado_asistencias": estado_presente.pk,
            }
        ]),
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302

    cantidad = Asistencias.objects.filter(
        fk_entrenadores=entrenador,
        fk_turnos=turno,
        fecha_asistencia=date.today(),
    ).count()

    assert cantidad == 1


@pytest.mark.django_db
def test_no_registrar_asistencia_en_fecha_anterior(
    cliente_autenticado,
    entrenador,
    turno,
    estado_presente,
):
    ayer = date.today() - timedelta(days=1)

    datos = {
        "accion": "registrar_lista",
        "fecha_asistencia": ayer.isoformat(),
        "fk_turnos": turno.pk,
        "entradas": json.dumps([
            {
                "fk_entrenadores": entrenador.pk,
                "fk_estado_asistencias": estado_presente.pk,
            }
        ]),
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302
    assert Asistencias.objects.count() == 0


@pytest.mark.django_db
def test_no_registrar_si_el_turno_no_tiene_clase_hoy(
    cliente_autenticado,
    entrenador,
    turno,
    estado_presente,
):
    dias = [
        "lunes", "martes", "miercoles", "jueves",
        "viernes", "sabado", "domingo"
    ]

    otro_dia = (date.today().weekday() + 1) % 7
    turno.dias_turno = dias[otro_dia]
    turno.save()

    datos = {
        "accion": "registrar_lista",
        "fecha_asistencia": date.today().isoformat(),
        "fk_turnos": turno.pk,
        "entradas": json.dumps([
            {
                "fk_entrenadores": entrenador.pk,
                "fk_estado_asistencias": estado_presente.pk,
            }
        ]),
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302
    assert Asistencias.objects.count() == 0


@pytest.mark.django_db
def test_no_registrar_fuera_del_horario(
    cliente_autenticado,
    entrenador,
    turno,
    estado_presente,
    monkeypatch,
):
    class FechaControlada(datetime):
        @classmethod
        def now(cls):
            return cls.combine(date.today(), time(12, 0))

    turno.horario_inic = time(8, 0)
    turno.horario_fin = time(10, 0)
    turno.save()

    monkeypatch.setattr(views, "datetime", FechaControlada)

    datos = {
        "accion": "registrar_lista",
        "fecha_asistencia": date.today().isoformat(),
        "fk_turnos": turno.pk,
        "entradas": json.dumps([
            {
                "fk_entrenadores": entrenador.pk,
                "fk_estado_asistencias": estado_presente.pk,
            }
        ]),
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302
    assert Asistencias.objects.count() == 0


@pytest.mark.django_db
def test_no_registrar_con_turno_inexistente(
    cliente_autenticado,
    entrenador,
    estado_presente,
):
    datos = {
        "accion": "registrar_lista",
        "fecha_asistencia": date.today().isoformat(),
        "fk_turnos": 99999,
        "entradas": json.dumps([
            {
                "fk_entrenadores": entrenador.pk,
                "fk_estado_asistencias": estado_presente.pk,
            }
        ]),
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302
    assert Asistencias.objects.count() == 0


# =====================================================
# RESTRICCIONES DE EDICIÓN Y ELIMINACIÓN
# =====================================================

@pytest.mark.django_db
def test_no_permitir_editar_asistencia_cerrada(
    cliente_autenticado,
    asistencia,
    estado_tardanza,
):
    datos = {
        "accion": "editar",
        "edit_id": asistencia.pk,
        "fk_estado_asistencias": estado_tardanza.pk,
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302

    asistencia.refresh_from_db()

    assert asistencia.fk_estado_asistencias.nom_estado == "Presente"


@pytest.mark.django_db
def test_no_permitir_eliminar_asistencia_cerrada(
    cliente_autenticado,
    asistencia,
):
    datos = {
        "accion": "eliminar",
        "id": asistencia.pk,
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_asistencia_entrenadores"),
        datos,
    )

    assert respuesta.status_code == 302
    assert Asistencias.objects.filter(
        pk=asistencia.pk
    ).exists()


# =====================================================
# AJAX: ENTRENADORES POR TURNO
# =====================================================

@pytest.mark.django_db
def test_obtener_entrenadores_asignados_a_turno(
    entrenador,
    turno,
):
    EntrenadorTurno.objects.create(
        fk_entrenadores=entrenador,
        fk_turnos=turno,
    )

    from django.test import Client

    respuesta = Client().get(
        reverse("obtener_entrenadores_turno"),
        {"turno_id": turno.pk},
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert len(datos) == 1
    assert datos[0]["fk_entrenadores"] == entrenador.pk
    assert datos[0]["nombre_completo"] == (
        "Carlos Perez Lopez"
    )


@pytest.mark.django_db
def test_obtener_entrenadores_de_turno_sin_asignaciones(
    turno,
):
    from django.test import Client

    respuesta = Client().get(
        reverse("obtener_entrenadores_turno"),
        {"turno_id": turno.pk},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == []


# =====================================================
# AJAX: BÚSQUEDA DE ASISTENCIAS
# =====================================================

@pytest.mark.django_db
def test_buscar_asistencia_por_nombre(
    entrenador,
    turno,
    estado_presente,
    asistencia,
):
    from django.test import Client

    respuesta = Client().get(
        reverse("buscar_asistencia_entrenadores"),
        {"q": "Carlos"},
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert len(datos) == 1
    assert datos[0]["nombre_entrenador"] == "Carlos Perez Lopez"


@pytest.mark.django_db
def test_buscar_asistencia_por_turno(
    asistencia,
):
    from django.test import Client

    respuesta = Client().get(
        reverse("buscar_asistencia_entrenadores"),
        {"q": "Turno mañana"},
    )

    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 1


@pytest.mark.django_db
def test_buscar_asistencia_sin_resultados(
    asistencia,
):
    from django.test import Client

    respuesta = Client().get(
        reverse("buscar_asistencia_entrenadores"),
        {"q": "NombreInexistente"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == []


@pytest.mark.django_db
def test_buscar_asistencia_devuelve_datos_completos(
    asistencia,
):
    from django.test import Client

    respuesta = Client().get(
        reverse("buscar_asistencia_entrenadores"),
        {"q": "Carlos"},
    )

    datos = respuesta.json()

    assert len(datos) == 1

    registro = datos[0]

    assert registro["id"] == asistencia.pk
    assert registro["nombre_entrenador"] == "Carlos Perez Lopez"
    assert registro["nom_turno"] == "Turno mañana"
    assert registro["estado"] == "Presente"
    assert registro["rendimiento"] == "Bueno"
    assert registro["observacion"] == "Sin observaciones"
