from django.utils import timezone


class AuditMiddleware:
    """Registra cada operación POST completada por una sesión autenticada."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method != 'POST' or response.status_code >= 400:
            return response
        if request.path.rstrip('/') in ('', '/login', '/logout'):
            return response
        usuario_id = request.session.get('usuario_id')
        if not usuario_id:
            return response
        try:
            from .models import Auditorias, Usuarios
            usuario = Usuarios.objects.filter(pk=usuario_id).first()
            actor = usuario.usuario if usuario else str(usuario_id)
            modulo = request.path.strip('/').split('/')[-1][:45] or 'sistema'
            accion = request.POST.get('accion') or request.method
            Auditorias.objects.create(
                usuario=actor[:45], tabla=modulo, accion=str(accion)[:45],
                desc_accion=f"Operación {accion} en {request.path}"[:200],
                fecha=timezone.now(),
            )
        except Exception:
            # La auditoría no debe interrumpir una operación ya completada.
            pass
        return response
