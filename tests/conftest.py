from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_gateway_pagamento
from app.infrastructure.database import Base, criar_engine, get_db
from app.infrastructure.gateway import GatewayPagamentoMock
from app.infrastructure.models import Estoque, Produto, Unidade, Usuario
from app.infrastructure.security import gerar_hash_senha
from app.main import criar_app

SENHA_TESTE = "SenhaTesteFicticia123!"
JWT_SECRET_TESTE = "segredo_de_teste_local_raizes_do_nordeste_2026_abcdef123456"


@pytest.fixture(autouse=True)
def configurar_env_teste(monkeypatch):
    monkeypatch.setenv("RAIZES_JWT_SECRET", JWT_SECRET_TESTE)
    monkeypatch.setenv("RAIZES_MOCK_RESULTADO", "APROVADO")


@pytest.fixture
def db_url(tmp_path):
    return f"sqlite:///{tmp_path / 'teste_raizes.db'}"


@pytest.fixture
def engine_teste(db_url):
    engine = criar_engine(db_url)
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine_teste):
    return sessionmaker(bind=engine_teste, autoflush=False, expire_on_commit=False)


@pytest.fixture
def dados_iniciais(session_factory):
    with session_factory() as db:
        natal = Unidade(nome="Raízes do Nordeste - Natal", cidade="Natal", ativa=True)
        recife = Unidade(nome="Raízes do Nordeste - Recife", cidade="Recife", ativa=True)
        inativa = Unidade(
            nome="Raízes do Nordeste - Fortaleza", cidade="Fortaleza", ativa=False
        )
        db.add_all([natal, recife, inativa])
        db.flush()

        produtos = [
            Produto(
                nome="Tapioca com queijo coalho",
                descricao="Tapioca recheada com queijo coalho",
                preco=Decimal("10.00"),
                ativo=True,
            ),
            Produto(
                nome="Cuscuz com carne de sol",
                descricao="Cuscuz nordestino com carne de sol",
                preco=Decimal("15.00"),
                ativo=True,
            ),
            Produto(
                nome="Macaxeira com carne de sol",
                descricao="Macaxeira com carne de sol",
                preco=Decimal("22.00"),
                ativo=True,
            ),
            Produto(
                nome="Baião de dois",
                descricao="Arroz com feijão e queijo coalho",
                preco=Decimal("18.00"),
                ativo=True,
            ),
            Produto(
                nome="Suco de cajá",
                descricao="Suco natural de cajá",
                preco=Decimal("6.00"),
                ativo=True,
            ),
            Produto(
                nome="Produto Inativo Global",
                descricao="Não deve aparecer no cardápio",
                preco=Decimal("9.00"),
                ativo=False,
            ),
        ]
        db.add_all(produtos)
        db.flush()

        senha_hash = gerar_hash_senha(SENHA_TESTE)
        usuarios = {
            "cliente": Usuario(
                nome="Cliente Teste",
                email="cliente@raizes.test",
                senha_hash=senha_hash,
                perfil="CLIENTE",
                unidade_id=None,
            ),
            "cliente2": Usuario(
                nome="Segundo Cliente",
                email="cliente2@raizes.test",
                senha_hash=senha_hash,
                perfil="CLIENTE",
                unidade_id=None,
            ),
            "atendente": Usuario(
                nome="Atendente Natal",
                email="atendente@raizes.test",
                senha_hash=senha_hash,
                perfil="ATENDENTE",
                unidade_id=natal.id,
            ),
            "atendente_recife": Usuario(
                nome="Atendente Recife",
                email="atendente.recife@raizes.test",
                senha_hash=senha_hash,
                perfil="ATENDENTE",
                unidade_id=recife.id,
            ),
            "cozinheiro": Usuario(
                nome="Cozinheiro Natal",
                email="cozinheiro@raizes.test",
                senha_hash=senha_hash,
                perfil="COZINHEIRO",
                unidade_id=natal.id,
            ),
            "cozinheiro_recife": Usuario(
                nome="Cozinheiro Recife",
                email="cozinheiro.recife@raizes.test",
                senha_hash=senha_hash,
                perfil="COZINHEIRO",
                unidade_id=recife.id,
            ),
            "gerente": Usuario(
                nome="Gerente Natal",
                email="gerente@raizes.test",
                senha_hash=senha_hash,
                perfil="GERENTE",
                unidade_id=natal.id,
            ),
            "admin": Usuario(
                nome="Administrador Teste",
                email="admin@raizes.test",
                senha_hash=senha_hash,
                perfil="ADMINISTRADOR",
                unidade_id=None,
            ),
        }
        db.add_all(usuarios.values())
        db.flush()

        # Estoques de Natal (produtos 1..5 ativos, produto 6 inativo global)
        quantidades_natal = [50, 40, 30, 35, 60, 10]
        for produto, qtd in zip(produtos, quantidades_natal):
            db.add(
                Estoque(
                    unidade_id=natal.id,
                    produto_id=produto.id,
                    quantidade_total=qtd,
                    quantidade_reservada=0,
                    ativo_na_unidade=True,
                )
            )

        # Estoques de Recife (produto 5 inativo na unidade para testes de estoque/cardápio)
        quantidades_recife = [30, 25, 20, 20, 40]
        for idx, (produto, qtd) in enumerate(zip(produtos[:5], quantidades_recife)):
            db.add(
                Estoque(
                    unidade_id=recife.id,
                    produto_id=produto.id,
                    quantidade_total=qtd,
                    quantidade_reservada=0,
                    ativo_na_unidade=(idx != 4),
                )
            )

        db.commit()
        return {
            "natal_id": natal.id,
            "recife_id": recife.id,
            "inativa_id": inativa.id,
            "produtos": [p.id for p in produtos],
            "usuarios": {k: u.id for k, u in usuarios.items()},
        }


@pytest.fixture
def app_teste(session_factory, dados_iniciais):
    aplicacao = criar_app(inicializar_banco=False)

    def override_get_db():
        with session_factory() as db:
            yield db

    aplicacao.dependency_overrides[get_db] = override_get_db
    return aplicacao


@pytest.fixture
def client(app_teste):
    with TestClient(app_teste) as test_client:
        yield test_client


@pytest.fixture
def definir_gateway(app_teste):
    def _definir(resultado: str):
        app_teste.dependency_overrides[get_gateway_pagamento] = (
            lambda: GatewayPagamentoMock(resultado_fixo=resultado)
        )

    return _definir


@pytest.fixture
def headers_perfil(client):
    cache: dict[str, dict[str, str]] = {}

    def _obter(email: str) -> dict[str, str]:
        if email not in cache:
            resp = client.post(
                "/api/v1/auth/login",
                json={"email": email, "senha": SENHA_TESTE},
            )
            assert resp.status_code == 200, resp.text
            token = resp.json()["accessToken"]
            cache[email] = {"Authorization": f"Bearer {token}"}
        return cache[email]

    return _obter
