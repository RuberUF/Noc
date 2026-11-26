
import pytest
from datetime import date, time
from decimal import Decimal

from django.urls import reverse
from django.contrib.messages import get_messages

from club.models import (
    Personas,
    Estudiantes,
    Deportes,
    Entrenadores,
    Usuarios,
    Periodos,
    Categorias,
    Turnos,
    EstadoAsistencias,
    Asistencias,
)


# =====================================================
# FIXTURAS
# =====================================================

@pytest.fixture
def deporte(db):
    return Deportes.objects.create(
        nom_deporte="Fútbol"
    )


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
        telf_entrenador="987654321",
        foto_entrenador_url="",
        fk_deportes=deporte,
        sueldo_base=Decimal("1550.00"),
    )


@pytest.fixture
def cliente_autenticado(client):
    session = client.session
    session["usuario_id"] = 1
    session["usuario_rol"] = "administrativo"
    session.save()
    return client


# =====================================================
# 1. ACCESO AL MÓDULO
# =====================================================

@pytest.mark.django_db
def test_acceso_sin_sesion_redirige_login(client):
    respuesta = client.get(reverse("modulo_entrenadores"))

    assert respuesta.status_code == 302
    assert respuesta.url == reverse("login")


@pytest.mark.django_db
def test_acceso_con_sesion_muestra_modulo(cliente_autenticado):
    respuesta = cliente_autenticado.get(
        reverse("modulo_entrenadores")
    )

    assert respuesta.status_code == 200
    assert "lista_entrenadores" in respuesta.context
    assert "lista_deportes" in respuesta.context


# =====================================================
# 2. REGISTRAR ENTRENADOR
# =====================================================

@pytest.mark.django_db
def test_registrar_entrenador_nuevo(cliente_autenticado, deporte):
    datos = {
        "accion": "registrar",
        "dni": "45678912",
        "apellido_paterno": "Garcia",
        "apellido_materno": "Ramirez",
        "nombres": "Luis",
        "fecha_nacimiento": "1992-08-10",
        "genero": "Masculino",
        "telefono_entrenador": "987654321",
        "deporte": deporte.pk,
        "sueldo_base": "1500.00",
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        datos
    )

    assert respuesta.status_code == 302

    persona = Personas.objects.get(dni="45678912")

    entrenador = Entrenadores.objects.get(
        fk_personas=persona
    )

    assert entrenador.telf_entrenador == "987654321"
    assert entrenador.sueldo_base == Decimal("1500.00")

    usuario = Usuarios.objects.get(fk_personas=persona)

    assert usuario.rol == "entrenador"
    assert usuario.estado == "activo"
    assert usuario.check_password("45678912")


@pytest.mark.django_db
def test_registrar_entrenador_con_persona_existente(
    cliente_autenticado, persona, deporte
):
    datos = {
        "accion": "registrar",
        "dni": persona.dni,
        "telefono_entrenador": "987654321",
        "deporte": deporte.pk,
        "sueldo_base": "1400.00",
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        datos
    )

    assert respuesta.status_code == 302
    assert Personas.objects.filter(dni=persona.dni).count() == 1
    assert Entrenadores.objects.filter(fk_personas=persona).exists()
    assert Usuarios.objects.filter(
        fk_personas=persona,
        rol="entrenador"
    ).exists()


@pytest.mark.django_db
def test_no_registrar_dni_de_entrenador_existente(
    cliente_autenticado, entrenador, deporte
):
    datos = {
        "accion": "registrar",
        "dni": entrenador.fk_personas.dni,
        "telefono_entrenador": "999999999",
        "deporte": deporte.pk,
        "sueldo_base": "1600.00",
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        datos
    )

    assert respuesta.status_code == 302
    assert Entrenadores.objects.count() == 1

    mensajes = [m.message for m in get_messages(respuesta.wsgi_request)]

    assert any("ya está registrado como entrenador" in m for m in mensajes)


@pytest.mark.django_db
def test_no_registrar_persona_que_es_estudiante(
    cliente_autenticado, persona, deporte
):
    Estudiantes.objects.create(
        fk_personas=persona,
        apellidos_apoderado="Perez Lopez",
        nombres_apoderado="Maria",
        telf_apoderado="987654321",
        dir_apoderado="Huaraz",
    )

    datos = {
        "accion": "registrar",
        "dni": persona.dni,
        "telefono_entrenador": "987654321",
        "deporte": deporte.pk,
        "sueldo_base": "1500.00",
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        datos
    )

    assert respuesta.status_code == 302
    assert not Entrenadores.objects.filter(fk_personas=persona).exists()

    mensajes = [m.message for m in get_messages(respuesta.wsgi_request)]

    assert any("registrada como estudiante" in m for m in mensajes)


# =====================================================
# 3. EDITAR ENTRENADOR
# =====================================================

@pytest.mark.django_db
def test_editar_entrenador_correctamente(
    cliente_autenticado, entrenador, deporte
):
    datos = {
        "accion": "editar",
        "edit_id": entrenador.pk,
        "dni": "87654321",
        "apellido_paterno": "Lopez",
        "apellido_materno": "Torres",
        "nombres": "Pedro",
        "fecha_nacimiento": "1991-04-20",
        "genero": "Masculino",
        "telefono_entrenador": "999888777",
        "deporte": deporte.pk,
        "sueldo_base": "1800.00",
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        datos
    )

    assert respuesta.status_code == 302

    entrenador.refresh_from_db()
    entrenador.fk_personas.refresh_from_db()

    assert entrenador.fk_personas.dni == "87654321"
    assert entrenador.fk_personas.nombres == "Pedro"
    assert entrenador.telf_entrenador == "999888777"
    assert entrenador.sueldo_base == Decimal("1800.00")


@pytest.mark.django_db
def test_no_editar_con_dni_de_otra_persona(
    cliente_autenticado, entrenador, deporte
):
    otra_persona = Personas.objects.create(
        dni="11111111",
        apellido_paterno="Sanchez",
        apellido_materno="Diaz",
        nombres="Jose",
        fecha_nacimiento=date(1988, 2, 10),
        genero="Masculino",
    )

    datos = {
        "accion": "editar",
        "edit_id": entrenador.pk,
        "dni": otra_persona.dni,
        "apellido_paterno": "Lopez",
        "apellido_materno": "Torres",
        "nombres": "Pedro",
        "fecha_nacimiento": "1991-04-20",
        "genero": "Masculino",
        "telefono_entrenador": "999888777",
        "deporte": deporte.pk,
        "sueldo_base": "1800.00",
    }

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        datos
    )

    assert respuesta.status_code == 302

    entrenador.fk_personas.refresh_from_db()

    assert entrenador.fk_personas.dni == "12345678"

    mensajes = [m.message for m in get_messages(respuesta.wsgi_request)]

    assert any("Ya existe una persona con ese DNI" in m for m in mensajes)


# =====================================================
# 4. ELIMINAR ENTRENADOR
# =====================================================

@pytest.mark.django_db
def test_eliminar_entrenador_y_usuario(
    cliente_autenticado, entrenador
):
    persona = entrenador.fk_personas

    assert Usuarios.objects.filter(fk_personas=persona).exists()

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        {
            "accion": "eliminar",
            "id": entrenador.pk,
        }
    )

    assert respuesta.status_code == 302
    assert not Entrenadores.objects.filter(pk=entrenador.pk).exists()
    assert not Usuarios.objects.filter(fk_personas=persona).exists()


@pytest.mark.django_db
def test_eliminar_entrenador_tambien_elimina_asistencias(
    cliente_autenticado, entrenador, deporte
):
    periodo = Periodos.objects.create(
        nom_periodo="Periodo de prueba",
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 12, 31),
    )

    categoria = Categorias.objects.create(
        nom_categoria="Sub-12",
        edad_min=10,
        edad_max=12,
    )

    turno = Turnos.objects.create(
        nom_turno="Turno de prueba",
        dias_turno="Lunes",
        horario_inic=time(18, 0),
        horario_fin=time(19, 0),
        fk_deportes=deporte,
        fk_periodos=periodo,
        fk_categorias=categoria,
    )

    estado = EstadoAsistencias.objects.create(
        nom_estado="Presente"
    )

    asistencia = Asistencias.objects.create(
        fecha_asistencia=date(2026, 5, 15),
        hora_asistencia=time(18, 5),
        fk_estado_asistencias=estado,
        fk_entrenadores=entrenador,
        fk_turnos=turno,
    )

    respuesta = cliente_autenticado.post(
        reverse("modulo_entrenadores"),
        {
            "accion": "eliminar",
            "id": entrenador.pk,
        }
    )

    assert respuesta.status_code == 302
    assert not Entrenadores.objects.filter(pk=entrenador.pk).exists()
    assert not Asistencias.objects.filter(pk=asistencia.pk).exists()
