from django.db import models


class Personas(models.Model):
    idpersonas = models.AutoField(db_column='idPersonas', primary_key=True)
    dni = models.CharField(db_column='DNI', max_length=8, unique=True)
    apellido_paterno = models.CharField(db_column='Apellido_Paterno', max_length=45)
    apellido_materno = models.CharField(db_column='Apellido_Materno', max_length=45)
    nombres = models.CharField(db_column='Nombres', max_length=100)
    fecha_nacimiento = models.DateField(db_column='Fecha_Nacimiento')
    genero = models.CharField(db_column='Genero', max_length=45)

    class Meta:
        db_table = 'personas'
        verbose_name = 'Persona'
        verbose_name_plural = 'Personas'

    def __str__(self):
        return f"{self.apellido_paterno} {self.apellido_materno}, {self.nombres}"


class Estudiantes(models.Model):
    idestudiantes = models.AutoField(db_column='idEstudiantes', primary_key=True)
    apellidos_apoderado = models.CharField(db_column='Apellidos_apoderado', max_length=100)
    nombres_apoderado = models.CharField(db_column='Nombres_apoderado', max_length=100)
    telf_apoderado = models.CharField(db_column='Telf_Apoderado', max_length=12)
    dir_apoderado = models.CharField(db_column='Dir_Apoderado', max_length=100, blank=True, null=True)
    fk_personas = models.ForeignKey(Personas, on_delete=models.CASCADE, db_column='fk_personas')

    class Meta:
        db_table = 'estudiantes'
        verbose_name = 'Estudiante'
        verbose_name_plural = 'Estudiantes'

    def __str__(self):
        return f"Estudiante ID: {self.idestudiantes} - {self.fk_personas}"


class Deportes(models.Model):
    iddeportes = models.AutoField(db_column='idDeportes', primary_key=True)
    nom_deporte = models.CharField(db_column='Nom_Deporte', max_length=45, blank=True, null=True)

    class Meta:
        db_table = 'deportes'
        verbose_name = 'Deporte'
        verbose_name_plural = 'Deportes'

    def __str__(self):
        return self.nom_deporte or "Deporte sin nombre"


class Entrenadores(models.Model):
    identrenadores = models.AutoField(db_column='idEntrenadores', primary_key=True)
    telf_entrenador = models.CharField(db_column='Telf_Entrenador', max_length=10)
    foto_entrenador_url = models.CharField(db_column='foto_entrenador_url', max_length=200, blank=True, null=True)
    fk_deportes = models.ForeignKey(Deportes, on_delete=models.CASCADE, db_column='fk_Deportes')
    fk_personas = models.ForeignKey(Personas, on_delete=models.CASCADE, db_column='fk_personas')
    sueldo_base = models.DecimalField(db_column='suedo_base', max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'entrenadores'
        verbose_name = 'Entrenador'
        verbose_name_plural = 'Entrenadores'

    def __str__(self):
        return f"Entrenador: {self.fk_personas} - {self.fk_deportes}"


class Categorias(models.Model):
    idcategorias = models.AutoField(db_column='idCategorias', primary_key=True)
    nom_categoria = models.CharField(db_column='Nom_Categoria', max_length=100)
    edad_min = models.IntegerField(db_column='Edad_min')
    edad_max = models.IntegerField(db_column='Edad_max')

    class Meta:
        db_table = 'categorias'
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'

    def __str__(self):
        return f"{self.nom_categoria} ({self.edad_min}-{self.edad_max} años)"


class Periodos(models.Model):
    idperiodos = models.AutoField(db_column='idPeriodos', primary_key=True)
    nom_periodo = models.CharField(db_column='Nom_Periodo', max_length=100)
    fecha_inicio = models.DateField(db_column='Fecha_Inicio')
    fecha_fin = models.DateField(db_column='Fecha_Fin')

    costo_matricula = models.DecimalField(
        db_column='costo_matricula',
        max_digits=10,
        decimal_places=2,
        default=0.00
    )

    costo_mensualidad = models.DecimalField(
        db_column='costo_mensualidad',
        max_digits=10,
        decimal_places=2,
        default=0.00
    )

    class Meta:
        db_table = 'periodos'
        verbose_name = 'Periodo'
        verbose_name_plural = 'Periodos'

    def __str__(self):
        return self.nom_periodo


class Turnos(models.Model):
    idturnos = models.AutoField(db_column='idTurnos', primary_key=True)
    nom_turno = models.CharField(db_column='Nom_Turno', max_length=45)

    dias_turno = models.CharField(
        db_column='Dias_turno',
        max_length=200,
        blank=True,
        null=True
    )

    horario_inic = models.TimeField()
    horario_fin = models.TimeField()

    fk_deportes = models.ForeignKey(
        Deportes,
        on_delete=models.CASCADE,
        db_column='fk_deportes'
    )
    fk_periodos = models.ForeignKey(
        Periodos,
        on_delete=models.CASCADE,
        db_column='fk_periodos'
    )
    fk_categorias = models.ForeignKey(
        Categorias,
        on_delete=models.PROTECT,
        db_column='fk_categorias',
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'turnos'
        verbose_name = 'Turno'
        verbose_name_plural = 'Turnos'

    def __str__(self):
        return f"{self.nom_turno} - {self.dias_turno}"


class TipoPago(models.Model):
    idtipo_pago = models.AutoField(db_column='idTipo_Pago', primary_key=True)
    tipo_pago = models.CharField(db_column='Tipo_Pago', max_length=45)

    class Meta:
        db_table = 'tipo_pago'
        verbose_name = 'Tipo de Pago'
        verbose_name_plural = 'Tipos de Pago'

    def __str__(self):
        return self.tipo_pago


class ConceptoPago(models.Model):
    idconcepto_pago = models.AutoField(db_column='idConcepto_Pago', primary_key=True)
    concepto_pago = models.CharField(db_column='Concepto_Pago', max_length=45)

    class Meta:
        db_table = 'concepto_pago'
        verbose_name = 'Concepto de Pago'
        verbose_name_plural = 'Conceptos de Pago'

    def __str__(self):
        return self.concepto_pago


class Matriculas(models.Model):
    idmatriculas = models.AutoField(db_column='idMatriculas', primary_key=True)
    fecha_matricula = models.DateField(db_column='Fecha_Matricula')
    estado_matricula = models.CharField(db_column='Estado_Matricula', max_length=11)
    monto_total = models.DecimalField(db_column='monto_total', max_digits=10, decimal_places=2, default=0.00)
    fk_estudiantes = models.ForeignKey(Estudiantes, on_delete=models.CASCADE, db_column='fk_Estudiantes')
    fk_categorias = models.ForeignKey(Categorias, on_delete=models.CASCADE, db_column='fk_categorias')
    fk_turnos = models.ForeignKey(Turnos, on_delete=models.CASCADE, db_column='fk_turnos')

    class Meta:
        db_table = 'matriculas'
        verbose_name = 'Matrícula'
        verbose_name_plural = 'Matrículas'

    @property
    def estado_actual(self):
        from datetime import date
        if self.fk_turnos.fk_periodos.fecha_fin < date.today():
            return 'periodo finalizado'
        return self.estado_matricula or 'no validado'

    def __str__(self):
        return f"Matrícula {self.idmatriculas} - {self.fk_estudiantes}"


class PagoEstudiantes(models.Model):
    idpago_estudiantes = models.AutoField(db_column='idPago_Estudiantes', primary_key=True)
    monto_pago = models.DecimalField(db_column='Monto_Pago', max_digits=10, decimal_places=2)
    fecha_pago = models.DateTimeField(db_column='Fecha_Pago', blank=True, null=True)
    fk_tipo_pago = models.ForeignKey(TipoPago, on_delete=models.CASCADE, db_column='fk_Tipo_Pago')
    fk_concepto_pago = models.ForeignKey(ConceptoPago, on_delete=models.CASCADE, db_column='fk_Concepto_Pago')
    fk_matriculas = models.ForeignKey(Matriculas, on_delete=models.CASCADE, db_column='fk_Matriculas')
    mes_correspondiente = models.IntegerField(db_column='mes_correspondiente', blank=True, null=True)
    comprobante_nro = models.CharField(max_length=45)
    estado_pago = models.CharField(max_length=11)

    fk_periodos = models.ForeignKey(
        Periodos,
        on_delete=models.PROTECT,
        db_column='fk_Periodos',
        null=True,
        blank=True,
        related_name='pagos_estudiantes'
    )

    codigo_pago = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'pago_estudiantes'
        verbose_name = 'Pago de Estudiante'
        verbose_name_plural = 'Pagos de Estudiantes'

    def __str__(self):
        return f"Comprobante: {self.comprobante_nro} - {self.estado_pago}"


class EstadoAsistencias(models.Model):
    idestado_asistencias = models.AutoField(db_column='idEstado_Asistencias', primary_key=True)
    nom_estado = models.CharField(db_column='Nom_estado', max_length=45)

    class Meta:
        db_table = 'estado_asistencias'
        verbose_name = 'Estado de Asistencia'
        verbose_name_plural = 'Estados de Asistencia'

    def __str__(self):
        return self.nom_estado


class Asistencias(models.Model):
    idasistencia_estudiantes = models.AutoField(db_column='idAsistencia_Estudiantes', primary_key=True)
    fecha_asistencia = models.DateField(db_column='Fecha_asistencia')
    hora_asistencia = models.TimeField()
    fk_estado_asistencias = models.ForeignKey(EstadoAsistencias, on_delete=models.CASCADE, db_column='fk_Estado_Asistencias')
    fk_estudiantes = models.ForeignKey(Estudiantes, on_delete=models.SET_NULL, db_column='fk_estudiantes', blank=True, null=True)
    fk_entrenadores = models.ForeignKey(Entrenadores, on_delete=models.SET_NULL, db_column='fk_entrenadores', blank=True, null=True)
    rendimiento = models.CharField(max_length=45, blank=True, null=True)
    observacion = models.CharField(max_length=45, blank=True, null=True)
    fk_turnos = models.ForeignKey(Turnos, on_delete=models.CASCADE, db_column='fk_turnos')

    class Meta:
        db_table = 'asistencias'
        verbose_name = 'Asistencia'
        verbose_name_plural = 'Asistencias'

    def __str__(self):
        return f"Asistencia: {self.fecha_asistencia} - Estado: {self.fk_estado_asistencias}"


class Materiales(models.Model):
    idmateriales = models.AutoField(db_column='idMateriales', primary_key=True)
    nom_material = models.CharField(db_column='Nom_Material', max_length=45)
    cant_material = models.IntegerField(db_column='Cant_Material')
    fechaing_material = models.DateField(db_column='FechaIng_Material')

    class Meta:
        db_table = 'materiales'
        verbose_name = 'Material'
        verbose_name_plural = 'Materiales'

    def __str__(self):
        return self.nom_material


class DetalleDeporteMaterial(models.Model):
    iddetalle_deporte_material = models.AutoField(db_column='idDetalle_Deporte_material', primary_key=True)
    fk_deportes = models.ForeignKey(Deportes, on_delete=models.CASCADE, db_column='fk_Deportes')
    fk_materiales = models.ForeignKey(Materiales, on_delete=models.CASCADE, db_column='fk_Materiales')

    class Meta:
        db_table = 'detalle_deporte_material'
        verbose_name = 'Detalle Deporte Material'
        verbose_name_plural = 'Detalles Deporte Materiales'


class Auditorias(models.Model):
    idauditorias = models.AutoField(db_column='idAuditorias', primary_key=True)
    usuario = models.CharField(db_column='Usuario', max_length=45)
    tabla = models.CharField(db_column='Tabla', max_length=45)
    accion = models.CharField(db_column='Accion', max_length=45)
    desc_accion = models.CharField(db_column='Desc_Accion', max_length=200)
    fecha = models.DateTimeField(db_column='Fecha')

    class Meta:
        db_table = 'auditorias'
        verbose_name = 'Auditoría'
        verbose_name_plural = 'Auditorías'

    def __str__(self):
        return f"{self.accion} en {self.tabla} por {self.usuario}"


class EntrenadoresPagos(models.Model):
    identrenadores_pagos = models.AutoField(db_column='idEntrenadores_Pagos', primary_key=True)
    monto_pago = models.DecimalField(db_column='Monto_Pago', max_digits=10, decimal_places=2)
    fecha_pago = models.DateTimeField(db_column='Fecha_Pago')
    nro_boletae = models.CharField(db_column='nro_boletaE', max_length=45)
    fk_tipo_pago = models.ForeignKey(TipoPago, on_delete=models.CASCADE, db_column='fk_Tipo_Pago')
    fk_entrenadores = models.ForeignKey(Entrenadores, on_delete=models.CASCADE, db_column='fk_Entrenadores')
    mes_pago = models.DateField(db_column='mes_pago', null=True, blank=True)
    codigo_pago = models.CharField(db_column='codigo_pago', max_length=30, unique=True, null=True, blank=True)

    class Meta:
        db_table = 'entrenadores_pagos'
        constraints = [models.UniqueConstraint(fields=['fk_entrenadores', 'mes_pago'], name='unique_pago_entrenador_mes')]
        verbose_name = 'Pago de Entrenador'
        verbose_name_plural = 'Pagos de Entrenadores'

    def __str__(self):
        return f"Boleta: {self.nro_boletae} - {self.fk_entrenadores}"

from django.contrib.auth.hashers import make_password, check_password
class Usuarios(models.Model):
    ROL_CHOICES = [
        ("administrativo", "administrativo"),
        ("estudiante", "estudiante"),
        ("entrenador", "entrenador"),
    ]
    ESTADO_CHOICES = [
        ("activo", "activo"),
        ("bloqueado", "bloqueado"),
        ("inactivo", "inactivo"),
    ]

    idusuarios = models.AutoField(db_column='idUsuarios', primary_key=True)
    usuario = models.CharField(max_length=45, unique=True)
    contrasena = models.CharField(db_column='contraseña', max_length=255)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="activo")
    rol = models.CharField(max_length=20, choices=ROL_CHOICES)
    fk_personas = models.ForeignKey(Personas, on_delete=models.CASCADE, db_column='fk_personas')

    class Meta:
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return f"{self.usuario} ({self.rol})"

    def set_password(self, password):
        self.contrasena = make_password(password)

    def check_password(self, password):
        try:
            return check_password(password, self.contrasena)
        except ValueError:
            if self.contrasena == password:
                self.set_password(password)
                self.save(update_fields=['contrasena'])
                return True
            return False


class EntrenadorTurno(models.Model):
    identrenador_turno = models.AutoField(db_column='idEntrenador_Turno', primary_key=True)
    fk_entrenadores = models.ForeignKey(Entrenadores, on_delete=models.CASCADE, db_column='fk_Entrenadores')
    fk_turnos = models.ForeignKey(Turnos, on_delete=models.CASCADE, db_column='fk_Turnos')

    class Meta:
        db_table = 'entrenador_turno'  # CORREGIDO: Todo en minúsculas para evitar problemas en Linux
        constraints = [
            models.UniqueConstraint(fields=['fk_entrenadores', 'fk_turnos'], name='unique_entrenador_turno')
        ]
        verbose_name = 'Entrenador por Turno'
        verbose_name_plural = 'Entrenadores por Turno'

    def __str__(self):
        return f"Entrenador: {self.fk_entrenadores} - Turno: {self.fk_turnos}"
    
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.hashers import make_password
from django.db.models.signals import post_save, post_delete

# --- LÓGICA DE CREACIÓN AUTOMÁTICA DE USUARIOS ---

def generar_username_y_crear_usuario(persona, rol_nombre):
    letra_nombre = persona.nombres.strip()[0].lower() if persona.nombres else ''
    paterno = persona.apellido_paterno.strip().lower()
    letra_materno = persona.apellido_materno.strip()[0].lower() if persona.apellido_materno else ''
    primer_digito_dni = persona.dni[0] if persona.dni else ''

    base_username = f"{letra_nombre}{paterno}{letra_materno}{primer_digito_dni}"[:45]
    username_generado = base_username
    sufijo = 1
    while Usuarios.objects.filter(usuario=username_generado).exists():
        username_generado = f"{base_username[:40]}{sufijo}"
        sufijo += 1

    if not Usuarios.objects.filter(fk_personas=persona).exists():
        usuario = Usuarios(
            usuario=username_generado,
            estado="activo",
            rol=rol_nombre,
            fk_personas=persona
        )
        usuario.set_password(persona.dni)
        usuario.save()

@receiver(post_save, sender=Estudiantes)
def crear_usuario_estudiante(sender, instance, created, **kwargs):
    if created:
        generar_username_y_crear_usuario(instance.fk_personas, 'estudiante')

@receiver(post_save, sender=Entrenadores)
def crear_usuario_entrenador(sender, instance, created, **kwargs):
    if created:
        generar_username_y_crear_usuario(instance.fk_personas, 'entrenador')

# --- LÓGICA DE ELIMINACIÓN AUTOMÁTICA DE USUARIOS ---

@receiver(post_delete, sender=Estudiantes)
def eliminar_usuario_estudiante(sender, instance, **kwargs):
    # Se elimina el usuario asociado a la persona del estudiante
    Usuarios.objects.filter(fk_personas=instance.fk_personas).delete()

@receiver(post_delete, sender=Entrenadores)
def eliminar_usuario_entrenador(sender, instance, **kwargs):
    # Se elimina el usuario asociado a la persona del entrenador
    Usuarios.objects.filter(fk_personas=instance.fk_personas).delete()
