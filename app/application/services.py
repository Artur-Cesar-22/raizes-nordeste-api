from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.schemas import (
    AuditoriaResponse,
    ClienteCreateRequest,
    ClienteResponse,
    ItemCardapioResponse,
    ItemEstoqueResponse,
    ItemPedidoResponse,
    PagamentoResponse,
    PedidoCreateRequest,
    PedidoDetalheResponse,
    PedidoResumoResponse,
    TokenResponse,
    UnidadeResponse,
)
from app.domain.enums import (
    AcaoAuditoria,
    CanalPedido,
    EntidadeAuditoria,
    MeioPagamento,
    OrigemAuditoria,
    PerfilUsuario,
    STATUS_VISIVEIS_COZINHA,
    StatusAtualizacaoPedido,
    StatusPagamento,
    StatusPedido,
    TRANSICOES_STATUS_MANUAIS,
)
from app.domain.exceptions import (
    AcessoNegadoError,
    ConflitoNegocioError,
    CredenciaisInvalidasError,
    GatewayIndisponivelError,
    RecursoNaoEncontradoError,
    ValidacaoNegocioError,
)
from app.infrastructure.database import iniciar_transacao_escrita
from app.infrastructure.gateway import GatewayPagamento
from app.infrastructure.models import (
    Estoque,
    ItemPedido,
    Pagamento,
    Pedido,
    Produto,
    RegistroAuditoria,
    Unidade,
    Usuario,
)
from app.infrastructure.security import (
    criar_access_token,
    gerar_hash_senha,
    verificar_senha,
)

CEM = Decimal("0.01")


def _formatar_reais(valor: Decimal) -> str:
    return f"R$ {valor.quantize(CEM):.2f}".replace(".", ",")


def _registrar_auditoria(
    db: Session,
    *,
    acao: AcaoAuditoria,
    entidade: EntidadeAuditoria,
    entidade_id: int,
    detalhes: str,
    origem: OrigemAuditoria,
    usuario_id: int | None = None,
    unidade_id: int | None = None,
) -> None:
    registro = RegistroAuditoria(
        usuario_id=usuario_id,
        unidade_id=unidade_id,
        acao=acao.value,
        entidade=entidade.value,
        entidade_id=entidade_id,
        detalhes=detalhes,
        origem=origem.value,
    )
    db.add(registro)


def _montar_pedido_resumo(pedido: Pedido) -> PedidoResumoResponse:
    return PedidoResumoResponse(
        id=pedido.id,
        clienteId=pedido.cliente_id,
        registradoPorId=pedido.registrado_por_id,
        unidadeId=pedido.unidade_id,
        canalPedido=CanalPedido(pedido.canal_pedido),
        status=StatusPedido(pedido.status),
        valorTotal=Decimal(pedido.valor_total).quantize(CEM),
        dataCriacao=pedido.data_criacao,
    )


def _montar_pedido_detalhe(
    pedido: Pedido, itens: list[ItemPedido]
) -> PedidoDetalheResponse:
    itens_resp = [
        ItemPedidoResponse(
            produtoId=item.produto_id,
            quantidade=item.quantidade,
            precoUnitario=Decimal(item.preco_unitario).quantize(CEM),
            subtotal=(Decimal(item.preco_unitario) * item.quantidade).quantize(CEM),
        )
        for item in itens
    ]
    return PedidoDetalheResponse(
        id=pedido.id,
        clienteId=pedido.cliente_id,
        registradoPorId=pedido.registrado_por_id,
        unidadeId=pedido.unidade_id,
        canalPedido=CanalPedido(pedido.canal_pedido),
        status=StatusPedido(pedido.status),
        valorTotal=Decimal(pedido.valor_total).quantize(CEM),
        dataCriacao=pedido.data_criacao,
        itens=itens_resp,
    )


# --- 4.1 Autenticação ---


def autenticar_usuario(db: Session, email: str, senha: str) -> TokenResponse:
    email_normalizado = email.strip().lower()
    usuario = db.scalar(select(Usuario).where(Usuario.email == email_normalizado))

    if usuario is None or not verificar_senha(usuario.senha_hash, senha):
        raise CredenciaisInvalidasError("E-mail ou senha inválidos.")

    token, expires_in = criar_access_token(
        usuario_id=usuario.id,
        perfil=usuario.perfil,
        unidade_id=usuario.unidade_id,
    )
    return TokenResponse(accessToken=token, tokenType="bearer", expiresIn=expires_in)


# --- 4.2 Clientes ---


def cadastrar_cliente(db: Session, dados: ClienteCreateRequest) -> ClienteResponse:
    iniciar_transacao_escrita(db)
    try:
        existente = db.scalar(select(Usuario).where(Usuario.email == dados.email))
        if existente is not None:
            raise ConflitoNegocioError("Já existe um usuário cadastrado com este e-mail.")

        usuario = Usuario(
            nome=dados.nome,
            email=dados.email,
            senha_hash=gerar_hash_senha(dados.senha),
            perfil=PerfilUsuario.CLIENTE.value,
            unidade_id=None,
        )
        db.add(usuario)
        db.flush()

        _registrar_auditoria(
            db,
            acao=AcaoAuditoria.CADASTRO_CLIENTE,
            entidade=EntidadeAuditoria.USUARIO,
            entidade_id=usuario.id,
            usuario_id=usuario.id,
            unidade_id=None,
            origem=OrigemAuditoria.USUARIO,
            detalhes=f"Cadastro de cliente realizado para {usuario.email}.",
        )

        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflitoNegocioError(
            "Já existe um usuário cadastrado com este e-mail."
        ) from exc
    except Exception:
        db.rollback()
        raise

    return ClienteResponse(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        perfil=PerfilUsuario(usuario.perfil),
    )


# --- 4.3 Unidades ---


def listar_unidades_ativas(db: Session) -> list[UnidadeResponse]:
    unidades = db.scalars(
        select(Unidade).where(Unidade.ativa.is_(True)).order_by(Unidade.id)
    ).all()
    return [
        UnidadeResponse(
            id=u.id,
            nome=u.nome,
            cidade=u.cidade,
            ativa=u.ativa,
        )
        for u in unidades
    ]


# --- 4.4 Cardápio ---


def consultar_cardapio(db: Session, unidade_id: int) -> list[ItemCardapioResponse]:
    unidade = db.get(Unidade, unidade_id)
    if unidade is None or not unidade.ativa:
        raise RecursoNaoEncontradoError("Unidade não encontrada ou inativa.")

    linhas = db.execute(
        select(Produto, Estoque)
        .join(Estoque, Estoque.produto_id == Produto.id)
        .where(
            Estoque.unidade_id == unidade_id,
            Produto.ativo.is_(True),
            Estoque.ativo_na_unidade.is_(True),
        )
        .order_by(Produto.id)
    ).all()

    return [
        ItemCardapioResponse(
            id=produto.id,
            nome=produto.nome,
            descricao=produto.descricao,
            preco=Decimal(produto.preco).quantize(CEM),
            disponivel=(estoque.quantidade_total - estoque.quantidade_reservada) > 0,
        )
        for produto, estoque in linhas
    ]


# --- 4.5.1 Criação de pedido ---


def criar_pedido(
    db: Session,
    usuario: Usuario,
    dados: PedidoCreateRequest,
) -> PedidoDetalheResponse:
    usuario_id = usuario.id
    perfil = PerfilUsuario(usuario.perfil)
    unidade_usuario_id = usuario.unidade_id

    if perfil not in (PerfilUsuario.CLIENTE, PerfilUsuario.ATENDENTE):
        raise AcessoNegadoError("Usuário sem permissão para registrar pedidos.")

    if perfil == PerfilUsuario.CLIENTE:
        if dados.clienteId is not None:
            raise ValidacaoNegocioError(
                "Cliente não deve informar o campo clienteId na requisição."
            )
        cliente_efetivo_id = usuario_id
    else:
        # ATENDENTE: RF13 restringe à própria unidade e ao canal BALCAO
        if unidade_usuario_id != dados.unidadeId:
            raise AcessoNegadoError(
                "Atendente somente pode registrar pedidos na unidade à qual está vinculado."
            )
        if dados.canalPedido != CanalPedido.BALCAO:
            raise AcessoNegadoError(
                "Atendente somente pode registrar pedidos pelo canal BALCAO."
            )
        if dados.clienteId is None:
            raise ValidacaoNegocioError(
                "Atendente deve informar o campo clienteId para registrar o pedido."
            )
        cliente_efetivo_id = dados.clienteId

    iniciar_transacao_escrita(db)
    try:
        if perfil == PerfilUsuario.ATENDENTE:
            cliente = db.get(Usuario, cliente_efetivo_id)
            if cliente is None:
                raise RecursoNaoEncontradoError("Cliente não encontrado.")
            if cliente.perfil != PerfilUsuario.CLIENTE.value:
                raise ValidacaoNegocioError(
                    "O clienteId informado deve pertencer a um usuário com perfil CLIENTE."
                )

        unidade = db.get(Unidade, dados.unidadeId)
        if unidade is None or not unidade.ativa:
            raise RecursoNaoEncontradoError("Unidade não encontrada ou inativa.")

        itens_ordenados = sorted(dados.itens, key=lambda i: i.produtoId)
        itens_preparados: list[tuple[Produto, Estoque, int, Decimal]] = []
        valor_total = Decimal("0.00")

        for item_req in itens_ordenados:
            produto = db.get(Produto, item_req.produtoId)
            if produto is None:
                raise RecursoNaoEncontradoError(
                    f"Produto {item_req.produtoId} não encontrado."
                )
            if not produto.ativo:
                raise ConflitoNegocioError(
                    f"Produto '{produto.nome}' indisponível no catálogo."
                )

            estoque = db.scalar(
                select(Estoque).where(
                    Estoque.unidade_id == dados.unidadeId,
                    Estoque.produto_id == produto.id,
                )
            )
            if estoque is None or not estoque.ativo_na_unidade:
                raise ConflitoNegocioError(
                    f"Produto '{produto.nome}' indisponível na unidade selecionada."
                )

            resultado_reserva = db.execute(
                update(Estoque)
                .where(
                    Estoque.id == estoque.id,
                    Estoque.ativo_na_unidade.is_(True),
                    (Estoque.quantidade_total - Estoque.quantidade_reservada)
                    >= item_req.quantidade,
                )
                .values(
                    quantidade_reservada=Estoque.quantidade_reservada
                    + item_req.quantidade
                )
            )
            if resultado_reserva.rowcount != 1:
                raise ConflitoNegocioError(
                    f"Estoque insuficiente para o produto '{produto.nome}'."
                )

            preco_unitario = Decimal(produto.preco).quantize(CEM)
            subtotal = (preco_unitario * item_req.quantidade).quantize(CEM)
            valor_total += subtotal
            itens_preparados.append((produto, estoque, item_req.quantidade, preco_unitario))

        valor_total = valor_total.quantize(CEM)

        pedido = Pedido(
            cliente_id=cliente_efetivo_id,
            registrado_por_id=usuario_id,
            unidade_id=dados.unidadeId,
            canal_pedido=dados.canalPedido.value,
            status=StatusPedido.AGUARDANDO_PAGAMENTO.value,
            valor_total=valor_total,
        )
        db.add(pedido)
        db.flush()

        # Preserva a ordem original informada na requisição ao salvar os itens
        itens_por_produto = {
            produto.id: (produto, estoque, qtd, preco)
            for produto, estoque, qtd, preco in itens_preparados
        }
        itens_salvos: list[ItemPedido] = []
        for item_req in dados.itens:
            produto, _estoque, qtd, preco = itens_por_produto[item_req.produtoId]
            item_model = ItemPedido(
                pedido_id=pedido.id,
                produto_id=produto.id,
                quantidade=qtd,
                preco_unitario=preco,
            )
            db.add(item_model)
            itens_salvos.append(item_model)

        _registrar_auditoria(
            db,
            acao=AcaoAuditoria.CRIACAO_PEDIDO,
            entidade=EntidadeAuditoria.PEDIDO,
            entidade_id=pedido.id,
            usuario_id=usuario_id,
            unidade_id=dados.unidadeId,
            origem=OrigemAuditoria.USUARIO,
            detalhes=(
                f"Pedido #{pedido.id} criado no canal {dados.canalPedido.value} "
                f"com valor total de {_formatar_reais(valor_total)}."
            ),
        )

        for produto, _estoque, qtd, _preco in itens_preparados:
            _registrar_auditoria(
                db,
                acao=AcaoAuditoria.RESERVA_ESTOQUE,
                entidade=EntidadeAuditoria.PEDIDO,
                entidade_id=pedido.id,
                usuario_id=usuario_id,
                unidade_id=dados.unidadeId,
                origem=OrigemAuditoria.SISTEMA,
                detalhes=(
                    f"Pedido #{pedido.id}: reservadas {qtd} unidade(s) do produto "
                    f"#{produto.id} ({produto.nome})."
                ),
            )

        db.commit()
    except Exception:
        db.rollback()
        raise

    return _montar_pedido_detalhe(pedido, itens_salvos)


# --- 4.5.2 Listagem de pedidos ---


def listar_pedidos(
    db: Session,
    usuario: Usuario,
    canal_pedido: CanalPedido | None = None,
    status: StatusPedido | None = None,
) -> list[PedidoResumoResponse]:
    perfil = PerfilUsuario(usuario.perfil)
    if perfil not in (
        PerfilUsuario.CLIENTE,
        PerfilUsuario.ATENDENTE,
        PerfilUsuario.COZINHEIRO,
        PerfilUsuario.GERENTE,
    ):
        raise AcessoNegadoError("Usuário sem permissão para consultar pedidos.")

    stmt = select(Pedido)

    if perfil == PerfilUsuario.CLIENTE:
        stmt = stmt.where(Pedido.cliente_id == usuario.id)
    elif perfil == PerfilUsuario.COZINHEIRO:
        # RF17: cozinha visualiza apenas pedidos aprovados/em preparo/prontos da sua unidade
        stmt = stmt.where(
            Pedido.unidade_id == usuario.unidade_id,
            Pedido.status.in_(STATUS_VISIVEIS_COZINHA),
        )
    else:
        stmt = stmt.where(Pedido.unidade_id == usuario.unidade_id)

    if canal_pedido is not None:
        stmt = stmt.where(Pedido.canal_pedido == canal_pedido.value)
    if status is not None:
        stmt = stmt.where(Pedido.status == status.value)

    pedidos = db.scalars(
        stmt.order_by(Pedido.data_criacao.desc(), Pedido.id.desc())
    ).all()
    return [_montar_pedido_resumo(p) for p in pedidos]


# --- 4.5.3 Detalhamento de pedido ---


def detalhar_pedido(
    db: Session, usuario: Usuario, pedido_id: int
) -> PedidoDetalheResponse:
    perfil = PerfilUsuario(usuario.perfil)
    if perfil not in (
        PerfilUsuario.CLIENTE,
        PerfilUsuario.ATENDENTE,
        PerfilUsuario.COZINHEIRO,
        PerfilUsuario.GERENTE,
    ):
        raise AcessoNegadoError("Usuário sem permissão para consultar pedidos.")

    pedido = db.get(Pedido, pedido_id)
    if pedido is None:
        raise RecursoNaoEncontradoError("Pedido não encontrado.")

    if perfil == PerfilUsuario.CLIENTE:
        if pedido.cliente_id != usuario.id:
            raise AcessoNegadoError("Cliente somente pode consultar seus próprios pedidos.")
    elif perfil == PerfilUsuario.COZINHEIRO:
        if pedido.unidade_id != usuario.unidade_id:
            raise AcessoNegadoError(
                "Usuário somente pode consultar pedidos da sua própria unidade."
            )
        if pedido.status not in STATUS_VISIVEIS_COZINHA:
            raise AcessoNegadoError(
                "Cozinheiro somente pode consultar pedidos com pagamento aprovado ou em preparo."
            )
    else:
        if pedido.unidade_id != usuario.unidade_id:
            raise AcessoNegadoError(
                "Usuário somente pode consultar pedidos da sua própria unidade."
            )

    itens = db.scalars(
        select(ItemPedido)
        .where(ItemPedido.pedido_id == pedido.id)
        .order_by(ItemPedido.id)
    ).all()

    return _montar_pedido_detalhe(pedido, list(itens))


# --- 4.5.4 Atualização de status do pedido ---


def atualizar_status_pedido(
    db: Session,
    usuario: Usuario,
    pedido_id: int,
    novo_status: StatusAtualizacaoPedido,
) -> PedidoResumoResponse:
    usuario_id = usuario.id
    perfil = PerfilUsuario(usuario.perfil)
    unidade_usuario_id = usuario.unidade_id

    if perfil not in (PerfilUsuario.COZINHEIRO, PerfilUsuario.ATENDENTE):
        raise AcessoNegadoError("Usuário sem permissão para atualizar o status de pedidos.")

    status_origem_exigido, perfil_autorizado = TRANSICOES_STATUS_MANUAIS[novo_status]
    if perfil != perfil_autorizado:
        raise AcessoNegadoError(
            f"O perfil {perfil.value} não possui permissão para alterar o pedido para {novo_status.value}."
        )

    iniciar_transacao_escrita(db)
    try:
        pedido = db.get(Pedido, pedido_id)
        if pedido is None:
            raise RecursoNaoEncontradoError("Pedido não encontrado.")

        if pedido.unidade_id != unidade_usuario_id:
            raise AcessoNegadoError(
                "Usuário somente pode atualizar pedidos da sua própria unidade."
            )

        status_anterior = pedido.status
        if status_anterior != status_origem_exigido.value:
            raise ConflitoNegocioError(
                f"Transição inválida de '{status_anterior}' para '{novo_status.value}'."
            )

        resultado = db.execute(
            update(Pedido)
            .where(
                Pedido.id == pedido.id,
                Pedido.status == status_origem_exigido.value,
            )
            .values(status=novo_status.value)
        )
        if resultado.rowcount != 1:
            raise ConflitoNegocioError(
                "O status do pedido foi alterado concorrentemente e não permite esta transição."
            )

        _registrar_auditoria(
            db,
            acao=AcaoAuditoria.ALTERACAO_STATUS_PEDIDO,
            entidade=EntidadeAuditoria.PEDIDO,
            entidade_id=pedido.id,
            usuario_id=usuario_id,
            unidade_id=pedido.unidade_id,
            origem=OrigemAuditoria.USUARIO,
            detalhes=(
                f"Status do pedido #{pedido.id} alterado de "
                f"{status_anterior} para {novo_status.value}."
            ),
        )

        db.commit()
        db.refresh(pedido)
    except Exception:
        db.rollback()
        raise

    return _montar_pedido_resumo(pedido)


# --- 4.6 Pagamentos ---


def processar_pagamento(
    db: Session,
    usuario: Usuario,
    pedido_id: int,
    meio_pagamento: MeioPagamento,
    gateway: GatewayPagamento,
) -> PagamentoResponse:
    usuario_id = usuario.id
    perfil = PerfilUsuario(usuario.perfil)
    unidade_usuario_id = usuario.unidade_id

    if perfil not in (PerfilUsuario.CLIENTE, PerfilUsuario.ATENDENTE):
        raise AcessoNegadoError("Usuário sem permissão para processar pagamentos.")

    iniciar_transacao_escrita(db)
    try:
        pedido = db.get(Pedido, pedido_id)
        if pedido is None:
            raise RecursoNaoEncontradoError("Pedido não encontrado.")

        if perfil == PerfilUsuario.CLIENTE and pedido.cliente_id != usuario_id:
            raise AcessoNegadoError(
                "Cliente somente pode realizar pagamentos dos seus próprios pedidos."
            )
        if perfil == PerfilUsuario.ATENDENTE and pedido.unidade_id != unidade_usuario_id:
            raise AcessoNegadoError(
                "Atendente somente pode processar pagamentos de pedidos da sua unidade."
            )

        pagamento_existente = db.scalar(
            select(Pagamento).where(Pagamento.pedido_id == pedido.id)
        )
        if (
            pagamento_existente is not None
            or pedido.status != StatusPedido.AGUARDANDO_PAGAMENTO.value
        ):
            raise ConflitoNegocioError(
                "Este pedido já possui pagamento processado ou não está aguardando pagamento."
            )

        valor_pedido = Decimal(pedido.valor_total).quantize(CEM)

        resultado_gateway = gateway.processar(
            pedido_id=pedido.id,
            valor=valor_pedido,
            meio_pagamento=meio_pagamento,
        )
        if resultado_gateway not in (StatusPagamento.APROVADO, StatusPagamento.NEGADO):
            raise GatewayIndisponivelError(
                "Resposta inesperada do gateway de pagamento simulado."
            )

        novo_status_pedido = (
            StatusPedido.PAGAMENTO_APROVADO
            if resultado_gateway == StatusPagamento.APROVADO
            else StatusPedido.PAGAMENTO_NEGADO
        )

        atualizacao_pedido = db.execute(
            update(Pedido)
            .where(
                Pedido.id == pedido.id,
                Pedido.status == StatusPedido.AGUARDANDO_PAGAMENTO.value,
            )
            .values(status=novo_status_pedido.value)
        )
        if atualizacao_pedido.rowcount != 1:
            raise ConflitoNegocioError(
                "Pagamento já processado ou status do pedido incompatível."
            )

        pagamento = Pagamento(
            pedido_id=pedido.id,
            status=resultado_gateway.value,
            valor=valor_pedido,
            meio_pagamento=meio_pagamento.value,
        )
        db.add(pagamento)
        db.flush()

        itens = db.scalars(
            select(ItemPedido)
            .where(ItemPedido.pedido_id == pedido.id)
            .order_by(ItemPedido.produto_id)
        ).all()

        if resultado_gateway == StatusPagamento.APROVADO:
            _registrar_auditoria(
                db,
                acao=AcaoAuditoria.APROVACAO_PAGAMENTO,
                entidade=EntidadeAuditoria.PEDIDO,
                entidade_id=pedido.id,
                usuario_id=usuario_id,
                unidade_id=pedido.unidade_id,
                origem=OrigemAuditoria.SISTEMA,
                detalhes=(
                    f"Pagamento #{pagamento.id} do pedido #{pedido.id} aprovado "
                    f"via {meio_pagamento.value} no valor de {_formatar_reais(valor_pedido)}."
                ),
            )
            for item in itens:
                res_estoque = db.execute(
                    update(Estoque)
                    .where(
                        Estoque.unidade_id == pedido.unidade_id,
                        Estoque.produto_id == item.produto_id,
                        Estoque.quantidade_reservada >= item.quantidade,
                        Estoque.quantidade_total >= item.quantidade,
                    )
                    .values(
                        quantidade_total=Estoque.quantidade_total - item.quantidade,
                        quantidade_reservada=Estoque.quantidade_reservada - item.quantidade,
                    )
                )
                if res_estoque.rowcount != 1:
                    raise ConflitoNegocioError(
                        "Inconsistência no estoque reservado ao efetivar a baixa."
                    )

                _registrar_auditoria(
                    db,
                    acao=AcaoAuditoria.BAIXA_ESTOQUE,
                    entidade=EntidadeAuditoria.PEDIDO,
                    entidade_id=pedido.id,
                    usuario_id=usuario_id,
                    unidade_id=pedido.unidade_id,
                    origem=OrigemAuditoria.SISTEMA,
                    detalhes=(
                        f"Pedido #{pedido.id}: baixa definitiva de {item.quantidade} unidade(s) "
                        f"do produto #{item.produto_id} (total e reserva reduzidos)."
                    ),
                )
        else:
            _registrar_auditoria(
                db,
                acao=AcaoAuditoria.NEGACAO_PAGAMENTO,
                entidade=EntidadeAuditoria.PEDIDO,
                entidade_id=pedido.id,
                usuario_id=usuario_id,
                unidade_id=pedido.unidade_id,
                origem=OrigemAuditoria.SISTEMA,
                detalhes=(
                    f"Pagamento #{pagamento.id} do pedido #{pedido.id} negado "
                    f"via {meio_pagamento.value} no valor de {_formatar_reais(valor_pedido)}."
                ),
            )
            for item in itens:
                res_estoque = db.execute(
                    update(Estoque)
                    .where(
                        Estoque.unidade_id == pedido.unidade_id,
                        Estoque.produto_id == item.produto_id,
                        Estoque.quantidade_reservada >= item.quantidade,
                    )
                    .values(
                        quantidade_reservada=Estoque.quantidade_reservada - item.quantidade
                    )
                )
                if res_estoque.rowcount != 1:
                    raise ConflitoNegocioError(
                        "Inconsistência no estoque reservado ao liberar a reserva."
                    )

                _registrar_auditoria(
                    db,
                    acao=AcaoAuditoria.LIBERACAO_ESTOQUE,
                    entidade=EntidadeAuditoria.PEDIDO,
                    entidade_id=pedido.id,
                    usuario_id=usuario_id,
                    unidade_id=pedido.unidade_id,
                    origem=OrigemAuditoria.SISTEMA,
                    detalhes=(
                        f"Pedido #{pedido.id}: liberada reserva de {item.quantidade} unidade(s) "
                        f"do produto #{item.produto_id} após negativa de pagamento."
                    ),
                )

        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflitoNegocioError(
            "Este pedido já possui um registro de pagamento."
        ) from exc
    except Exception:
        db.rollback()
        raise

    return PagamentoResponse(
        id=pagamento.id,
        pedidoId=pagamento.pedido_id,
        status=StatusPagamento(pagamento.status),
        statusPedido=novo_status_pedido,
        valor=Decimal(pagamento.valor).quantize(CEM),
        meioPagamento=MeioPagamento(pagamento.meio_pagamento),
        dataCriacao=pagamento.data_criacao,
    )


# --- 4.7 Estoque ---


def consultar_estoque_unidade(
    db: Session, usuario: Usuario, unidade_id: int
) -> list[ItemEstoqueResponse]:
    if usuario.perfil != PerfilUsuario.GERENTE.value:
        raise AcessoNegadoError("Somente gerentes podem consultar o estoque da unidade.")

    unidade = db.get(Unidade, unidade_id)
    if unidade is None:
        raise RecursoNaoEncontradoError("Unidade não encontrada.")

    if usuario.unidade_id != unidade_id:
        raise AcessoNegadoError(
            "Gerente somente pode consultar o estoque da unidade à qual está vinculado."
        )

    linhas = db.execute(
        select(Estoque, Produto)
        .join(Produto, Produto.id == Estoque.produto_id)
        .where(Estoque.unidade_id == unidade_id)
        .order_by(Produto.id)
    ).all()

    return [
        ItemEstoqueResponse(
            produtoId=produto.id,
            nome=produto.nome,
            quantidadeTotal=estoque.quantidade_total,
            quantidadeReservada=estoque.quantidade_reservada,
            quantidadeDisponivel=estoque.quantidade_total - estoque.quantidade_reservada,
            ativoNaUnidade=estoque.ativo_na_unidade,
        )
        for estoque, produto in linhas
    ]


# --- 4.8 Auditoria ---


def consultar_auditoria(
    db: Session,
    usuario: Usuario,
    usuario_id: int | None = None,
    unidade_id: int | None = None,
    entidade: str | None = None,
    entidade_id: int | None = None,
    acao: str | None = None,
) -> list[AuditoriaResponse]:
    if usuario.perfil != PerfilUsuario.ADMINISTRADOR.value:
        raise AcessoNegadoError(
            "Somente administradores podem consultar os registros de auditoria."
        )

    stmt = select(RegistroAuditoria)

    if usuario_id is not None:
        stmt = stmt.where(RegistroAuditoria.usuario_id == usuario_id)
    if unidade_id is not None:
        stmt = stmt.where(RegistroAuditoria.unidade_id == unidade_id)
    if entidade is not None:
        stmt = stmt.where(RegistroAuditoria.entidade == entidade.strip().upper())
    if entidade_id is not None:
        stmt = stmt.where(RegistroAuditoria.entidade_id == entidade_id)
    if acao is not None:
        stmt = stmt.where(RegistroAuditoria.acao == acao.strip().upper())

    registros = db.scalars(
        stmt.order_by(RegistroAuditoria.data_hora.desc(), RegistroAuditoria.id.desc())
    ).all()

    return [
        AuditoriaResponse(
            id=reg.id,
            usuarioId=reg.usuario_id,
            unidadeId=reg.unidade_id,
            acao=reg.acao,
            entidade=reg.entidade,
            entidadeId=reg.entidade_id,
            dataHora=reg.data_hora,
            detalhes=reg.detalhes,
            origem=OrigemAuditoria(reg.origem),
        )
        for reg in registros
    ]
