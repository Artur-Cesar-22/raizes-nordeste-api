import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from jwt.exceptions import InvalidTokenError

from app.domain.exceptions import CredenciaisInvalidasError

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 3600
ENV_JWT_SECRET = "RAIZES_JWT_SECRET"
MIN_JWT_SECRET_LENGTH = 32

_password_hasher = PasswordHasher()


def obter_jwt_secret() -> str:
    secret = os.getenv(ENV_JWT_SECRET, "").strip()
    if len(secret) < MIN_JWT_SECRET_LENGTH:
        raise RuntimeError(
            f"Variável de ambiente {ENV_JWT_SECRET} ausente ou curta "
            f"(mínimo de {MIN_JWT_SECRET_LENGTH} caracteres)."
        )
    return secret


def gerar_hash_senha(senha: str) -> str:
    return _password_hasher.hash(senha)


def verificar_senha(senha_hash: str, senha: str) -> bool:
    try:
        return _password_hasher.verify(senha_hash, senha)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def criar_access_token(
    usuario_id: int,
    perfil: str,
    unidade_id: int | None,
    expires_in: int = ACCESS_TOKEN_EXPIRE_SECONDS,
) -> tuple[str, int]:
    agora = datetime.now(timezone.utc)
    expiracao = agora + timedelta(seconds=expires_in)
    payload = {
        "sub": str(usuario_id),
        "perfil": perfil,
        "unidadeId": unidade_id,
        "iat": int(agora.timestamp()),
        "exp": int(expiracao.timestamp()),
    }
    token = jwt.encode(payload, obter_jwt_secret(), algorithm=JWT_ALGORITHM)
    return token, expires_in


def decodificar_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            obter_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat"]},
        )
    except InvalidTokenError as exc:
        raise CredenciaisInvalidasError("Token inválido ou expirado.") from exc

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub.isdigit():
        raise CredenciaisInvalidasError("Token inválido ou expirado.")

    return payload
