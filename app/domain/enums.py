from enum import StrEnum


class PerfilUsuario(StrEnum):
    CLIENTE = "CLIENTE"
    ATENDENTE = "ATENDENTE"
    COZINHEIRO = "COZINHEIRO"
    GERENTE = "GERENTE"
    ADMINISTRADOR = "ADMINISTRADOR"


class CanalPedido(StrEnum):
    APP = "APP"
    TOTEM = "TOTEM"
    BALCAO = "BALCAO"
    PICKUP = "PICKUP"
    WEB = "WEB"


class StatusPedido(StrEnum):
    AGUARDANDO_PAGAMENTO = "AGUARDANDO_PAGAMENTO"
    PAGAMENTO_APROVADO = "PAGAMENTO_APROVADO"
    PAGAMENTO_NEGADO = "PAGAMENTO_NEGADO"
    EM_PREPARO = "EM_PREPARO"
    PRONTO = "PRONTO"
    ENTREGUE = "ENTREGUE"


class StatusAtualizacaoPedido(StrEnum):
    EM_PREPARO = "EM_PREPARO"
    PRONTO = "PRONTO"
    ENTREGUE = "ENTREGUE"


class StatusPagamento(StrEnum):
    APROVADO = "APROVADO"
    NEGADO = "NEGADO"


class MeioPagamento(StrEnum):
    PIX = "PIX"
    CARTAO_CREDITO = "CARTAO_CREDITO"
    CARTAO_DEBITO = "CARTAO_DEBITO"
    DINHEIRO = "DINHEIRO"


class OrigemAuditoria(StrEnum):
    USUARIO = "USUARIO"
    SISTEMA = "SISTEMA"


class AcaoAuditoria(StrEnum):
    CADASTRO_CLIENTE = "CADASTRO_CLIENTE"
    CRIACAO_PEDIDO = "CRIACAO_PEDIDO"
    RESERVA_ESTOQUE = "RESERVA_ESTOQUE"
    APROVACAO_PAGAMENTO = "APROVACAO_PAGAMENTO"
    NEGACAO_PAGAMENTO = "NEGACAO_PAGAMENTO"
    BAIXA_ESTOQUE = "BAIXA_ESTOQUE"
    LIBERACAO_ESTOQUE = "LIBERACAO_ESTOQUE"
    ALTERACAO_STATUS_PEDIDO = "ALTERACAO_STATUS_PEDIDO"


class EntidadeAuditoria(StrEnum):
    USUARIO = "USUARIO"
    PEDIDO = "PEDIDO"
    PAGAMENTO = "PAGAMENTO"
    ESTOQUE = "ESTOQUE"


# RF17: pedidos visíveis para a cozinha da unidade
STATUS_VISIVEIS_COZINHA: frozenset[str] = frozenset(
    {
        StatusPedido.PAGAMENTO_APROVADO.value,
        StatusPedido.EM_PREPARO.value,
        StatusPedido.PRONTO.value,
    }
)

# Matriz de transições manuais de status (Seção 7.3 de docs/requisitos.md):
# mapeia status_destino -> (status_origem_exigido, perfil_autorizado)
TRANSICOES_STATUS_MANUAIS: dict[StatusAtualizacaoPedido, tuple[StatusPedido, PerfilUsuario]] = {
    StatusAtualizacaoPedido.EM_PREPARO: (
        StatusPedido.PAGAMENTO_APROVADO,
        PerfilUsuario.COZINHEIRO,
    ),
    StatusAtualizacaoPedido.PRONTO: (
        StatusPedido.EM_PREPARO,
        PerfilUsuario.COZINHEIRO,
    ),
    StatusAtualizacaoPedido.ENTREGUE: (
        StatusPedido.PRONTO,
        PerfilUsuario.ATENDENTE,
    ),
}
