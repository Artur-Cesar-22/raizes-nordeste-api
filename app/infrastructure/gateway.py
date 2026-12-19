import os
from decimal import Decimal
from typing import Protocol

from app.domain.enums import MeioPagamento, StatusPagamento
from app.domain.exceptions import GatewayIndisponivelError

ENV_MOCK_RESULTADO = "RAIZES_MOCK_RESULTADO"


class GatewayPagamento(Protocol):
    def processar(
        self,
        pedido_id: int,
        valor: Decimal,
        meio_pagamento: MeioPagamento,
    ) -> StatusPagamento: ...


class GatewayPagamentoMock:
    """Gateway de pagamento simulado controlado por configuração do servidor."""

    def __init__(self, resultado_fixo: str | None = None):
        self._resultado_fixo = resultado_fixo

    def processar(
        self,
        pedido_id: int,
        valor: Decimal,
        meio_pagamento: MeioPagamento,
    ) -> StatusPagamento:
        valor_configurado = (
            self._resultado_fixo
            if self._resultado_fixo is not None
            else os.getenv(ENV_MOCK_RESULTADO, StatusPagamento.APROVADO.value)
        )
        normalizado = valor_configurado.strip().upper()

        if normalizado == StatusPagamento.APROVADO.value:
            return StatusPagamento.APROVADO
        if normalizado == StatusPagamento.NEGADO.value:
            return StatusPagamento.NEGADO

        raise GatewayIndisponivelError(
            "Resposta inesperada do gateway de pagamento simulado."
        )
