from dataclasses import dataclass

from django.conf import settings
from rest_framework import authentication, exceptions


@dataclass(frozen=True)
class SesionRecibidor:
    recibidor: str
    finca: str
    cable: str
    is_authenticated: bool = True


class SesionRecibidorAuthentication(authentication.BaseAuthentication):
    """Sesión simulada con token Bearer. En producción se reemplaza por OIDC."""

    def authenticate(self, request):
        cabecera = authentication.get_authorization_header(request).decode()
        if not cabecera.startswith("Bearer "):
            return None
        datos = settings.SESIONES_SIMULADAS.get(cabecera[7:].strip())
        if datos is None:
            raise exceptions.AuthenticationFailed("Sesión inválida.")
        return SesionRecibidor(**datos), None

    def authenticate_header(self, request):
        return "Bearer"
