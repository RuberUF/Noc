
import pytest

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
def deporte_2(db):
    return models.Deportes.objects.create(
        nom_deporte='Básquet'
    )


# =========================================================
# ACCESO AL MÓDULO
# =========================================================

@pytest.mark.django_db
def test_acceso_sin_iniciar_sesion(client):
    response = client.get(reverse('modulo_deportes'))

    assert response.status_code == 302
    assert response.url == reverse('login')


@pytest.mark.django_db
def test_acceso_autenticado(cliente_autenticado):
    response = cliente_autenticado.get(
        reverse('modulo_deportes')
    )

    assert response.status_code == 200
    assert 'lista_deportes' in response.context


@pytest.mark.django_db
def test_listar_deportes(
    cliente_autenticado,
    deporte,
    deporte_2
):
    response = cliente_autenticado.get(
        reverse('modulo_deportes')
    )

    assert response.status_code == 200

    lista = response.context['lista_deportes']

    assert deporte in lista
    assert deporte_2 in lista


# =========================================================
# REGISTRAR DEPORTES
# =========================================================

@pytest.mark.django_db
def test_registrar_deporte_correctamente(cliente_autenticado):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'registrar',
            'deporte': 'Vóley'
        }
    )

    assert response.status_code == 200

    assert models.Deportes.objects.filter(
        nom_deporte='Vóley'
    ).exists()


@pytest.mark.django_db
def test_no_permitir_registrar_deporte_duplicado(
    cliente_autenticado,
    deporte
):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'registrar',
            'deporte': 'Fútbol'
        }
    )

    assert response.status_code == 302

    assert models.Deportes.objects.filter(
        nom_deporte='Fútbol'
    ).count() == 1


@pytest.mark.django_db
def test_permitir_registrar_deportes_con_nombres_diferentes(
    cliente_autenticado,
    deporte
):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'registrar',
            'deporte': 'Básquet'
        }
    )

    assert response.status_code == 200

    assert models.Deportes.objects.filter(
        nom_deporte='Básquet'
    ).exists()


# =========================================================
# EDITAR DEPORTES
# =========================================================

@pytest.mark.django_db
def test_editar_deporte_correctamente(
    cliente_autenticado,
    deporte
):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'editar',
            'edit_id': deporte.iddeportes,
            'deporte': 'Fútbol sala'
        }
    )

    assert response.status_code == 200

    deporte.refresh_from_db()

    assert deporte.nom_deporte == 'Fútbol sala'


@pytest.mark.django_db
def test_no_permitir_editar_con_nombre_duplicado(
    cliente_autenticado,
    deporte,
    deporte_2
):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'editar',
            'edit_id': deporte.iddeportes,
            'deporte': deporte_2.nom_deporte
        }
    )

    assert response.status_code == 302

    deporte.refresh_from_db()

    assert deporte.nom_deporte == 'Fútbol'
    assert deporte_2.nom_deporte == 'Básquet'


@pytest.mark.django_db
def test_editar_deporte_conservando_su_nombre(
    cliente_autenticado,
    deporte
):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'editar',
            'edit_id': deporte.iddeportes,
            'deporte': 'Fútbol'
        }
    )

    assert response.status_code == 200

    deporte.refresh_from_db()

    assert deporte.nom_deporte == 'Fútbol'


@pytest.mark.django_db
def test_editar_deporte_inexistente(cliente_autenticado):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'editar',
            'edit_id': 99999,
            'deporte': 'Vóley'
        }
    )

    assert response.status_code == 302

    assert not models.Deportes.objects.filter(
        nom_deporte='Vóley'
    ).exists()


# =========================================================
# ELIMINAR DEPORTES
# =========================================================

@pytest.mark.django_db
def test_eliminar_deporte_correctamente(
    cliente_autenticado,
    deporte
):
    deporte_id = deporte.iddeportes

    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'eliminar',
            'id': deporte_id
        }
    )

    assert response.status_code == 302

    assert not models.Deportes.objects.filter(
        iddeportes=deporte_id
    ).exists()


@pytest.mark.django_db
def test_eliminar_deporte_inexistente(cliente_autenticado):
    response = cliente_autenticado.post(
        reverse('modulo_deportes'),
        {
            'accion': 'eliminar',
            'id': 99999
        }
    )

    assert response.status_code == 302


# =========================================================
# BÚSQUEDA AJAX DE DEPORTES
# =========================================================

@pytest.mark.django_db
def test_buscar_deporte_por_nombre(
    client,
    deporte,
    deporte_2
):
    response = client.get(
        reverse('buscar_deportes'),
        {'q': 'Fútbol'}
    )

    assert response.status_code == 200

    datos = response.json()

    assert len(datos) == 1
    assert datos[0]['id'] == deporte.iddeportes
    assert datos[0]['nom_deporte'] == 'Fútbol'


@pytest.mark.django_db
def test_buscar_deporte_por_coincidencia_parcial(
    client,
    deporte
):
    response = client.get(
        reverse('buscar_deportes'),
        {'q': 'Fút'}
    )

    assert response.status_code == 200

    datos = response.json()

    assert len(datos) == 1
    assert datos[0]['nom_deporte'] == 'Fútbol'


@pytest.mark.django_db
def test_buscar_deporte_con_varias_palabras(
    client,
    db
):
    deporte = models.Deportes.objects.create(
        nom_deporte='Fútbol sala'
    )

    response = client.get(
        reverse('buscar_deportes'),
        {'q': 'Fútbol sala'}
    )

    assert response.status_code == 200

    datos = response.json()

    assert len(datos) == 1
    assert datos[0]['id'] == deporte.iddeportes


@pytest.mark.django_db
def test_busqueda_sin_resultados(client, deporte):
    response = client.get(
        reverse('buscar_deportes'),
        {'q': 'Natación'}
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.django_db
def test_busqueda_vacia_devuelve_todos_los_deportes(
    client,
    deporte,
    deporte_2
):
    response = client.get(
        reverse('buscar_deportes'),
        {'q': ''}
    )

    assert response.status_code == 200

    datos = response.json()

    assert len(datos) == 2


@pytest.mark.django_db
def test_busqueda_ignora_espacios_exteriores(
    client,
    deporte
):
    response = client.get(
        reverse('buscar_deportes'),
        {'q': '  Fútbol  '}
    )

    assert response.status_code == 200

    datos = response.json()

    assert len(datos) == 1
    assert datos[0]['nom_deporte'] == 'Fútbol'


