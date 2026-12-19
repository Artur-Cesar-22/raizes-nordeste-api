from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_gateway_pagamento, obter_usuario_atual
from app.api.schemas import (
    AuditoriaResponse,
    ClienteCreateRequest,
    ClienteResponse,
    ErroResponse,
    ErroValidacaoResponse,
    ItemCardapioResponse,
    ItemEstoqueResponse,
    LoginRequest,
    PagamentoCreateRequest,
    PagamentoResponse,
    PedidoCreateRequest,
    PedidoDetalheResponse,
    PedidoResumoResponse,
    PedidoStatusUpdateRequest,
    TokenResponse,
    UnidadeResponse,
)
from app.application import services
from app.domain.enums import CanalPedido, StatusPedido
from app.infrastructure.database import get_db
from app.infrastructure.gateway import GatewayPagamento
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/api/v1")


def _erro_doc(descricao: str, exemplo: str) -> dict:
    return {
        "model": ErroResponse,
        "description": descricao,
        "content": {"application/json": {"example": {"detail": exemplo}}},
    }


RESP_401 = _erro_doc(
    "Autenticação ausente, inválida ou expirada.",
    "Autenticação Bearer obrigatória.",
)
RESP_422 = {
    "model": ErroValidacaoResponse,
    "description": "Dados da requisição ou parâmetros inválidos (campos extras são rejeitados).",
}


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    tags=["Autenticação"],
    summary="Autenticar usuário e gerar token JWT",
    description=(
        "Valida e-mail e senha (Argon2id) e retorna um token JWT Bearer válido por 60 minutos. "
        "Retorna mensagem genérica em caso de falha para não expor se o e-mail existe."
    ),
    responses={
        401: _erro_doc("Credenciais inválidas.", "E-mail ou senha inválidos."),
        422: RESP_422,
    },
)
def login(
    dados: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    return services.autenticar_usuario(db, email=dados.email, senha=dados.senha)


@router.post(
    "/clientes",
    response_model=ClienteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Clientes"],
    summary="Cadastrar novo cliente",
    description=(
        "Realiza cadastro público de cliente com perfil fixo `CLIENTE`, e-mail normalizado "
        "em minúsculas, hash Argon2id e registro automático na auditoria."
    ),
    responses={
        409: _erro_doc(
            "E-mail já cadastrado.",
            "Já existe um usuário cadastrado com este e-mail.",
        ),
        422: RESP_422,
    },
)
def cadastrar_cliente(
    dados: ClienteCreateRequest,
    db: Session = Depends(get_db),
) -> ClienteResponse:
    return services.cadastrar_cliente(db, dados)


@router.get(
    "/unidades",
    response_model=list[UnidadeResponse],
    status_code=status.HTTP_200_OK,
    tags=["Unidades e Cardápio"],
    summary="Listar unidades ativas",
    description="Retorna todas as unidades ativas da rede Raízes do Nordeste.",
)
def listar_unidades(
    db: Session = Depends(get_db),
) -> list[UnidadeResponse]:
    return services.listar_unidades_ativas(db)


@router.get(
    "/unidades/{id}/cardapio",
    response_model=list[ItemCardapioResponse],
    status_code=status.HTTP_200_OK,
    tags=["Unidades e Cardápio"],
    summary="Consultar cardápio disponível da unidade",
    description=(
        "Lista produtos ativos globalmente e na unidade consultada, exibindo o preço do catálogo "
        "e o indicador `disponivel` sem expor quantidades internas de estoque."
    ),
    responses={
        404: _erro_doc(
            "Unidade não encontrada ou inativa.",
            "Unidade não encontrada ou inativa.",
        ),
        422: RESP_422,
    },
)
def consultar_cardapio(
    id: int = Path(..., gt=0, description="Identificador da unidade"),
    db: Session = Depends(get_db),
) -> list[ItemCardapioResponse]:
    return services.consultar_cardapio(db, unidade_id=id)


@router.post(
    "/pedidos",
    response_model=PedidoDetalheResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Pedidos"],
    summary="Criar novo pedido e reservar estoque",
    description=(
        "Registra pedido com cálculo de preços no servidor, reserva atômica de estoque "
        "(`BEGIN IMMEDIATE`) e auditoria na mesma transação. `ATENDENTE` só pode operar "
        "na própria unidade, informando `clienteId` e usando o canal `BALCAO` (RF13)."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Perfil sem permissão, outra unidade ou canal não permitido para atendente (RF13).",
            "Atendente somente pode registrar pedidos pelo canal BALCAO.",
        ),
        404: _erro_doc(
            "Unidade, produto ou cliente não encontrado.",
            "Produto 9999 não encontrado.",
        ),
        409: _erro_doc(
            "Estoque insuficiente ou produto indisponível na unidade.",
            "Estoque insuficiente para o produto 'Tapioca com queijo coalho'.",
        ),
        422: RESP_422,
    },
)
def criar_pedido(
    dados: PedidoCreateRequest,
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
) -> PedidoDetalheResponse:
    return services.criar_pedido(db, usuario=usuario, dados=dados)


@router.get(
    "/pedidos",
    response_model=list[PedidoResumoResponse],
    status_code=status.HTTP_200_OK,
    tags=["Pedidos"],
    summary="Listar pedidos conforme permissões do perfil",
    description=(
        "Lista pedidos do mais recente para o mais antigo respeitando o perfil: "
        "`CLIENTE` vê apenas os próprios; `ATENDENTE` e `GERENTE` veem os da sua unidade; "
        "`COZINHEIRO` vê apenas `PAGAMENTO_APROVADO`, `EM_PREPARO` e `PRONTO` da sua unidade (RF17)."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Perfil sem permissão para consultar pedidos (ex.: ADMINISTRADOR).",
            "Usuário sem permissão para consultar pedidos.",
        ),
        422: RESP_422,
    },
)
def listar_pedidos(
    canalPedido: CanalPedido | None = Query(default=None),
    status_filtro: StatusPedido | None = Query(default=None, alias="status"),
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
) -> list[PedidoResumoResponse]:
    return services.listar_pedidos(
        db,
        usuario=usuario,
        canal_pedido=canalPedido,
        status=status_filtro,
    )


@router.get(
    "/pedidos/{id}",
    response_model=PedidoDetalheResponse,
    status_code=status.HTTP_200_OK,
    tags=["Pedidos"],
    summary="Detalhar pedido com itens e preços históricos",
    description=(
        "Retorna os detalhes e itens de um pedido com os preços históricos gravados no momento da compra, "
        "validando titularidade, unidade e escopo da cozinha (RF17/RF18)."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Sem permissão para acessar este pedido.",
            "Cliente somente pode consultar seus próprios pedidos.",
        ),
        404: _erro_doc("Pedido não encontrado.", "Pedido não encontrado."),
        422: RESP_422,
    },
)
def detalhar_pedido(
    id: int = Path(..., gt=0, description="Identificador do pedido"),
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
) -> PedidoDetalheResponse:
    return services.detalhar_pedido(db, usuario=usuario, pedido_id=id)


@router.patch(
    "/pedidos/{id}/status",
    response_model=PedidoResumoResponse,
    status_code=status.HTTP_200_OK,
    tags=["Pedidos"],
    summary="Atualizar status do pedido (preparo e entrega)",
    description=(
        "Atualiza o status operacional conforme a matriz de transições: "
        "`COZINHEIRO` avança `PAGAMENTO_APROVADO -> EM_PREPARO -> PRONTO`; "
        "`ATENDENTE` confirma `PRONTO -> ENTREGUE`, sempre na própria unidade."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Perfil sem permissão para a transição ou pedido de outra unidade.",
            "Usuário somente pode atualizar pedidos da sua própria unidade.",
        ),
        404: _erro_doc("Pedido não encontrado.", "Pedido não encontrado."),
        409: _erro_doc(
            "Transição inválida para o estado atual do pedido.",
            "Transição inválida de 'PAGAMENTO_APROVADO' para 'PRONTO'.",
        ),
        422: RESP_422,
    },
)
def atualizar_status_pedido(
    dados: PedidoStatusUpdateRequest,
    id: int = Path(..., gt=0, description="Identificador do pedido"),
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
) -> PedidoResumoResponse:
    return services.atualizar_status_pedido(
        db,
        usuario=usuario,
        pedido_id=id,
        novo_status=dados.status,
    )


@router.post(
    "/pedidos/{id}/pagamento",
    response_model=PagamentoResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Pagamentos"],
    summary="Processar pagamento simulado (mock) do pedido",
    description=(
        "Processa um único pagamento por pedido via Gateway Mock (`RAIZES_MOCK_RESULTADO`). "
        "Na aprovação, efetiva baixa definitiva (total e reserva); na negativa, libera a reserva "
        "e marca `PAGAMENTO_NEGADO`. Tudo ocorre em uma única transação."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Sem permissão para pagar este pedido.",
            "Cliente somente pode realizar pagamentos dos seus próprios pedidos.",
        ),
        404: _erro_doc("Pedido não encontrado.", "Pedido não encontrado."),
        409: _erro_doc(
            "Pedido já possui pagamento processado ou status incompatível.",
            "Este pedido já possui pagamento processado ou não está aguardando pagamento.",
        ),
        422: RESP_422,
        503: _erro_doc(
            "Resposta inesperada do gateway simulado (DM07); reserva e status preservados.",
            "Resposta inesperada do gateway de pagamento simulado.",
        ),
    },
)
def processar_pagamento(
    dados: PagamentoCreateRequest,
    id: int = Path(..., gt=0, description="Identificador do pedido"),
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
    gateway: GatewayPagamento = Depends(get_gateway_pagamento),
) -> PagamentoResponse:
    return services.processar_pagamento(
        db,
        usuario=usuario,
        pedido_id=id,
        meio_pagamento=dados.meioPagamento,
        gateway=gateway,
    )


@router.get(
    "/unidades/{id}/estoque",
    response_model=list[ItemEstoqueResponse],
    status_code=status.HTTP_200_OK,
    tags=["Estoque"],
    summary="Consultar estoque da unidade (somente gerente)",
    description=(
        "Retorna todos os registros de estoque da unidade vinculada ao gerente autenticado "
        "(incluindo produtos indisponíveis ou inativos na unidade)."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Perfil diferente de GERENTE ou tentativa de acesso a outra unidade.",
            "Gerente somente pode consultar o estoque da unidade à qual está vinculado.",
        ),
        404: _erro_doc("Unidade não encontrada.", "Unidade não encontrada."),
        422: RESP_422,
    },
)
def consultar_estoque(
    id: int = Path(..., gt=0, description="Identificador da unidade"),
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
) -> list[ItemEstoqueResponse]:
    return services.consultar_estoque_unidade(db, usuario=usuario, unidade_id=id)


@router.get(
    "/auditoria",
    response_model=list[AuditoriaResponse],
    status_code=status.HTTP_200_OK,
    tags=["Auditoria"],
    summary="Consultar registros de auditoria (somente administrador)",
    description=(
        "Consulta registros de auditoria gerados automaticamente pelo back-end, "
        "do mais recente para o mais antigo, com filtros opcionais combináveis."
    ),
    responses={
        401: RESP_401,
        403: _erro_doc(
            "Somente perfil ADMINISTRADOR pode consultar auditoria.",
            "Somente administradores podem consultar os registros de auditoria.",
        ),
        422: RESP_422,
    },
)
def consultar_auditoria(
    usuarioId: int | None = Query(default=None, gt=0),
    unidadeId: int | None = Query(default=None, gt=0),
    entidade: str | None = Query(default=None, min_length=1, max_length=50),
    entidadeId: int | None = Query(default=None, gt=0),
    acao: str | None = Query(default=None, min_length=1, max_length=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    db: Session = Depends(get_db),
) -> list[AuditoriaResponse]:
    return services.consultar_auditoria(
        db,
        usuario=usuario,
        usuario_id=usuarioId,
        unidade_id=unidadeId,
        entidade=entidade,
        entidade_id=entidadeId,
        acao=acao,
    )
