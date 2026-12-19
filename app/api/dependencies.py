from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.domain.exceptions import CredenciaisInvalidasError
from app.infrastructure.database import get_db
from app.infrastructure.gateway import GatewayPagamento, GatewayPagamentoMock
from app.infrastructure.models import Usuario
from app.infrastructure.security import decodificar_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def obter_usuario_atual(
    credenciais: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise CredenciaisInvalidasError("Autenticação Bearer obrigatória.")

    payload = decodificar_access_token(credenciais.credentials)
    usuario_id = int(payload["sub"])

    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise CredenciaisInvalidasError("Token inválido ou usuário não encontrado.")

    return usuario


def get_gateway_pagamento() -> GatewayPagamento:
    return GatewayPagamentoMock()
