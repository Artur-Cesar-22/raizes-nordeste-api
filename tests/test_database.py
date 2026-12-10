from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select
import pytest
from decimal import Decimal
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from app.infrastructure.database import Base
from app.infrastructure.models import Unidade, Produto, Usuario, Estoque


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def habilitar_chaves_estrangeiras(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    SessionTeste = sessionmaker(bind=engine)

    try:
        with SessionTeste() as session:
            yield session
    finally:
        engine.dispose()

def test_cadastrar_unidade(session):
    unidade = Unidade(nome="Unidade Teste", cidade="Natal", ativa=True)
    session.add(unidade)
    session.commit()

    assert unidade.id is not None
    assert unidade.nome == "Unidade Teste"

def test_produto_preco_negativo(session):
    produto = Produto(nome="Produto Teste", descricao="Teste", preco=Decimal("-10.00"), ativo=True)
    session.add(produto)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_usuario_perfil_invalido(session):
    usuario = Usuario(nome="Usuario Teste", email="teste@raizes.test",
                      senha_hash="hash_teste", perfil="INVALIDO", unidade_id=None)
    session.add(usuario)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_usuario_email_duplicado(session):
    usuario1 = Usuario(nome="Usuario 1", email="teste@raizes.test",
                       senha_hash="hash_teste", perfil="CLIENTE", unidade_id=None)

    usuario2 = Usuario(nome="Usuario 2", email="teste@raizes.test",
                       senha_hash="hash_teste", perfil="CLIENTE", unidade_id=None)

    session.add_all([usuario1, usuario2])

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_chave_estrangeira_invalida(session):
    usuario = Usuario(nome="Atendente Teste", email="atendente@raizes.test",
                      senha_hash="hash_teste", perfil="ATENDENTE", unidade_id=999)

    session.add(usuario)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def criar_dados_estoque(session):
    unidade = Unidade(nome="Unidade Teste", cidade="Natal", ativa=True)
    produto = Produto(nome="Produto Teste", descricao="Teste", preco=Decimal("10.00"), ativo=True)

    session.add_all([unidade, produto])
    session.flush()

    return unidade, produto

def test_estoque_duplicado(session):
    unidade, produto = criar_dados_estoque(session)

    estoque1 = Estoque(unidade_id=unidade.id, produto_id=produto.id,
                       quantidade_total=50, quantidade_reservada=0, ativo_na_unidade=True)

    estoque2 = Estoque(unidade_id=unidade.id, produto_id=produto.id,
                       quantidade_total=30, quantidade_reservada=0, ativo_na_unidade=True)

    session.add_all([estoque1, estoque2])

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_estoque_negativo(session):
    unidade, produto = criar_dados_estoque(session)

    estoque = Estoque(unidade_id=unidade.id, produto_id=produto.id,
                      quantidade_total=-10, quantidade_reservada=0, ativo_na_unidade=True)

    session.add(estoque)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_reserva_superior_ao_estoque(session):
    unidade, produto = criar_dados_estoque(session)

    estoque = Estoque(unidade_id=unidade.id, produto_id=produto.id,
                      quantidade_total=10, quantidade_reservada=15, ativo_na_unidade=True)

    session.add(estoque)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_senha_correta():
    hasher = PasswordHasher()
    senha = "SenhaTeste123!"
    senha_hash = hasher.hash(senha)

    assert senha_hash != senha
    assert hasher.verify(senha_hash, senha) is True

def test_senha_incorreta():
    hasher = PasswordHasher()
    senha_hash = hasher.hash("SenhaTeste123!")

    with pytest.raises(VerifyMismatchError):
        hasher.verify(senha_hash, "SenhaIncorreta")

def test_rollback(session):
    unidade = Unidade(nome="Unidade Teste", cidade="Natal", ativa=True)

    session.add(unidade)
    session.flush()

    assert unidade.id is not None

    session.rollback()

    resultado = session.scalar(select(Unidade).where(Unidade.nome == "Unidade Teste"))

    assert resultado is None