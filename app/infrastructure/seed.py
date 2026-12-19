from argon2 import PasswordHasher
from getpass import getpass
from decimal import Decimal
from sqlalchemy import select
from app.infrastructure.database import SessionLocal, criar_tabelas
from app.infrastructure.models import Unidade, Produto, Usuario, Estoque


def executar_seed(senha_padrao: str | None = None):
    criar_tabelas()
    with SessionLocal() as session:

        unidade_natal = session.scalar(select(Unidade).where(Unidade.cidade == "Natal"))

        if unidade_natal is None:
            unidade_natal = Unidade(nome="Raízes do Nordeste - Natal", cidade="Natal", ativa=True)
            session.add(unidade_natal)

        unidade_recife = session.scalar(select(Unidade).where(Unidade.cidade == "Recife"))

        if unidade_recife is None:
            unidade_recife = Unidade(nome="Raízes do Nordeste - Recife", cidade="Recife", ativa=True)
            session.add(unidade_recife)

        session.flush()

        produtos = [
            ("Tapioca com queijo coalho", "Tapioca recheada com queijo coalho", Decimal("10.00")),
            ("Cuscuz com carne de sol", "Cuscuz nordestino com carne de sol", Decimal("15.00")),
            ("Macaxeira com carne de sol", "Macaxeira com carne de sol", Decimal("22.00")),
            ("Baião de dois", "Arroz com feijão e queijo coalho", Decimal("18.00")),
            ("Suco de cajá", "Suco natural de cajá", Decimal("6.00"))
        ]

        for nome, descricao, preco in produtos:
            produto = session.scalar(select(Produto).where(Produto.nome == nome))

            if produto is None:
                produto = Produto(nome=nome, descricao=descricao, preco=preco, ativo=True)
                session.add(produto)

        session.flush()

        usuarios = [
            ("Cliente Teste", "cliente@raizes.test", "CLIENTE", None),
            ("Atendente Teste", "atendente@raizes.test", "ATENDENTE", unidade_natal.id),
            ("Cozinheiro Teste", "cozinheiro@raizes.test", "COZINHEIRO", unidade_natal.id),
            ("Gerente Teste", "gerente@raizes.test", "GERENTE", unidade_natal.id),
            ("Administrador Teste", "admin@raizes.test", "ADMINISTRADOR", None)
        ]

        hasher = PasswordHasher()
        senha_teste = senha_padrao

        for nome, email, perfil, unidade_id in usuarios:
            usuario = session.scalar(select(Usuario).where(Usuario.email == email))

            if usuario is None:

                if senha_teste is None:
                    while True:
                        candidata = getpass("Informe uma senha para os usuarios de teste (8 a 128 caracteres): ")
                        if 8 <= len(candidata) <= 128:
                            senha_teste = candidata
                            break
                        print("A senha deve ter entre 8 e 128 caracteres.")

                usuario = Usuario(nome=nome, email=email, senha_hash=hasher.hash(senha_teste),
                                  perfil=perfil, unidade_id=unidade_id)
                session.add(usuario)

        session.flush()

        estoques = [
            (unidade_natal, [50, 40, 30, 35, 60]),
            (unidade_recife, [30, 25, 20, 20, 40])
        ]

        for unidade, quantidades in estoques:

            for (nome, descricao, preco), quantidade in zip(produtos, quantidades):
                produto = session.scalar(select(Produto).where(Produto.nome == nome))

                estoque = session.scalar(select(Estoque).where(
                    Estoque.unidade_id == unidade.id,
                    Estoque.produto_id == produto.id
                ))

                if estoque is None:
                    estoque = Estoque(unidade_id=unidade.id, produto_id=produto.id,
                                      quantidade_total=quantidade, quantidade_reservada=0,
                                      ativo_na_unidade=True)
                    session.add(estoque)

        session.commit()
        print("Seed executado com sucesso!")


if __name__ == "__main__":
    executar_seed()