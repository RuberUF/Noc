
import pytest

from datetime import date, time
from django.urls import reverse

from club import models


# =========================================================
# FIXTURES
# =========================================================

@pytest.fixture
def cliente_autenticado(client):
    session = client.session
    session['usuario_id'] = 1
    session['usuario_rol'] = 'administrador'
    session.save()
    return client


@pytest.fixture
def deporte(db):
    return models.Deportes.objects.create(
        nom_deporte='Fútbol'
    )


@pytest.fixture
def periodo(db):
    return models.Periodos.objects.create(
        nom_periodo='Periodo de prueba',
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 12, 31),
        costo_matricula=50,
        costo_mensualidad=80
    )


@pytest.fixture
def turno(db, deporte, periodo):
    return models.Turnos.objects.create(
        nom_turno='Turno mañana',
        dias_turno='Lunes,Miércoles,Viernes',
        horario_inic=time(8, 0),
        horario_fin=time(10, 0),
        fk_deportes=deporte,
        fk_periodos=periodo
    )


@pytest.fixture
def turno_2(db, deporte, periodo):
    return models.Turnos.objects.create(
        nom_turno='Turno tarde',
        dias_turno='Martes,Jueves',
        horario_inic=time(15, 0),
        horario_fin=time(17, 0),
        fk_deportes=deporte,
        fk_periodos=periodo
    )


@pytest.fixture
def entrenador(db, deporte):
    persona = models.Personas.objects.create(
        dni='12345678',
        apellido_paterno='García',
        apellido_materno='López',
        nombres='Carlos',
        fecha_nacimiento=date(1990, 5, 10),
        genero='Masculino'
    )

    return models.Entrenadores.objects.create(
        telf_entrenador='987654321',
        sueldo_base=1500,
        fk_deportes=deporte,
        fk_personas=persona
    )


@pytest.fixture
def entrenador_2(db, deporte):
    persona = models.Personas.objects.create(
        dni='87654321',
        apellido_paterno='Torres',
        apellido_materno='Pérez',
        nombres='Luis',
        fecha_nacimiento=date(1992, 8, 15),
        genero='Masculino'
    )

    return models.Entrenadores.objects.create(
        telf_entrenador='987654322',
        sueldo_base=1600,
        fk_deportes=deporte,
        fk_personas=persona
    )


@pytest.fixture
def asignacion(db, entrenador, turno):
    return models.EntrenadorTurno.objects.create(
        fk_entrenadores=entrenador,
        fk_turnos=turno
    )


# =========================================================
# ACCESO AL MÓDULO
# =========================================================

@pytest.mark.django_db
def test_acceso_sin_iniciar_sesion(client):
    response = client.get(
        reverse('modulo_entrenador_turno')
    )

    assert response.status_code == 302
    assert response.url == reverse('login')


@pytest.mark.django_db
def test_acceso_autenticado(
    cliente_autenticado,
    entrenador,
    turno
):
    response = cliente_autenticado.get(
        reverse('modulo_entrenador_turno')
    )

    assert response.status_code == 200
    assert 'lista_asignaciones' in response.context
    assert 'lista_entrenadores' in response.context
    assert 'lista_turnos' in response.context


@pytest.mark.django_db
def test_mostrar_asignaciones_existentes(
    cliente_autenticado,
    asignacion
):
    response = cliente_autenticado.get(
        reverse('modulo_entrenador_turno')
    )

    assert response.status_code == 200

    asignaciones = response.context['lista_asignaciones']

    assert asignacion in asignaciones


# =========================================================
# REGISTRAR ASIGNACIONES
# =========================================================

@pytest.mark.django_db
def test_registrar_asignacion_correctamente(
    cliente_autenticado,
    entrenador,
    turno
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'registrar',
            'fk_entrenadores': entrenador.identrenadores,
            'fk_turnos': turno.idturnos
        }
    )

    assert response.status_code == 302

    assert models.EntrenadorTurno.objects.filter(
        fk_entrenadores=entrenador,
        fk_turnos=turno
    ).exists()


@pytest.mark.django_db
def test_no_permitir_asignacion_duplicada(
    cliente_autenticado,
    asignacion
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'registrar',
            'fk_entrenadores': asignacion.fk_entrenadores.identrenadores,
            'fk_turnos': asignacion.fk_turnos.idturnos
        }
    )

    assert response.status_code == 302

    assert models.EntrenadorTurno.objects.filter(
        fk_entrenadores=asignacion.fk_entrenadores,
        fk_turnos=asignacion.fk_turnos
    ).count() == 1


@pytest.mark.django_db
def test_mismo_entrenador_puede_tener_diferentes_turnos(
    cliente_autenticado,
    entrenador,
    turno,
    turno_2
):
    models.EntrenadorTurno.objects.create(
        fk_entrenadores=entrenador,
        fk_turnos=turno
    )

    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'registrar',
            'fk_entrenadores': entrenador.identrenadores,
            'fk_turnos': turno_2.idturnos
        }
    )

    assert response.status_code == 302

    assert models.EntrenadorTurno.objects.filter(
        fk_entrenadores=entrenador
    ).count() == 2


# =========================================================
# EDITAR ASIGNACIONES
# =========================================================

@pytest.mark.django_db
def test_editar_asignacion_correctamente(
    cliente_autenticado,
    asignacion,
    entrenador_2,
    turno_2
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'editar',
            'edit_id': asignacion.identrenador_turno,
            'fk_entrenadores': entrenador_2.identrenadores,
            'fk_turnos': turno_2.idturnos
        }
    )

    assert response.status_code == 302

    asignacion.refresh_from_db()

    assert asignacion.fk_entrenadores == entrenador_2
    assert asignacion.fk_turnos == turno_2


@pytest.mark.django_db
def test_editar_asignacion_sin_cambiar_sus_datos(
    cliente_autenticado,
    asignacion
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'editar',
            'edit_id': asignacion.identrenador_turno,
            'fk_entrenadores': asignacion.fk_entrenadores.identrenadores,
            'fk_turnos': asignacion.fk_turnos.idturnos
        }
    )

    assert response.status_code == 302

    assert models.EntrenadorTurno.objects.filter(
        fk_entrenadores=asignacion.fk_entrenadores,
        fk_turnos=asignacion.fk_turnos
    ).count() == 1


@pytest.mark.django_db
def test_no_permitir_editar_a_una_asignacion_duplicada(
    cliente_autenticado,
    entrenador,
    entrenador_2,
    turno,
    turno_2
):
    asignacion_1 = models.EntrenadorTurno.objects.create(
        fk_entrenadores=entrenador,
        fk_turnos=turno
    )

    asignacion_2 = models.EntrenadorTurno.objects.create(
        fk_entrenadores=entrenador_2,
        fk_turnos=turno_2
    )

    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'editar',
            'edit_id': asignacion_2.identrenador_turno,
            'fk_entrenadores': entrenador.identrenadores,
            'fk_turnos': turno.idturnos
        }
    )

    assert response.status_code == 302

    asignacion_2.refresh_from_db()

    assert asignacion_2.fk_entrenadores == entrenador_2
    assert asignacion_2.fk_turnos == turno_2

    assert models.EntrenadorTurno.objects.filter(
        fk_entrenadores=entrenador,
        fk_turnos=turno
    ).count() == 1


# =========================================================
# ELIMINAR ASIGNACIONES
# =========================================================

@pytest.mark.django_db
def test_eliminar_asignacion_correctamente(
    cliente_autenticado,
    asignacion
):
    asignacion_id = asignacion.identrenador_turno

    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'eliminar',
            'id': asignacion_id
        }
    )

    assert response.status_code == 302

    assert not models.EntrenadorTurno.objects.filter(
        identrenador_turno=asignacion_id
    ).exists()


@pytest.mark.django_db
def test_eliminar_asignacion_no_elimina_entrenador_ni_turno(
    cliente_autenticado,
    asignacion
):
    entrenador = asignacion.fk_entrenadores
    turno = asignacion.fk_turnos

    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'eliminar',
            'id': asignacion.identrenador_turno
        }
    )

    assert response.status_code == 302

    assert models.Entrenadores.objects.filter(
        identrenadores=entrenador.identrenadores
    ).exists()

    assert models.Turnos.objects.filter(
        idturnos=turno.idturnos
    ).exists()


# =========================================================
# VALIDACIONES Y ERRORES
# =========================================================

@pytest.mark.django_db
def test_editar_asignacion_inexistente(
    cliente_autenticado,
    entrenador,
    turno
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'editar',
            'edit_id': 99999,
            'fk_entrenadores': entrenador.identrenadores,
            'fk_turnos': turno.idturnos
        }
    )

    assert response.status_code == 302
    assert models.EntrenadorTurno.objects.count() == 0


@pytest.mark.django_db
def test_eliminar_asignacion_inexistente(
    cliente_autenticado
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'eliminar',
            'id': 99999
        }
    )

    assert response.status_code == 302
    assert models.EntrenadorTurno.objects.count() == 0


@pytest.mark.django_db
def test_registrar_sin_datos_requeridos(
    cliente_autenticado
):
    response = cliente_autenticado.post(
        reverse('modulo_entrenador_turno'),
        {
            'accion': 'registrar'
        }
    )

    assert response.status_code == 302
    assert models.EntrenadorTurno.objects.count() == 0
