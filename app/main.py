from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import router as api_v1_router
from app.domain.exceptions import (
    AcessoNegadoError,
    ConflitoNegocioError,
    CredenciaisInvalidasError,
    GatewayIndisponivelError,
    RecursoNaoEncontradoError,
    ValidacaoNegocioError,
)
from app.infrastructure.database import criar_tabelas
from app.infrastructure.security import obter_jwt_secret


HTTP_422_STATUS = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)


def criar_app(inicializar_banco: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        obter_jwt_secret()
        if inicializar_banco:
            criar_tabelas()
        yield

    aplicacao = FastAPI(
        title="Raízes do Nordeste — API REST",
        version="1.0.0",
        description=(
            "API REST do MVP da rede de restaurantes Raízes do Nordeste para gestão "
            "de clientes, unidades, cardápio, pedidos multicanal, estoque transacional, "
            "pagamentos simulados e auditoria."
        ),
        lifespan=lifespan,
    )

    @aplicacao.exception_handler(RequestValidationError)
    async def tratar_erro_validacao(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Remove input e ctx para evitar exposição de senhas ou dados sensíveis
        erros_sanitizados = [
            {
                "loc": list(erro.get("loc", ())),
                "msg": erro.get("msg", "Valor inválido."),
                "type": erro.get("type", "validation_error"),
            }
            for erro in exc.errors()
        ]
        return JSONResponse(
            status_code=HTTP_422_STATUS,
            content={"detail": erros_sanitizados},
        )

    @aplicacao.exception_handler(CredenciaisInvalidasError)
    async def tratar_credenciais_invalidas(
        _request: Request, exc: CredenciaisInvalidasError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.detail},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @aplicacao.exception_handler(AcessoNegadoError)
    async def tratar_acesso_negado(
        _request: Request, exc: AcessoNegadoError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": exc.detail},
        )

    @aplicacao.exception_handler(RecursoNaoEncontradoError)
    async def tratar_recurso_nao_encontrado(
        _request: Request, exc: RecursoNaoEncontradoError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": exc.detail},
        )

    @aplicacao.exception_handler(ConflitoNegocioError)
    async def tratar_conflito_negocio(
        _request: Request, exc: ConflitoNegocioError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": exc.detail},
        )

    @aplicacao.exception_handler(ValidacaoNegocioError)
    async def tratar_validacao_negocio(
        _request: Request, exc: ValidacaoNegocioError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=HTTP_422_STATUS,
            content={"detail": exc.detail},
        )

    @aplicacao.exception_handler(GatewayIndisponivelError)
    async def tratar_gateway_indisponivel(
        _request: Request, exc: GatewayIndisponivelError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": exc.detail},
        )

    @aplicacao.exception_handler(Exception)
    async def tratar_erro_interno(
        _request: Request, _exc: Exception
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Erro interno inesperado no processamento da requisição."},
        )

    aplicacao.include_router(api_v1_router)
    return aplicacao


app = criar_app()
