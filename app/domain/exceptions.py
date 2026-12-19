class ErroDominio(Exception):
    """Exceção base para erros de regra de negócio e autorização."""

    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(detail)


class CredenciaisInvalidasError(ErroDominio):
    """Erro 401 — credenciais inválidas ou token ausente/expirado."""


class AcessoNegadoError(ErroDominio):
    """Erro 403 — usuário autenticado sem permissão para a operação."""


class RecursoNaoEncontradoError(ErroDominio):
    """Erro 404 — recurso solicitado não encontrado ou inativo."""


class ConflitoNegocioError(ErroDominio):
    """Erro 409 — conflito com regra de negócio ou estado atual do recurso."""


class ValidacaoNegocioError(ErroDominio):
    """Erro 422 — regra de validação semântica não atendida."""


class GatewayIndisponivelError(ErroDominio):
    """Erro 503 — resposta inesperada ou falha do gateway de pagamento."""
