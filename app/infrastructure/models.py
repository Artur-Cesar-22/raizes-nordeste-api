from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import ( 
    Integer, String, Boolean, Text, Numeric, ForeignKey,
    UniqueConstraint, CheckConstraint, DateTime
)

from sqlalchemy.orm import Mapped, mapped_column
from app.infrastructure.database import Base

class Unidade(Base):
    __tablename__ = "unidade"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    cidade: Mapped[str] = mapped_column(String(100), nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

class Produto(Base):
    __tablename__ = "produto"

    __table_args__ = (
        CheckConstraint("preco >= 0"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

class Usuario(Base):
    __tablename__ = "usuario"

    __table_args__ = (
        CheckConstraint(
            "perfil IN ('CLIENTE', 'ATENDENTE', 'COZINHEIRO', 'GERENTE', 'ADMINISTRADOR')"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)  
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True) 
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False) 
    perfil: Mapped[str] = mapped_column(String(20), nullable=False) 
    unidade_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("unidade.id"), nullable=True
    )

class Estoque(Base):
    __tablename__ = "estoque"

    __table_args__ = (
        UniqueConstraint("unidade_id", "produto_id"),
        CheckConstraint("quantidade_total >= 0"),
        CheckConstraint("quantidade_reservada >= 0"),
        CheckConstraint("quantidade_reservada <= quantidade_total"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    unidade_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidade.id"), nullable=False
)

    produto_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("produto.id"), nullable=False
)
    quantidade_total: Mapped[int] = mapped_column(
       Integer, nullable=False, default=0
)

    quantidade_reservada: Mapped[int] = mapped_column(
       Integer, nullable=False, default=0
)
    ativo_na_unidade: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

class Pedido(Base):
    __tablename__ = "pedido"

    __table_args__ = (
        CheckConstraint(
            "canal_pedido IN ('APP', 'TOTEM', 'BALCAO', 'PICKUP', 'WEB')"
        ),
        CheckConstraint(
            "status IN ('AGUARDANDO_PAGAMENTO', 'PAGAMENTO_APROVADO', "
            "'PAGAMENTO_NEGADO', 'EM_PREPARO', 'PRONTO', 'ENTREGUE')"
        ),
        CheckConstraint("valor_total >= 0"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(Integer, ForeignKey("usuario.id"), nullable=False)
    registrado_por_id: Mapped[int] = mapped_column(Integer, ForeignKey("usuario.id"), nullable=False)
    unidade_id: Mapped[int] = mapped_column(Integer, ForeignKey("unidade.id"), nullable=False)
    canal_pedido: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="AGUARDANDO_PAGAMENTO")
    valor_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    data_criacao: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

class ItemPedido(Base):
    __tablename__ = "item_pedido"

    __table_args__ = (
            CheckConstraint("quantidade > 0"),
            CheckConstraint("preco_unitario >= 0"),
            )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pedido_id: Mapped[int] = mapped_column(Integer, ForeignKey("pedido.id"), nullable=False)
    produto_id: Mapped[int] = mapped_column(Integer, ForeignKey("produto.id"), nullable=False)
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

class Pagamento(Base):
    __tablename__ = "pagamento"

    __table_args__ = (
        CheckConstraint("status IN ('APROVADO', 'NEGADO')"),
        CheckConstraint("valor >= 0"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pedido_id: Mapped[int] = mapped_column(Integer, ForeignKey("pedido.id"), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    meio_pagamento: Mapped[str] = mapped_column(String(30), nullable=False)
    data_criacao: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class RegistroAuditoria(Base):
    __tablename__ = "registro_auditoria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuario.id"), nullable=True)
    unidade_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("unidade.id"), nullable=True)
    acao: Mapped[str] = mapped_column(String(100), nullable=False)
    entidade: Mapped[str] = mapped_column(String(50), nullable=False)
    entidade_id: Mapped[int] = mapped_column(Integer, nullable=False)
    data_hora: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    detalhes: Mapped[str] = mapped_column(Text, nullable=False)
    origem: Mapped[str] = mapped_column(String(30), nullable=False)