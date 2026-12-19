from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    StrictInt,
    field_validator,
)

from app.domain.enums import (
    CanalPedido,
    MeioPagamento,
    OrigemAuditoria,
    PerfilUsuario,
    StatusAtualizacaoPedido,
    StatusPagamento,
    StatusPedido,
)


def _formatar_decimal(valor: Decimal) -> str:
    return f"{valor.quantize(Decimal('0.01')):.2f}"


def _formatar_datetime_utc(valor: datetime) -> str:
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=timezone.utc)
    else:
        valor = valor.astimezone(timezone.utc)
    return valor.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _validar_e_normalizar_email(valor: str) -> str:
    try:
        info = validate_email(
            valor.strip(),
            check_deliverability=False,
            test_environment=True,
        )
    except EmailNotValidError as exc:
        raise ValueError("Formato de e-mail inválido.") from exc
    return info.normalized.lower()


ValorMonetario = Annotated[
    Decimal,
    PlainSerializer(_formatar_decimal, return_type=str, when_used="json"),
]
DataHoraUTC = Annotated[
    datetime,
    PlainSerializer(_formatar_datetime_utc, return_type=str, when_used="json"),
]
EmailNormalizado = Annotated[str, AfterValidator(_validar_e_normalizar_email)]


class SchemaEntrada(BaseModel):
    """Base para payloads de entrada: rejeita campos extras (HTTP 422)."""

    model_config = ConfigDict(extra="forbid")


class SchemaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Respostas padrão de erro (OpenAPI / Swagger) ---


class ErroResponse(BaseModel):
    detail: str

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"detail": "Mensagem descritiva do erro."}]}
    )


class ErroValidacaoItem(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ErroValidacaoResponse(BaseModel):
    detail: list[ErroValidacaoItem] | str

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "detail": [
                        {
                            "loc": ["body", "canalPedido"],
                            "msg": "Field required",
                            "type": "missing",
                        }
                    ]
                }
            ]
        }
    )


# --- Autenticação ---


class LoginRequest(SchemaEntrada):
    email: EmailNormalizado
    senha: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {"email": "cliente@raizes.test", "senha": "SenhaExemplo123!"}
            ]
        },
    )


class TokenResponse(SchemaSaida):
    accessToken: str
    tokenType: str = "bearer"
    expiresIn: int

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.exemplo",
                    "tokenType": "bearer",
                    "expiresIn": 3600,
                }
            ]
        },
    )


# --- Clientes ---


class ClienteCreateRequest(SchemaEntrada):
    nome: str = Field(min_length=2, max_length=100)
    email: EmailNormalizado
    senha: str = Field(min_length=8, max_length=128)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "nome": "João da Silva",
                    "email": "joao@example.com",
                    "senha": "SenhaExemplo123!",
                }
            ]
        },
    )

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("O nome deve possuir pelo menos 2 caracteres válidos.")
        return limpo


class ClienteResponse(SchemaSaida):
    id: int
    nome: str
    email: str
    perfil: PerfilUsuario

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 6,
                    "nome": "João da Silva",
                    "email": "joao@example.com",
                    "perfil": "CLIENTE",
                }
            ]
        },
    )


# --- Unidades e Cardápio ---


class UnidadeResponse(SchemaSaida):
    id: int
    nome: str
    cidade: str
    ativa: bool

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "nome": "Raízes do Nordeste - Natal",
                    "cidade": "Natal",
                    "ativa": True,
                }
            ]
        },
    )


class ItemCardapioResponse(SchemaSaida):
    id: int
    nome: str
    descricao: str
    preco: ValorMonetario
    disponivel: bool

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "nome": "Tapioca com queijo coalho",
                    "descricao": "Tapioca recheada com queijo coalho",
                    "preco": "10.00",
                    "disponivel": True,
                }
            ]
        },
    )


# --- Pedidos ---


class ItemPedidoCreateRequest(SchemaEntrada):
    produtoId: StrictInt = Field(gt=0)
    quantidade: StrictInt = Field(gt=0)


class PedidoCreateRequest(SchemaEntrada):
    unidadeId: StrictInt = Field(gt=0)
    canalPedido: CanalPedido
    itens: list[ItemPedidoCreateRequest] = Field(min_length=1)
    clienteId: StrictInt | None = Field(default=None, gt=0)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "unidadeId": 1,
                    "canalPedido": "APP",
                    "itens": [
                        {"produtoId": 1, "quantidade": 2},
                        {"produtoId": 2, "quantidade": 1},
                    ],
                },
                {
                    "unidadeId": 1,
                    "canalPedido": "BALCAO",
                    "clienteId": 1,
                    "itens": [{"produtoId": 1, "quantidade": 1}],
                },
            ]
        },
    )

    @field_validator("itens")
    @classmethod
    def validar_itens_unicos(
        cls, itens: list[ItemPedidoCreateRequest]
    ) -> list[ItemPedidoCreateRequest]:
        vistos: set[int] = set()
        for item in itens:
            if item.produtoId in vistos:
                raise ValueError(
                    "Não é permitido informar o mesmo produto mais de uma vez no pedido."
                )
            vistos.add(item.produtoId)
        return itens


class ItemPedidoResponse(SchemaSaida):
    produtoId: int
    quantidade: int
    precoUnitario: ValorMonetario
    subtotal: ValorMonetario


class PedidoResumoResponse(SchemaSaida):
    id: int
    clienteId: int
    registradoPorId: int
    unidadeId: int
    canalPedido: CanalPedido
    status: StatusPedido
    valorTotal: ValorMonetario
    dataCriacao: DataHoraUTC

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "clienteId": 1,
                    "registradoPorId": 1,
                    "unidadeId": 1,
                    "canalPedido": "APP",
                    "status": "AGUARDANDO_PAGAMENTO",
                    "valorTotal": "35.00",
                    "dataCriacao": "2026-12-17T23:00:00Z",
                }
            ]
        },
    )


class PedidoDetalheResponse(PedidoResumoResponse):
    itens: list[ItemPedidoResponse]

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "clienteId": 1,
                    "registradoPorId": 1,
                    "unidadeId": 1,
                    "canalPedido": "APP",
                    "status": "AGUARDANDO_PAGAMENTO",
                    "valorTotal": "35.00",
                    "dataCriacao": "2026-12-17T23:00:00Z",
                    "itens": [
                        {
                            "produtoId": 1,
                            "quantidade": 2,
                            "precoUnitario": "10.00",
                            "subtotal": "20.00",
                        },
                        {
                            "produtoId": 2,
                            "quantidade": 1,
                            "precoUnitario": "15.00",
                            "subtotal": "15.00",
                        },
                    ],
                }
            ]
        },
    )


class PedidoStatusUpdateRequest(SchemaEntrada):
    status: StatusAtualizacaoPedido

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"status": "EM_PREPARO"}]},
    )


# --- Pagamentos ---


class PagamentoCreateRequest(SchemaEntrada):
    meioPagamento: MeioPagamento

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"meioPagamento": "PIX"}]},
    )


class PagamentoResponse(SchemaSaida):
    id: int
    pedidoId: int
    status: StatusPagamento
    statusPedido: StatusPedido
    valor: ValorMonetario
    meioPagamento: MeioPagamento
    dataCriacao: DataHoraUTC

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "pedidoId": 1,
                    "status": "APROVADO",
                    "statusPedido": "PAGAMENTO_APROVADO",
                    "valor": "35.00",
                    "meioPagamento": "PIX",
                    "dataCriacao": "2026-12-17T23:05:00Z",
                }
            ]
        },
    )


# --- Estoque ---


class ItemEstoqueResponse(SchemaSaida):
    produtoId: int
    nome: str
    quantidadeTotal: int
    quantidadeReservada: int
    quantidadeDisponivel: int
    ativoNaUnidade: bool

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "produtoId": 1,
                    "nome": "Tapioca com queijo coalho",
                    "quantidadeTotal": 50,
                    "quantidadeReservada": 2,
                    "quantidadeDisponivel": 48,
                    "ativoNaUnidade": True,
                }
            ]
        },
    )


# --- Auditoria ---


class AuditoriaResponse(SchemaSaida):
    id: int
    usuarioId: int | None
    unidadeId: int | None
    acao: str
    entidade: str
    entidadeId: int
    dataHora: DataHoraUTC
    detalhes: str
    origem: OrigemAuditoria

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "usuarioId": 1,
                    "unidadeId": 1,
                    "acao": "CRIACAO_PEDIDO",
                    "entidade": "PEDIDO",
                    "entidadeId": 1,
                    "dataHora": "2026-12-17T23:00:00Z",
                    "detalhes": "Pedido #1 criado no canal APP com valor total de R$ 35,00.",
                    "origem": "USUARIO",
                }
            ]
        },
    )
