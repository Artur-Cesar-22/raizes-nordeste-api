# Plano de Testes — Raízes do Nordeste (API MVP)

O [arquivo da coleção](raizes.postman_collection.json) agrupa os cenários CT01 a CT21 em quatro pastas. Os testes automatizados ficam em `tests/test_database.py` e `tests/test_api_mvp.py`.

## 1. Estratégia e ambiente de validação

O pytest executa 41 testes, sendo 11 de banco de dados e 30 da API. O Postman envia 36 requisições e faz 63 verificações. Uma requisição pode validar mais de um campo da resposta.
As pastas 1 a 3 enviam 29 requisições e fazem 51 verificações. A pasta 4 envia outras sete requisições e faz 12 verificações.
Use apenas a senha de teste no Postman e mantenha os tokens e a chave de assinatura fora das capturas.

### Como preparar o ambiente

1. Siga as instruções de instalação do [README](../readme.md). Para reproduzir os saldos das figuras, comece com um banco de teste novo.
2. Execute `python -m app.infrastructure.seed` e guarde a senha de teste. A carga inicial inclui Natal, Recife, cinco produtos, dez saldos de estoque e cinco usuários.
3. Configure `RAIZES_JWT_SECRET` no terminal. Importe a coleção e preencha a variável `senhaTeste` com a senha usada na carga inicial.
4. Inicie a API em modo `APROVADO` e execute as pastas 1 a 3 em ordem, com uma iteração. Os passos de login preenchem os tokens necessários.
5. Pare a API, defina `RAIZES_MOCK_RESULTADO=NEGADO` e reinicie o servidor com o mesmo banco. Execute a pasta 4 inteira, incluindo as consultas de estoque. Depois, restaure `APROVADO` e reinicie a API.

---

## 2. Cenários positivos (12 cenários — fluxo principal e RF13)

| Código | Cenário (nome na coleção) | Método e rota | Pré-condição | Entrada principal | Resposta esperada | Evidência (coleção Postman e figuras) |
|---|---|---|---|---|---|---|
| `CT01` | `CT01 — Autenticar cliente` | `POST /api/v1/auth/login` | Usuário `cliente@raizes.test` criado no seed | `{"email":"cliente@raizes.test","senha":"<senhaTeste>"}` | **HTTP 200**. `tokenType="bearer"`, `expiresIn=3600`, `accessToken` presente, sem expor senha | Pasta 1 > `CT01 — Autenticar cliente`. Aprovação exibida na Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT02` | `CT02 — Cadastrar novo cliente` | `POST /api/v1/clientes` | E-mail ainda não cadastrado | `{"nome":"Maria Teste","email":"maria.teste.<ts>@example.com","senha":"<senhaTeste>"}` | **HTTP 201**. `perfil="CLIENTE"`, e-mail normalizado em minúsculas, sem senha/hash | Pasta 1 > `CT02 — Cadastrar novo cliente`. Aprovação exibida na Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT03` | `CT03 — Listar unidades ativas` | `GET /api/v1/unidades` | Unidades Natal e Recife ativas no seed | Sem corpo | **HTTP 200**. Lista JSON com Natal e Recife (`ativa=true`) | Pasta 1 > `CT03 — Listar unidades ativas`. Aprovação exibida na Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT04` | `CT04 — Consultar cardápio da unidade` | `GET /api/v1/unidades/1/cardapio` | Unidade 1 ativa com produtos no estoque | Parâmetro de rota `id=1` | **HTTP 200**. Lista com `preco` decimal (`"10.00"`, `"15.00"`) e `disponivel`, sem saldos internos | Pasta 1 > `CT04 — Consultar cardápio da unidade`. Aprovação exibida na Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT05` | `CT05 — Criar pedido como cliente (APP)` | `POST /api/v1/pedidos` | Autenticado como `CLIENTE`. Saldo suficiente em Natal | `unidadeId=1`, `canalPedido="APP"`, itens `[{1, qtd 2}, {2, qtd 1}]` | **HTTP 201**. `status="AGUARDANDO_PAGAMENTO"`, `valorTotal="35.00"`, 2 itens, estoque reservado | Pasta 1 > `CT05 — Criar pedido como cliente (APP)`. Aprovação exibida na Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT06` | `CT06 — Listar pedidos filtrados por canal` | `GET /api/v1/pedidos?canalPedido=APP` | Pedido criado no `CT05` | Query `canalPedido=APP` com token `CLIENTE` | **HTTP 200**. Lista contendo o pedido criado, todos com `canalPedido="APP"` | Pasta 1 > `CT06 — Listar pedidos filtrados por canal`. Aprovação exibida na Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT07` | `CT07 — Detalhar pedido com itens e preços históricos` | `GET /api/v1/pedidos/{pedidoId}` | Pedido criado no `CT05` | Rota `{pedidoId}` com token `CLIENTE` | **HTTP 200**. Detalhes completos com `itens`, `precoUnitario` e `subtotal` | Pasta 1 > `CT07 — Detalhar pedido com itens e preços históricos`. Listado na base da área visível da Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) |
| `CT08` | `CT08 — Processar pagamento aprovado (mock)` | `POST /api/v1/pedidos/{pedidoId}/pagamento` | Pedido em `AGUARDANDO_PAGAMENTO`. `RAIZES_MOCK_RESULTADO=APROVADO` | `{"meioPagamento":"PIX"}` | **HTTP 201**. `status="APROVADO"`, `statusPedido="PAGAMENTO_APROVADO"`, `valor="35.00"`, baixa de estoque | Pasta 1 > `CT08 — Processar pagamento aprovado (mock)`. Integra o total consolidado `51/51 Passed` no cabeçalho da Figura 8 ([evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp)) e a suíte automatizada na Figura 6 |
| `CT09a` | `CT09a — Iniciar preparo (Cozinheiro -> EM_PREPARO)` | `PATCH /api/v1/pedidos/{pedidoId}/status` | Autenticado como `COZINHEIRO` (Natal). Pedido em `PAGAMENTO_APROVADO` | `{"status":"EM_PREPARO"}` | **HTTP 200**. `status="EM_PREPARO"` | Pasta 1 > `Setup — Login cozinheiro` e `CT09a — Iniciar preparo (Cozinheiro -> EM_PREPARO)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT09b` | `CT09b — Finalizar preparo (Cozinheiro -> PRONTO)` | `PATCH /api/v1/pedidos/{pedidoId}/status` | Autenticado como `COZINHEIRO` (Natal). Pedido em `EM_PREPARO` | `{"status":"PRONTO"}` | **HTTP 200**. `status="PRONTO"` | Pasta 1 > `CT09b — Finalizar preparo (Cozinheiro -> PRONTO)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT09c` | `CT09c — Confirmar entrega (Atendente -> ENTREGUE)` | `PATCH /api/v1/pedidos/{pedidoId}/status` | Autenticado como `ATENDENTE` (Natal). Pedido em `PRONTO` | `{"status":"ENTREGUE"}` | **HTTP 200**. `status="ENTREGUE"` | Pasta 1 > `Setup — Login atendente` e `CT09c — Confirmar entrega (Atendente -> ENTREGUE)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT10` | `CT10 — Consultar estoque da unidade (Gerente)` | `GET /api/v1/unidades/1/estoque` | Autenticado como `GERENTE` (Natal) | Rota `id=1` | **HTTP 200**. Saldos atualizados após baixa (`quantidadeDisponivel = total - reservada`) | Pasta 1 > `Setup — Login gerente` e `CT10 — Consultar estoque da unidade (Gerente)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT11` | `CT11 — Consultar auditoria completa do pedido (Administrador)` | `GET /api/v1/auditoria?entidade=PEDIDO&entidadeId={pedidoId}` | Autenticado como `ADMINISTRADOR` | Query `entidade=PEDIDO&entidadeId={pedidoId}` | **HTTP 200**. Ações `CRIACAO_PEDIDO`, `RESERVA_ESTOQUE`, `APROVACAO_PAGAMENTO`, `BAIXA_ESTOQUE` e `ALTERACAO_STATUS_PEDIDO` | Pasta 1 > `Setup — Login administrador` e `CT11 — Consultar auditoria completa do pedido (Administrador)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT12` | `CT12 — Criar pedido no balcão em nome do cliente (RF13)` | `POST /api/v1/pedidos` | Autenticado como `ATENDENTE` (Natal) | `unidadeId=1`, `canalPedido="BALCAO"`, `clienteId=1`, 1 item | **HTTP 201**. `canalPedido="BALCAO"`, `clienteId=1`, `registradoPorId` igual ao atendente | Pasta 2 > `Setup — Login atendente` e `CT12 — Criar pedido no balcão em nome do cliente (RF13)`. Integra `51/51 Passed` na Figura 8 (reserva de 1 tapioca refletida em [evidencias/ct21-antes.webp](evidencias/ct21-antes.webp)) |

---

## 3. Cenários negativos e fluxo alternativo (9 cenários)

| Código | Cenário (nome na coleção) | Método e rota | Pré-condição | Entrada principal | Resposta esperada | Evidência (coleção Postman e figuras) |
|---|---|---|---|---|---|---|
| `CT13` | `CT13 — Consultar pedidos sem token (401)` | `GET /api/v1/pedidos` | Sem cabeçalho `Authorization` | Sem corpo / sem token | **HTTP 401**. `{"detail": "..."}` | Pasta 3 > `CT13 — Consultar pedidos sem token (401)`. Integra `51/51 Passed` no cabeçalho da Figura 8 e a suíte na Figura 6 |
| `CT14` | `CT14 — Consultar auditoria com perfil cliente (403)` | `GET /api/v1/auditoria` | Autenticado como `CLIENTE` | Sem corpo | **HTTP 403**. `{"detail": "..."}` | Pasta 3 > `Setup — Login cliente (para testes negativos)` e `CT14 — Consultar auditoria com perfil cliente (403)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT15` | `CT15 — Criar pedido sem canalPedido (422)` | `POST /api/v1/pedidos` | Autenticado como `CLIENTE` | `unidadeId=1`, `itens=[{1, qtd 1}]` (sem `canalPedido`) | **HTTP 422**. `detail` indica campo `canalPedido` obrigatório | Pasta 3 > `CT15 — Criar pedido sem canalPedido (422)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT16` | `CT16 — Informar quantidade negativa no pedido (422)` | `POST /api/v1/pedidos` | Autenticado como `CLIENTE` | `canalPedido="APP"`, item com `quantidade=-1` | **HTTP 422**. `detail` rejeita `quantidade` negativa | Pasta 3 > `CT16 — Informar quantidade negativa no pedido (422)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT17` | `CT17 — Pedir produto inexistente (404)` | `POST /api/v1/pedidos` | Autenticado como `CLIENTE` | `canalPedido="APP"`, `produtoId=9999`, `quantidade=1` | **HTTP 404**. `{"detail": "Produto 9999 não encontrado."}` | Pasta 3 > `CT17 — Pedir produto inexistente (404)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT18` | `CT18 — Pedir quantidade acima do estoque disponível (409)` | `POST /api/v1/pedidos` | Autenticado como `CLIENTE` | `canalPedido="APP"`, `produtoId=1`, `quantidade=9999` | **HTTP 409**. `{"detail": "Estoque insuficiente ..."}` sem reserva parcial | Pasta 3 > `CT18 — Pedir quantidade acima do estoque disponível (409)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT19` | `CT19 — Repetir pagamento em pedido já processado (409)` | `POST /api/v1/pedidos/{pedidoId}/pagamento` | Pedido `{pedidoId}` já pago no `CT08` | `{"meioPagamento":"PIX"}` | **HTTP 409**. Impede duplicidade de pagamento e de baixa | Pasta 3 > `CT19 — Repetir pagamento em pedido já processado (409)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT20` | `CT20 — Atendente tentando criar pedido fora do canal BALCAO (403)` | `POST /api/v1/pedidos` | Autenticado como `ATENDENTE` (Natal) | `unidadeId=1`, `canalPedido="APP"`, `clienteId=1` | **HTTP 403**. Valida restrição `RF13` (`BALCAO`) | Pasta 3 > `Setup — Login atendente (para teste RF13 negativo)` e `CT20 — Atendente tentando criar pedido fora do canal BALCAO (403)`. Integra `51/51 Passed` na Figura 8 e a suíte na Figura 6 |
| `CT21` | `CT21a` / `CT21b` / `CT21c` — Simular pagamento negado e liberar reserva | `GET /api/v1/unidades/1/estoque` (snapshot) → `POST /api/v1/pedidos` → `GET .../estoque` (reserva +2) → `POST /api/v1/pedidos/{id}/pagamento` → `GET .../estoque` | API reiniciada com `RAIZES_MOCK_RESULTADO=NEGADO`. Snapshot da Tapioca (`produtoId=1`) feito pelo gerente antes do `CT21a` | Novo pedido (2 tapiocas) + `{"meioPagamento":"CARTAO_CREDITO"}` | Após o `CT21a`, `quantidadeReservada` = snapshot + 2. **HTTP 201** no pagamento (`status="NEGADO"`, `statusPedido="PAGAMENTO_NEGADO"`). No `CT21c`, `quantidadeTotal` e `quantidadeReservada` iguais ao snapshot e `quantidadeDisponivel = total − reservada` | Pasta 4 > `Setup — Login gerente (snapshot do estoque)`, `Setup — Snapshot do estoque antes da negativa (gerente)`, `Setup — Login cliente (pagamento negado)`, `CT21a — Criar novo pedido para teste de negativa`, `Setup — Conferir reserva criada pelo CT21a (gerente)`, `CT21b — Simular pagamento negado e liberar reserva` e `CT21c — Conferir estoque com reserva liberada após negativa` — todas exibidas na Figura 9 ([evidencias/figura-9-postman-negado.webp](evidencias/figura-9-postman-negado.webp)). Registros de estoque da Tapioca (`produtoId=1`): antes `48/1/47` ([ct21-antes.webp](evidencias/ct21-antes.webp)), após reserva `48/3/45` ([ct21-reserva.png](evidencias/ct21-reserva.png)) e após negativa `48/1/47` ([ct21-negativa.webp](evidencias/ct21-negativa.webp)) |

---

## 4. Cobertura complementar nos testes automatizados (Pytest)

O pytest também verifica situações que dependem de chamadas simultâneas, de falhas controladas ou da reabertura do banco.

- **Concorrência real com threads (`CA07` e `DM18`)** — duas requisições simultâneas disputando a última unidade em estoque (exatamente 1 `201` e 1 `409`) e duas tentativas simultâneas de pagamento no mesmo pedido (exatamente 1 `201` e 1 `409`, baixa única).
- **Falha inesperada do gateway (`DM07`)** — retorno `503` com rollback total (pedido permanece `AGUARDANDO_PAGAMENTO` e reserva intacta).
- **Isolamento de unidades e perfis (`RNF03`, `RF17`)** — cozinha sem acesso a pedidos não aprovados ou entregues. Bloqueio entre Natal e Recife. Cliente sem acesso a pedidos de terceiros.
- **Manipulação de preço e campos extras (`CA06`)** — envio de `valorTotal`, `precoUnitario`, `valor`, `status`, `perfil` ou `unidadeId` indevidos rejeitados com `422` sem expor senhas.
- **Persistência após reinício (`RNF06`)** — reabertura independente do arquivo SQLite confirmando pedido, pagamento e auditoria gravados.
- **Isolamento do banco de testes e OpenAPI (`RNF10`)** — execução do `pytest` sem criar `raizes_nordeste.db` e conferência das 11 rotas e respostas de erro no `/openapi.json`.

---

## 5. Evidências da execução no Windows

| Evidência | Origem / Ferramenta | Resultado registrado | Arquivo |
|---|---|---|---|
| **Figura 6** | Pytest local (Windows — `python -m pytest -v`) | **41 testes aprovados**, 1 aviso (`StarletteDeprecationWarning` de `httpx`/`TestClient`) em 8,54 s (na tela: últimos 11 testes de `tests/test_database.py` e resumo final) | [evidencias/figura-6-pytest.png](evidencias/figura-6-pytest.png) |
| **Figura 7** | Swagger UI local (`http://127.0.0.1:8000/docs`) | **11 operações** exibidas agrupadas por tags, com seção `Schemas` | [evidencias/figura-7-swagger.webp](evidencias/figura-7-swagger.webp) |
| **Figura 8** | Postman Runner local (Windows — Pastas 1 a 3, `RAIZES_MOCK_RESULTADO=APROVADO`) | **51 verificações aprovadas**, 0 falhas, 0 erros em 4s 398ms (cabeçalho consolidado de todas as Pastas 1–3. `CT01`–`CT07` na área visível) | [evidencias/figura-8-postman-aprovado.webp](evidencias/figura-8-postman-aprovado.webp) |
| **Figura 9** | Postman Runner local (Windows — Pasta 4, `RAIZES_MOCK_RESULTADO=NEGADO`) | **12 verificações aprovadas**, 0 falhas, 0 erros em 1s 394ms (todas as 7 requisições da Pasta 4 visíveis) | [evidencias/figura-9-postman-negado.webp](evidencias/figura-9-postman-negado.webp) |

### Conferência de estoque do CT21 — Tapioca com queijo coalho (`produtoId = 1`, Natal)

| Momento da consulta (requisição na Pasta 4) | `quantidadeTotal` | `quantidadeReservada` | `quantidadeDisponivel` | Evidência JSON |
|---|---:|---:|---:|---|
| Antes do `CT21a` (`Setup — Snapshot do estoque antes da negativa (gerente)`) | 48 | 1 | 47 | [evidencias/ct21-antes.webp](evidencias/ct21-antes.webp) |
| Após criar o pedido `CT21a` (`Setup — Conferir reserva criada pelo CT21a (gerente)`) | 48 | 3 | 45 | [evidencias/ct21-reserva.png](evidencias/ct21-reserva.png) |
| Após a negativa `CT21b` (`CT21c — Conferir estoque com reserva liberada após negativa`) | 48 | 1 | 47 | [evidencias/ct21-negativa.webp](evidencias/ct21-negativa.webp) |

O CT12 deixou uma tapioca reservada para o pedido de balcão. No CT21, o cliente reservou mais duas. Após a negativa, as duas unidades voltaram a ficar disponíveis e a reserva anterior permaneceu. Em uma nova execução, compare os valores com o saldo inicial da própria rodada.
