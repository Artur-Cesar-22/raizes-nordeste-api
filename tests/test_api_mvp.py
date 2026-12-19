from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.infrastructure.database import criar_engine
from app.infrastructure.models import Estoque, Pagamento, Pedido, RegistroAuditoria
from app.infrastructure.security import criar_access_token, obter_jwt_secret
from tests.conftest import SENHA_TESTE


# ==============================================================================
# 1. AUTENTICAÇÃO E SEGURANÇA (RF08, RNF01, RNF02)
# ==============================================================================


def test_login_sucesso_e_normalizacao_email(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "  CLIENTE@RAIZES.TEST ", "senha": SENHA_TESTE},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["tokenType"] == "bearer"
    assert body["expiresIn"] == 3600
    assert isinstance(body["accessToken"], str) and len(body["accessToken"]) > 20
    assert "senha" not in body and "senhaHash" not in body


def test_login_credenciais_invalidas_mensagem_generica(client):
    r_senha = client.post(
        "/api/v1/auth/login",
        json={"email": "cliente@raizes.test", "senha": "SenhaErrada999!"},
    )
    r_email = client.post(
        "/api/v1/auth/login",
        json={"email": "inexistente@raizes.test", "senha": SENHA_TESTE},
    )
    assert r_senha.status_code == 401
    assert r_email.status_code == 401
    assert r_senha.json()["detail"] == r_email.json()["detail"]


def test_acesso_protegido_sem_token_invalido_e_expirado(client, dados_iniciais):
    # Sem token
    assert client.get("/api/v1/pedidos").status_code == 401

    # Token malformado
    assert (
        client.get(
            "/api/v1/pedidos", headers={"Authorization": "Bearer token-invalido"}
        ).status_code
        == 401
    )

    # Token expirado
    token_expirado, _ = criar_access_token(
        usuario_id=dados_iniciais["usuarios"]["cliente"],
        perfil="CLIENTE",
        unidade_id=None,
        expires_in=-10,
    )
    assert (
        client.get(
            "/api/v1/pedidos",
            headers={"Authorization": f"Bearer {token_expirado}"},
        ).status_code
        == 401
    )


def test_validacao_422_nao_expoe_senha_na_resposta(client):
    senha_curta = "12345"
    resp = client.post(
        "/api/v1/clientes",
        json={
            "nome": "Joao",
            "email": "joao.curta@example.com",
            "senha": senha_curta,
        },
    )
    assert resp.status_code == 422
    assert senha_curta not in resp.text
    for erro in resp.json()["detail"]:
        assert "input" not in erro
        assert "ctx" not in erro


def test_erro_ao_iniciar_sem_jwt_secret(monkeypatch):
    monkeypatch.delenv("RAIZES_JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        obter_jwt_secret()


# ==============================================================================
# 2. CADASTRO DE CLIENTES (RF07)
# ==============================================================================


def test_cadastrar_cliente_sucesso_auditoria_e_login(client, headers_perfil):
    resp = client.post(
        "/api/v1/clientes",
        json={
            "nome": "Maria Teste",
            "email": "Maria.Teste@Example.com",
            "senha": "SenhaNovaCliente123!",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["nome"] == "Maria Teste"
    assert body["email"] == "maria.teste@example.com"
    assert body["perfil"] == "CLIENTE"
    assert "senha" not in body and "senha_hash" not in body

    # Duplicado (case-insensitive) -> 409
    dup = client.post(
        "/api/v1/clientes",
        json={
            "nome": "Maria Outra",
            "email": "MARIA.TESTE@example.com",
            "senha": "SenhaNovaCliente123!",
        },
    )
    assert dup.status_code == 409

    # Novo cliente consegue autenticar
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "maria.teste@example.com", "senha": "SenhaNovaCliente123!"},
    )
    assert login.status_code == 200

    # Auditoria registrada
    aud = client.get(
        f"/api/v1/auditoria?entidade=USUARIO&entidadeId={body['id']}",
        headers=headers_perfil("admin@raizes.test"),
    )
    assert aud.status_code == 200
    assert any(r["acao"] == "CADASTRO_CLIENTE" for r in aud.json())


def test_cadastrar_cliente_rejeita_campos_extras_perfil_e_unidade(client):
    r_perfil = client.post(
        "/api/v1/clientes",
        json={
            "nome": "Invasor",
            "email": "invasor@example.com",
            "senha": "SenhaForte123!",
            "perfil": "ADMINISTRADOR",
        },
    )
    assert r_perfil.status_code == 422

    r_unidade = client.post(
        "/api/v1/clientes",
        json={
            "nome": "Invasor 2",
            "email": "invasor2@example.com",
            "senha": "SenhaForte123!",
            "unidadeId": 1,
        },
    )
    assert r_unidade.status_code == 422


# ==============================================================================
# 3. UNIDADES E CARDÁPIO (RF01, RF12)
# ==============================================================================


def test_listar_unidades_apenas_ativas(client):
    resp = client.get("/api/v1/unidades")
    assert resp.status_code == 200
    unidades = resp.json()
    assert len(unidades) == 2
    cidades = {u["cidade"] for u in unidades}
    assert cidades == {"Natal", "Recife"}
    assert all(u["ativa"] is True for u in unidades)


def test_consultar_cardapio_unidade_ativa_inativa_e_disponibilidade(
    client, dados_iniciais, session_factory
):
    natal_id = dados_iniciais["natal_id"]
    recife_id = dados_iniciais["recife_id"]
    inativa_id = dados_iniciais["inativa_id"]

    # Zera saldo disponível do produto 1 em Natal para validar disponivel=False
    with session_factory() as db:
        est = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id,
                Estoque.produto_id == dados_iniciais["produtos"][0],
            )
        )
        est.quantidade_reservada = est.quantidade_total
        db.commit()

    resp = client.get(f"/api/v1/unidades/{natal_id}/cardapio")
    assert resp.status_code == 200
    itens = resp.json()
    # Apenas os 5 produtos ativos globalmente (o 6o é inativo)
    assert len(itens) == 5
    assert itens[0]["preco"] == "10.00"
    assert itens[0]["disponivel"] is False
    assert itens[1]["preco"] == "15.00"
    assert itens[1]["disponivel"] is True
    # Não expõe quantidades internas
    assert "quantidadeTotal" not in itens[0]
    assert "quantidadeReservada" not in itens[0]

    # Recife tem 1 produto inativo na unidade -> 4 itens no cardápio
    resp_recife = client.get(f"/api/v1/unidades/{recife_id}/cardapio")
    assert resp_recife.status_code == 200
    assert len(resp_recife.json()) == 4

    # Unidade inativa ou inexistente -> 404; id inválido -> 422
    assert client.get(f"/api/v1/unidades/{inativa_id}/cardapio").status_code == 404
    assert client.get("/api/v1/unidades/9999/cardapio").status_code == 404
    assert client.get("/api/v1/unidades/0/cardapio").status_code == 422


# ==============================================================================
# 4. CRIAÇÃO DE PEDIDOS, CA01–CA06 E RF13
# ==============================================================================


def test_ca01_criar_pedido_cliente_calculo_servidor_e_reserva(
    client, headers_perfil, dados_iniciais, session_factory
):
    natal_id = dados_iniciais["natal_id"]
    resp = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": natal_id,
            "canalPedido": "APP",
            "itens": [
                {"produtoId": dados_iniciais["produtos"][0], "quantidade": 2},  # 2 * 10
                {"produtoId": dados_iniciais["produtos"][1], "quantidade": 1},  # 1 * 15
            ],
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "AGUARDANDO_PAGAMENTO"
    assert body["canalPedido"] == "APP"
    assert body["valorTotal"] == "35.00"
    assert body["clienteId"] == dados_iniciais["usuarios"]["cliente"]
    assert body["registradoPorId"] == dados_iniciais["usuarios"]["cliente"]
    assert body["dataCriacao"].endswith("Z")
    assert body["itens"] == [
        {
            "produtoId": dados_iniciais["produtos"][0],
            "quantidade": 2,
            "precoUnitario": "10.00",
            "subtotal": "20.00",
        },
        {
            "produtoId": dados_iniciais["produtos"][1],
            "quantidade": 1,
            "precoUnitario": "15.00",
            "subtotal": "15.00",
        },
    ]

    # Confirma reserva sem redução do total
    with session_factory() as db:
        est1 = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id,
                Estoque.produto_id == dados_iniciais["produtos"][0],
            )
        )
        assert est1.quantidade_total == 50
        assert est1.quantidade_reservada == 2


def test_ca02_ca03_ca06_validacoes_payload_pedido(
    client, headers_perfil, dados_iniciais
):
    h = headers_perfil("cliente@raizes.test")
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]

    # CA02: sem canalPedido -> 422
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={"unidadeId": natal_id, "itens": [{"produtoId": p1, "quantidade": 1}]},
        ).status_code
        == 422
    )

    # CA03: canalPedido inválido -> 422
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "TELEFONE",
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 422
    )

    # CA06: tentativa de manipulação de preço / total (mesmo igual ao catálogo) -> 422
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "valorTotal": "10.00",
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "itens": [{"produtoId": p1, "quantidade": 1, "precoUnitario": "10.00"}],
            },
        ).status_code
        == 422
    )

    # Produto duplicado / lista vazia / quantidade <= 0 / booleana / clienteId por cliente -> 422
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "itens": [
                    {"produtoId": p1, "quantidade": 1},
                    {"produtoId": p1, "quantidade": 2},
                ],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={"unidadeId": natal_id, "canalPedido": "APP", "itens": []},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "itens": [{"produtoId": p1, "quantidade": True}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "clienteId": dados_iniciais["usuarios"]["cliente"],
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 422
    )


def test_ca04_ca05_estoque_insuficiente_produto_inexistente_e_rollback(
    client, headers_perfil, dados_iniciais, session_factory
):
    h = headers_perfil("cliente@raizes.test")
    natal_id = dados_iniciais["natal_id"]
    p1, p2 = dados_iniciais["produtos"][0], dados_iniciais["produtos"][1]

    # CA04: segundo item sem estoque deve reverter reserva do primeiro item
    resp = client.post(
        "/api/v1/pedidos",
        headers=h,
        json={
            "unidadeId": natal_id,
            "canalPedido": "WEB",
            "itens": [
                {"produtoId": p1, "quantidade": 3},
                {"produtoId": p2, "quantidade": 999},
            ],
        },
    )
    assert resp.status_code == 409

    with session_factory() as db:
        est1 = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id, Estoque.produto_id == p1
            )
        )
        assert est1.quantidade_reservada == 0
        assert db.scalars(select(Pedido)).all() == []

    # CA05: produto inexistente -> 404 e rollback do primeiro item
    resp_404 = client.post(
        "/api/v1/pedidos",
        headers=h,
        json={
            "unidadeId": natal_id,
            "canalPedido": "WEB",
            "itens": [
                {"produtoId": p1, "quantidade": 2},
                {"produtoId": 99999, "quantidade": 1},
            ],
        },
    )
    assert resp_404.status_code == 404
    with session_factory() as db:
        est1 = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id, Estoque.produto_id == p1
            )
        )
        assert est1.quantidade_reservada == 0

    # Produto inativo no catálogo -> 409
    p_inativo = dados_iniciais["produtos"][5]
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "itens": [{"produtoId": p_inativo, "quantidade": 1}],
            },
        ).status_code
        == 409
    )


def test_rf13_atendente_somente_balcao_e_propria_unidade(
    client, headers_perfil, dados_iniciais
):
    h_atendente = headers_perfil("atendente@raizes.test")
    natal_id = dados_iniciais["natal_id"]
    recife_id = dados_iniciais["recife_id"]
    cliente_id = dados_iniciais["usuarios"]["cliente"]
    p1 = dados_iniciais["produtos"][0]

    # Sucesso: BALCAO na própria unidade com clienteId de CLIENTE
    ok = client.post(
        "/api/v1/pedidos",
        headers=h_atendente,
        json={
            "unidadeId": natal_id,
            "canalPedido": "BALCAO",
            "clienteId": cliente_id,
            "itens": [{"produtoId": p1, "quantidade": 1}],
        },
    )
    assert ok.status_code == 201
    assert ok.json()["clienteId"] == cliente_id
    assert ok.json()["registradoPorId"] == dados_iniciais["usuarios"]["atendente"]

    # RF13: canal diferente de BALCAO -> 403
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h_atendente,
            json={
                "unidadeId": natal_id,
                "canalPedido": "APP",
                "clienteId": cliente_id,
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 403
    )

    # Outra unidade -> 403
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h_atendente,
            json={
                "unidadeId": recife_id,
                "canalPedido": "BALCAO",
                "clienteId": cliente_id,
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 403
    )

    # Sem clienteId -> 422; clienteId de não-CLIENTE -> 422; clienteId inexistente -> 404
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h_atendente,
            json={
                "unidadeId": natal_id,
                "canalPedido": "BALCAO",
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h_atendente,
            json={
                "unidadeId": natal_id,
                "canalPedido": "BALCAO",
                "clienteId": dados_iniciais["usuarios"]["gerente"],
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/pedidos",
            headers=h_atendente,
            json={
                "unidadeId": natal_id,
                "canalPedido": "BALCAO",
                "clienteId": 99999,
                "itens": [{"produtoId": p1, "quantidade": 1}],
            },
        ).status_code
        == 404
    )

    # Perfis não autorizados tentando criar pedido -> 403
    for email in ("cozinheiro@raizes.test", "gerente@raizes.test", "admin@raizes.test"):
        assert (
            client.post(
                "/api/v1/pedidos",
                headers=headers_perfil(email),
                json={
                    "unidadeId": natal_id,
                    "canalPedido": "APP",
                    "itens": [{"produtoId": p1, "quantidade": 1}],
                },
            ).status_code
            == 403
        )


# ==============================================================================
# 5. FLUXO COMPLETO, PAGAMENTO APROVADO/NEGADO, RF17, ESTOQUE E AUDITORIA
# ==============================================================================


def test_fluxo_completo_aprovado_preparo_entrega_estoque_e_auditoria(
    client, headers_perfil, dados_iniciais
):
    natal_id = dados_iniciais["natal_id"]
    p1, p2 = dados_iniciais["produtos"][0], dados_iniciais["produtos"][1]

    # 1. Cliente cria pedido
    r_ped = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": natal_id,
            "canalPedido": "PICKUP",
            "itens": [
                {"produtoId": p1, "quantidade": 2},
                {"produtoId": p2, "quantidade": 1},
            ],
        },
    )
    assert r_ped.status_code == 201
    pedido_id = r_ped.json()["id"]

    # RF17: enquanto AGUARDANDO_PAGAMENTO, cozinheiro não enxerga na lista nem no detalhe
    r_coz_lista_antes = client.get(
        "/api/v1/pedidos", headers=headers_perfil("cozinheiro@raizes.test")
    )
    assert r_coz_lista_antes.status_code == 200
    assert all(p["id"] != pedido_id for p in r_coz_lista_antes.json())
    assert (
        client.get(
            f"/api/v1/pedidos/{pedido_id}",
            headers=headers_perfil("cozinheiro@raizes.test"),
        ).status_code
        == 403
    )

    # 2. Cliente paga (mock APROVADO)
    r_pag = client.post(
        f"/api/v1/pedidos/{pedido_id}/pagamento",
        headers=headers_perfil("cliente@raizes.test"),
        json={"meioPagamento": "PIX"},
    )
    assert r_pag.status_code == 201
    pag = r_pag.json()
    assert pag["status"] == "APROVADO"
    assert pag["statusPedido"] == "PAGAMENTO_APROVADO"
    assert pag["valor"] == "35.00"
    assert pag["meioPagamento"] == "PIX"

    # Repetição de pagamento -> 409 sem nova baixa
    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_id}/pagamento",
            headers=headers_perfil("cliente@raizes.test"),
            json={"meioPagamento": "PIX"},
        ).status_code
        == 409
    )

    # RF17 & RF18: agora o cozinheiro enxerga o pedido e seus itens
    r_coz_lista = client.get(
        "/api/v1/pedidos", headers=headers_perfil("cozinheiro@raizes.test")
    )
    assert [p["id"] for p in r_coz_lista.json()] == [pedido_id]
    r_coz_det = client.get(
        f"/api/v1/pedidos/{pedido_id}",
        headers=headers_perfil("cozinheiro@raizes.test"),
    )
    assert r_coz_det.status_code == 200
    assert len(r_coz_det.json()["itens"]) == 2

    # 3. Cozinheiro inicia e finaliza preparo
    r_prep = client.patch(
        f"/api/v1/pedidos/{pedido_id}/status",
        headers=headers_perfil("cozinheiro@raizes.test"),
        json={"status": "EM_PREPARO"},
    )
    assert r_prep.status_code == 200
    assert r_prep.json()["status"] == "EM_PREPARO"

    r_pronto = client.patch(
        f"/api/v1/pedidos/{pedido_id}/status",
        headers=headers_perfil("cozinheiro@raizes.test"),
        json={"status": "PRONTO"},
    )
    assert r_pronto.status_code == 200
    assert r_pronto.json()["status"] == "PRONTO"

    # 4. Atendente entrega
    r_ent = client.patch(
        f"/api/v1/pedidos/{pedido_id}/status",
        headers=headers_perfil("atendente@raizes.test"),
        json={"status": "ENTREGUE"},
    )
    assert r_ent.status_code == 200
    assert r_ent.json()["status"] == "ENTREGUE"

    # Após ENTREGUE, cozinheiro não lista mais (RF17)
    r_coz_depois = client.get(
        "/api/v1/pedidos", headers=headers_perfil("cozinheiro@raizes.test")
    )
    assert r_coz_depois.json() == []

    # 5. Gerente consulta estoque de Natal (50->48, 40->39, reserva=0)
    r_est = client.get(
        f"/api/v1/unidades/{natal_id}/estoque",
        headers=headers_perfil("gerente@raizes.test"),
    )
    assert r_est.status_code == 200
    por_prod = {item["produtoId"]: item for item in r_est.json()}
    assert por_prod[p1]["quantidadeTotal"] == 48
    assert por_prod[p1]["quantidadeReservada"] == 0
    assert por_prod[p1]["quantidadeDisponivel"] == 48
    assert por_prod[p2]["quantidadeTotal"] == 39
    assert por_prod[p2]["quantidadeReservada"] == 0

    # 6. Admin consulta auditoria completa do pedido (mais recente primeiro)
    r_aud = client.get(
        f"/api/v1/auditoria?entidade=PEDIDO&entidadeId={pedido_id}",
        headers=headers_perfil("admin@raizes.test"),
    )
    assert r_aud.status_code == 200
    acoes = [r["acao"] for r in r_aud.json()]
    assert "CRIACAO_PEDIDO" in acoes
    assert acoes.count("RESERVA_ESTOQUE") == 2
    assert "APROVACAO_PAGAMENTO" in acoes
    assert acoes.count("BAIXA_ESTOQUE") == 2
    assert acoes.count("ALTERACAO_STATUS_PEDIDO") == 3
    # Ordenação decrescente
    ids_aud = [r["id"] for r in r_aud.json()]
    assert ids_aud == sorted(ids_aud, reverse=True)


def test_pagamento_negado_libera_reserva_e_bloqueia_nova_tentativa(
    client, headers_perfil, dados_iniciais, definir_gateway
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]
    definir_gateway("NEGADO")

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": natal_id,
            "canalPedido": "APP",
            "itens": [{"produtoId": p1, "quantidade": 4}],
        },
    )
    pedido_id = r_ped.json()["id"]

    r_pag = client.post(
        f"/api/v1/pedidos/{pedido_id}/pagamento",
        headers=headers_perfil("cliente@raizes.test"),
        json={"meioPagamento": "CARTAO_CREDITO"},
    )
    assert r_pag.status_code == 201
    assert r_pag.json()["status"] == "NEGADO"
    assert r_pag.json()["statusPedido"] == "PAGAMENTO_NEGADO"

    # Estoque total permanece 50 e reserva volta para 0
    r_est = client.get(
        f"/api/v1/unidades/{natal_id}/estoque",
        headers=headers_perfil("gerente@raizes.test"),
    )
    item_p1 = next(i for i in r_est.json() if i["produtoId"] == p1)
    assert item_p1["quantidadeTotal"] == 50
    assert item_p1["quantidadeReservada"] == 0
    assert item_p1["quantidadeDisponivel"] == 50

    # Nova tentativa de pagamento -> 409; cozinha não pode iniciar preparo -> 409
    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_id}/pagamento",
            headers=headers_perfil("cliente@raizes.test"),
            json={"meioPagamento": "PIX"},
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("cozinheiro@raizes.test"),
            json={"status": "EM_PREPARO"},
        ).status_code
        == 409
    )

    # Auditoria de negação e liberação
    r_aud = client.get(
        f"/api/v1/auditoria?entidade=PEDIDO&entidadeId={pedido_id}",
        headers=headers_perfil("admin@raizes.test"),
    )
    acoes = {r["acao"] for r in r_aud.json()}
    assert {"NEGACAO_PAGAMENTO", "LIBERACAO_ESTOQUE"}.issubset(acoes)


def test_pagamento_erro_gateway_retorna_503_sem_alterar_estoque_ou_status(
    client, headers_perfil, dados_iniciais, definir_gateway
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]
    definir_gateway("RESPOSTA_INESPERADA")

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": natal_id,
            "canalPedido": "TOTEM",
            "itens": [{"produtoId": p1, "quantidade": 3}],
        },
    )
    pedido_id = r_ped.json()["id"]

    r_pag = client.post(
        f"/api/v1/pedidos/{pedido_id}/pagamento",
        headers=headers_perfil("cliente@raizes.test"),
        json={"meioPagamento": "PIX"},
    )
    assert r_pag.status_code == 503

    # Pedido continua AGUARDANDO_PAGAMENTO e reserva de 3 continua mantida (DM07)
    r_det = client.get(
        f"/api/v1/pedidos/{pedido_id}",
        headers=headers_perfil("cliente@raizes.test"),
    )
    assert r_det.json()["status"] == "AGUARDANDO_PAGAMENTO"

    r_est = client.get(
        f"/api/v1/unidades/{natal_id}/estoque",
        headers=headers_perfil("gerente@raizes.test"),
    )
    item_p1 = next(i for i in r_est.json() if i["produtoId"] == p1)
    assert item_p1["quantidadeTotal"] == 50
    assert item_p1["quantidadeReservada"] == 3


def test_pagamento_rejeita_valor_ou_status_no_body(
    client, headers_perfil, dados_iniciais
):
    r_ped = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": dados_iniciais["natal_id"],
            "canalPedido": "APP",
            "itens": [{"produtoId": dados_iniciais["produtos"][0], "quantidade": 1}],
        },
    )
    pedido_id = r_ped.json()["id"]

    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_id}/pagamento",
            headers=headers_perfil("cliente@raizes.test"),
            json={"meioPagamento": "PIX", "valor": "0.01"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_id}/pagamento",
            headers=headers_perfil("cliente@raizes.test"),
            json={"meioPagamento": "PIX", "status": "APROVADO"},
        ).status_code
        == 422
    )


# ==============================================================================
# 6. CONTROLE DE ACESSO, ISOLAMENTO DE UNIDADES E TRANSIÇÕES INVÁLIDAS
# ==============================================================================


def test_isolamento_clientes_unidades_estoque_e_auditoria(
    client, headers_perfil, dados_iniciais
):
    natal_id = dados_iniciais["natal_id"]
    recife_id = dados_iniciais["recife_id"]
    p1 = dados_iniciais["produtos"][0]

    # Cliente 1 cria pedido em Natal (APP) e outro em Recife (WEB)
    r1 = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": natal_id,
            "canalPedido": "APP",
            "itens": [{"produtoId": p1, "quantidade": 1}],
        },
    )
    pedido_natal = r1.json()["id"]

    r2 = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": recife_id,
            "canalPedido": "WEB",
            "itens": [{"produtoId": p1, "quantidade": 1}],
        },
    )
    pedido_recife = r2.json()["id"]

    # Filtro por canalPedido para cliente 1
    r_app = client.get(
        "/api/v1/pedidos?canalPedido=APP",
        headers=headers_perfil("cliente@raizes.test"),
    )
    assert [p["id"] for p in r_app.json()] == [pedido_natal]

    # Cliente 2 não vê nem paga pedidos do cliente 1
    assert (
        client.get(
            "/api/v1/pedidos", headers=headers_perfil("cliente2@raizes.test")
        ).json()
        == []
    )
    assert (
        client.get(
            f"/api/v1/pedidos/{pedido_natal}",
            headers=headers_perfil("cliente2@raizes.test"),
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_natal}/pagamento",
            headers=headers_perfil("cliente2@raizes.test"),
            json={"meioPagamento": "PIX"},
        ).status_code
        == 403
    )

    # Atendente de Natal não vê nem paga pedido de Recife
    assert (
        client.get(
            f"/api/v1/pedidos/{pedido_recife}",
            headers=headers_perfil("atendente@raizes.test"),
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_recife}/pagamento",
            headers=headers_perfil("atendente@raizes.test"),
            json={"meioPagamento": "DINHEIRO"},
        ).status_code
        == 403
    )

    # Gerente de Natal não consulta estoque de Recife (403); unidade inexistente -> 404
    assert (
        client.get(
            f"/api/v1/unidades/{recife_id}/estoque",
            headers=headers_perfil("gerente@raizes.test"),
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/unidades/9999/estoque",
            headers=headers_perfil("gerente@raizes.test"),
        ).status_code
        == 404
    )

    # Perfis não autorizados em estoque e auditoria -> 403
    for email in ("cliente@raizes.test", "atendente@raizes.test", "cozinheiro@raizes.test", "admin@raizes.test"):
        assert (
            client.get(
                f"/api/v1/unidades/{natal_id}/estoque",
                headers=headers_perfil(email),
            ).status_code
            == 403
        )

    for email in ("cliente@raizes.test", "atendente@raizes.test", "cozinheiro@raizes.test", "gerente@raizes.test"):
        assert (
            client.get(
                "/api/v1/auditoria",
                headers=headers_perfil(email),
            ).status_code
            == 403
        )

    # Admin não acessa /pedidos -> 403
    assert (
        client.get(
            "/api/v1/pedidos", headers=headers_perfil("admin@raizes.test")
        ).status_code
        == 403
    )


def test_transicoes_status_invalidas_e_permissoes(
    client, headers_perfil, dados_iniciais
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=headers_perfil("cliente@raizes.test"),
        json={
            "unidadeId": natal_id,
            "canalPedido": "APP",
            "itens": [{"produtoId": p1, "quantidade": 1}],
        },
    )
    pedido_id = r_ped.json()["id"]

    # Paga o pedido -> PAGAMENTO_APROVADO
    assert (
        client.post(
            f"/api/v1/pedidos/{pedido_id}/pagamento",
            headers=headers_perfil("atendente@raizes.test"),
            json={"meioPagamento": "CARTAO_DEBITO"},
        ).status_code
        == 201
    )

    # Cozinheiro não pode pular de PAGAMENTO_APROVADO direto para PRONTO -> 409
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("cozinheiro@raizes.test"),
            json={"status": "PRONTO"},
        ).status_code
        == 409
    )

    # Cozinheiro não pode marcar ENTREGUE -> 403
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("cozinheiro@raizes.test"),
            json={"status": "ENTREGUE"},
        ).status_code
        == 403
    )

    # Atendente não pode marcar EM_PREPARO -> 403; nem ENTREGUE antes de PRONTO -> 409
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("atendente@raizes.test"),
            json={"status": "EM_PREPARO"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("atendente@raizes.test"),
            json={"status": "ENTREGUE"},
        ).status_code
        == 409
    )

    # Cozinheiro de outra unidade -> 403
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("cozinheiro.recife@raizes.test"),
            json={"status": "EM_PREPARO"},
        ).status_code
        == 403
    )

    # Cliente não altera status -> 403
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("cliente@raizes.test"),
            json={"status": "EM_PREPARO"},
        ).status_code
        == 403
    )

    # Status não permitido no PATCH (ex.: PAGAMENTO_APROVADO) -> 422
    assert (
        client.patch(
            f"/api/v1/pedidos/{pedido_id}/status",
            headers=headers_perfil("cozinheiro@raizes.test"),
            json={"status": "PAGAMENTO_APROVADO"},
        ).status_code
        == 422
    )


# ==============================================================================
# 7. CONCORRÊNCIA REAL (CA07, DM17, DM18) E PERSISTÊNCIA (RNF06)
# ==============================================================================


def test_ca07_concorrencia_ultimo_item_estoque(
    app_teste, headers_perfil, dados_iniciais, session_factory
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]

    # Deixa apenas 1 unidade disponível do produto 1
    with session_factory() as db:
        est = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id, Estoque.produto_id == p1
            )
        )
        est.quantidade_total = 1
        est.quantidade_reservada = 0
        db.commit()

    h1 = headers_perfil("cliente@raizes.test")
    h2 = headers_perfil("cliente2@raizes.test")

    def tentar_comprar(headers):
        with TestClient(app_teste) as c:
            return c.post(
                "/api/v1/pedidos",
                headers=headers,
                json={
                    "unidadeId": natal_id,
                    "canalPedido": "APP",
                    "itens": [{"produtoId": p1, "quantidade": 1}],
                },
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(tentar_comprar, h1)
        f2 = pool.submit(tentar_comprar, h2)
        status_codes = sorted([f1.result(), f2.result()])

    assert status_codes == [201, 409]

    with session_factory() as db:
        est = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id, Estoque.produto_id == p1
            )
        )
        assert est.quantidade_total == 1
        assert est.quantidade_reservada == 1
        assert len(db.scalars(select(Pedido)).all()) == 1


def test_dm18_concorrencia_pagamento_simultaneo_baixa_unica(
    app_teste, client, headers_perfil, dados_iniciais, session_factory
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]
    h = headers_perfil("cliente@raizes.test")

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=h,
        json={
            "unidadeId": natal_id,
            "canalPedido": "APP",
            "itens": [{"produtoId": p1, "quantidade": 5}],
        },
    )
    pedido_id = r_ped.json()["id"]

    def tentar_pagar():
        with TestClient(app_teste) as c:
            return c.post(
                f"/api/v1/pedidos/{pedido_id}/pagamento",
                headers=h,
                json={"meioPagamento": "PIX"},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(tentar_pagar)
        f2 = pool.submit(tentar_pagar)
        status_codes = sorted([f1.result(), f2.result()])

    assert status_codes == [201, 409]

    with session_factory() as db:
        pagamentos = db.scalars(
            select(Pagamento).where(Pagamento.pedido_id == pedido_id)
        ).all()
        assert len(pagamentos) == 1

        est = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id, Estoque.produto_id == p1
            )
        )
        assert est.quantidade_total == 45
        assert est.quantidade_reservada == 0


def test_rnf06_persistencia_apos_reabertura_do_banco(
    client, headers_perfil, dados_iniciais, db_url
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]
    h = headers_perfil("cliente@raizes.test")

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=h,
        json={
            "unidadeId": natal_id,
            "canalPedido": "WEB",
            "itens": [{"produtoId": p1, "quantidade": 2}],
        },
    )
    pedido_id = r_ped.json()["id"]

    r_pag = client.post(
        f"/api/v1/pedidos/{pedido_id}/pagamento",
        headers=h,
        json={"meioPagamento": "PIX"},
    )
    assert r_pag.status_code == 201

    # Simula reinício criando nova engine independente sobre o mesmo arquivo SQLite
    nova_engine = criar_engine(db_url)
    try:
        NovaSession = sessionmaker(bind=nova_engine)
        with NovaSession() as db:
            pedido = db.get(Pedido, pedido_id)
            assert pedido is not None
            assert pedido.status == "PAGAMENTO_APROVADO"
            pag = db.scalar(select(Pagamento).where(Pagamento.pedido_id == pedido_id))
            assert pag is not None and pag.status == "APROVADO"
            aud = db.scalars(
                select(RegistroAuditoria).where(
                    RegistroAuditoria.entidade == "PEDIDO",
                    RegistroAuditoria.entidade_id == pedido_id,
                )
            ).all()
            assert len(aud) >= 4
    finally:
        nova_engine.dispose()


# ==============================================================================
# 8. PREÇO HISTÓRICO, FILTROS COMBINADOS, SEED IDEMPOTENTE E OPENAPI (RNF10)
# ==============================================================================


def test_preco_historico_preservado_apos_alteracao_no_catalogo(
    client, headers_perfil, dados_iniciais, session_factory
):
    from decimal import Decimal
    from app.infrastructure.models import Produto

    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]
    h = headers_perfil("cliente@raizes.test")

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=h,
        json={
            "unidadeId": natal_id,
            "canalPedido": "APP",
            "itens": [{"produtoId": p1, "quantidade": 2}],
        },
    )
    assert r_ped.status_code == 201
    pedido_id = r_ped.json()["id"]

    # Altera preço no catálogo para R$ 99,00 após a criação do pedido
    with session_factory() as db:
        prod = db.get(Produto, p1)
        prod.preco = Decimal("99.00")
        db.commit()

    det = client.get(f"/api/v1/pedidos/{pedido_id}", headers=h)
    assert det.status_code == 200
    assert det.json()["valorTotal"] == "20.00"
    assert det.json()["itens"][0]["precoUnitario"] == "10.00"
    assert det.json()["itens"][0]["subtotal"] == "20.00"


def test_gerente_lista_pedidos_propria_unidade_e_filtros_auditoria(
    client, headers_perfil, dados_iniciais
):
    natal_id = dados_iniciais["natal_id"]
    p1 = dados_iniciais["produtos"][0]
    h_cli = headers_perfil("cliente@raizes.test")

    r_ped = client.post(
        "/api/v1/pedidos",
        headers=h_cli,
        json={
            "unidadeId": natal_id,
            "canalPedido": "TOTEM",
            "itens": [{"produtoId": p1, "quantidade": 1}],
        },
    )
    pedido_id = r_ped.json()["id"]

    # Gerente de Natal consulta pedidos filtrando por canal e status
    r_ger = client.get(
        "/api/v1/pedidos?canalPedido=TOTEM&status=AGUARDANDO_PAGAMENTO",
        headers=headers_perfil("gerente@raizes.test"),
    )
    assert r_ger.status_code == 200
    assert [p["id"] for p in r_ger.json()] == [pedido_id]

    # Auditoria com filtros combinados
    h_admin = headers_perfil("admin@raizes.test")
    r_aud = client.get(
        f"/api/v1/auditoria?unidadeId={natal_id}&entidade=PEDIDO"
        f"&entidadeId={pedido_id}&acao=CRIACAO_PEDIDO"
        f"&usuarioId={dados_iniciais['usuarios']['cliente']}",
        headers=h_admin,
    )
    assert r_aud.status_code == 200
    registros = r_aud.json()
    assert len(registros) == 1
    assert registros[0]["acao"] == "CRIACAO_PEDIDO"
    assert SENHA_TESTE not in registros[0]["detalhes"]

    # Filtro sem correspondência retorna lista vazia
    r_vazio = client.get(
        "/api/v1/auditoria?acao=ACAO_INEXISTENTE", headers=h_admin
    )
    assert r_vazio.status_code == 200
    assert r_vazio.json() == []


def test_estoque_apresenta_produtos_inativos_na_unidade(
    client, headers_perfil, dados_iniciais, session_factory
):
    natal_id = dados_iniciais["natal_id"]
    p5 = dados_iniciais["produtos"][4]

    with session_factory() as db:
        est = db.scalar(
            select(Estoque).where(
                Estoque.unidade_id == natal_id, Estoque.produto_id == p5
            )
        )
        est.ativo_na_unidade = False
        db.commit()

    # Cardápio oculta o produto inativo na unidade
    cardapio = client.get(f"/api/v1/unidades/{natal_id}/cardapio").json()
    assert all(item["id"] != p5 for item in cardapio)

    # Estoque do gerente ainda exibe o produto com ativoNaUnidade=False
    estoque = client.get(
        f"/api/v1/unidades/{natal_id}/estoque",
        headers=headers_perfil("gerente@raizes.test"),
    ).json()
    item_p5 = next(item for item in estoque if item["produtoId"] == p5)
    assert item_p5["ativoNaUnidade"] is False


def test_seed_idempotente_em_banco_limpo(tmp_path, monkeypatch):
    from app.infrastructure import database, seed
    from app.infrastructure.models import Produto, Unidade, Usuario

    url_limpa = f"sqlite:///{tmp_path / 'seed_limpo.db'}"
    eng = criar_engine(url_limpa)
    Sess = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)

    monkeypatch.setattr(database, "engine", eng)
    monkeypatch.setattr(database, "SessionLocal", Sess)
    monkeypatch.setattr(seed, "SessionLocal", Sess)
    monkeypatch.setattr(seed, "criar_tabelas", lambda: database.criar_tabelas(eng))

    try:
        seed.executar_seed(senha_padrao="SenhaSeedTeste123!")
        seed.executar_seed(senha_padrao="SenhaSeedTeste123!")

        with Sess() as db:
            assert len(db.scalars(select(Unidade)).all()) == 2
            assert len(db.scalars(select(Produto)).all()) == 5
            assert len(db.scalars(select(Usuario)).all()) == 5
            assert len(db.scalars(select(Estoque)).all()) == 10
    finally:
        eng.dispose()


def test_rnf10_openapi_contem_todos_os_11_endpoints_mvp(client):
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json()["paths"]

    esperados = {
        ("/api/v1/auth/login", "post"),
        ("/api/v1/clientes", "post"),
        ("/api/v1/unidades", "get"),
        ("/api/v1/unidades/{id}/cardapio", "get"),
        ("/api/v1/pedidos", "post"),
        ("/api/v1/pedidos", "get"),
        ("/api/v1/pedidos/{id}", "get"),
        ("/api/v1/pedidos/{id}/status", "patch"),
        ("/api/v1/pedidos/{id}/pagamento", "post"),
        ("/api/v1/unidades/{id}/estoque", "get"),
        ("/api/v1/auditoria", "get"),
    }
    encontrados = {
        (rota, metodo.lower())
        for rota, operacoes in paths.items()
        for metodo in operacoes
    }
    assert esperados == encontrados


def test_rnf10_openapi_documenta_respostas_de_erro_e_exemplos(client):
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]

    # Verifica respostas de erro explícitas nas principais rotas
    assert {"200", "401", "422"}.issubset(paths["/api/v1/auth/login"]["post"]["responses"])
    assert {"201", "409", "422"}.issubset(paths["/api/v1/clientes"]["post"]["responses"])
    assert {"200", "404", "422"}.issubset(
        paths["/api/v1/unidades/{id}/cardapio"]["get"]["responses"]
    )
    assert {"201", "401", "403", "404", "409", "422"}.issubset(
        paths["/api/v1/pedidos"]["post"]["responses"]
    )
    assert {"201", "401", "403", "404", "409", "422", "503"}.issubset(
        paths["/api/v1/pedidos/{id}/pagamento"]["post"]["responses"]
    )
    assert {"200", "401", "403", "404", "409", "422"}.issubset(
        paths["/api/v1/pedidos/{id}/status"]["patch"]["responses"]
    )
    assert {"200", "401", "403", "404", "422"}.issubset(
        paths["/api/v1/unidades/{id}/estoque"]["get"]["responses"]
    )
    assert {"200", "401", "403", "422"}.issubset(
        paths["/api/v1/auditoria"]["get"]["responses"]
    )

    # Verifica presença de exemplos nos schemas de requisição/resposta
    schemas_comp = schema["components"]["schemas"]
    for nome_schema in (
        "LoginRequest",
        "PedidoCreateRequest",
        "PedidoDetalheResponse",
        "PagamentoResponse",
    ):
        assert "examples" in schemas_comp[nome_schema]


def test_isolamento_testes_nao_cria_banco_padrao(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    resp = client.get("/api/v1/unidades")
    assert resp.status_code == 200
    assert not (tmp_path / "raizes_nordeste.db").exists()


def test_colecao_postman_todos_os_cenarios_ct01_a_ct21(
    client, definir_gateway
):
    import json
    import re
    from pathlib import Path

    colecao = json.loads(
        Path("docs/raizes.postman_collection.json").read_text(encoding="utf-8")
    )
    variaveis = {
        "baseUrl": "",
        "senhaTeste": SENHA_TESTE,
        "token": "",
        "tokenGerente": "",
        "tapiocaTotalAntes": "",
        "tapiocaReservadaAntes": "",
        "pedidoId": "1",
        "pedidoNegadoId": "1",
        "unidadeId": "1",
        "clienteId": "1",
        "$timestamp": "1734480000",
    }

    def substituir(texto: str) -> str:
        for chave, valor in variaveis.items():
            texto = texto.replace("{{" + chave + "}}", valor)
        return texto

    esperados_por_prefixo = {
        "CT01": 200,
        "CT02": 201,
        "CT03": 200,
        "CT04": 200,
        "CT05": 201,
        "CT06": 200,
        "CT07": 200,
        "CT08": 201,
        "CT09a": 200,
        "CT09b": 200,
        "CT09c": 200,
        "CT10": 200,
        "CT11": 200,
        "CT12": 201,
        "CT13": 401,
        "CT14": 403,
        "CT15": 422,
        "CT16": 422,
        "CT17": 404,
        "CT18": 409,
        "CT19": 409,
        "CT20": 403,
        "CT21a": 201,
        "CT21b": 201,
        "CT21c": 200,
    }

    executados = set()
    for pasta in colecao["item"]:
        if "NEGADO" in pasta["name"]:
            definir_gateway("NEGADO")
        else:
            definir_gateway("APROVADO")

        for item in pasta["item"]:
            req = item["request"]
            metodo = req["method"]
            url = substituir(req["url"])
            headers = {}
            auth = req.get("auth", {})
            if auth.get("type") == "bearer":
                headers["Authorization"] = (
                    f"Bearer {substituir(auth['bearer'][0]['value'])}"
                )

            payload = None
            if "body" in req and req["body"].get("raw"):
                payload = json.loads(substituir(req["body"]["raw"]))

            resp = client.request(metodo, url, headers=headers, json=payload)

            nome = item["name"]
            if nome.startswith("Setup"):
                assert resp.status_code == 200, f"{nome} falhou: {resp.text}"
                script = "\n".join(
                    linha
                    for evento in item.get("event", [])
                    for linha in evento["script"]["exec"]
                )
                destino = re.search(
                    r"collectionVariables\.set\('(\w+)', "
                    r"pm\.response\.json\(\)\.accessToken\)",
                    script,
                )
                if destino:
                    variaveis[destino.group(1)] = resp.json()["accessToken"]
                elif "Snapshot" in nome:
                    tapioca = next(i for i in resp.json() if i["produtoId"] == 1)
                    variaveis["tapiocaTotalAntes"] = str(tapioca["quantidadeTotal"])
                    variaveis["tapiocaReservadaAntes"] = str(
                        tapioca["quantidadeReservada"]
                    )
                elif "Conferir reserva criada" in nome:
                    tapioca = next(i for i in resp.json() if i["produtoId"] == 1)
                    assert tapioca["quantidadeTotal"] == int(
                        variaveis["tapiocaTotalAntes"]
                    )
                    assert tapioca["quantidadeReservada"] == (
                        int(variaveis["tapiocaReservadaAntes"]) + 2
                    )
                else:
                    raise AssertionError(f"Setup sem tratamento no replay: {nome}")
                continue

            codigo = nome.split(" ", 1)[0]
            assert resp.status_code == esperados_por_prefixo[codigo], (
                f"{nome} esperava {esperados_por_prefixo[codigo]}, "
                f"recebeu {resp.status_code}: {resp.text}"
            )
            executados.add(codigo)

            if codigo == "CT01":
                variaveis["token"] = resp.json()["accessToken"]
            elif codigo == "CT05":
                variaveis["pedidoId"] = str(resp.json()["id"])
                assert resp.json()["valorTotal"] == "35.00"
            elif codigo == "CT21a":
                variaveis["pedidoNegadoId"] = str(resp.json()["id"])
            elif codigo == "CT21b":
                assert resp.json()["status"] == "NEGADO"
                assert resp.json()["statusPedido"] == "PAGAMENTO_NEGADO"
            elif codigo == "CT21c":
                tapioca = next(i for i in resp.json() if i["produtoId"] == 1)
                assert tapioca["quantidadeTotal"] == int(variaveis["tapiocaTotalAntes"])
                assert tapioca["quantidadeReservada"] == int(
                    variaveis["tapiocaReservadaAntes"]
                )
                assert tapioca["quantidadeDisponivel"] == (
                    tapioca["quantidadeTotal"] - tapioca["quantidadeReservada"]
                )

    assert executados == set(esperados_por_prefixo.keys())


