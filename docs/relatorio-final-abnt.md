# [PREENCHER: NOME DA INSTITUIÇÃO DE ENSINO]
## [PREENCHER: NOME DO CURSO]

<br><br><br>

### [PREENCHER: NOME COMPLETO DO ESTUDANTE]
### RU: [PREENCHER: SEU_RU]

<br><br><br>

# PROJETO BACK-END: API REST RAÍZES DO NORDESTE
## Pedidos multicanal, estoque por unidade e pagamento simulado

<br><br><br>

**[PREENCHER: CIDADE – UF]**  
**[PREENCHER: ANO DE ENTREGA]**

---

## FOLHA DE ROSTO

**[PREENCHER: NOME COMPLETO DO ESTUDANTE]**  
**RU: [PREENCHER: SEU_RU]**

# PROJETO BACK-END: API REST RAÍZES DO NORDESTE

> Trabalho acadêmico apresentado à disciplina de [PREENCHER: NOME DA DISCIPLINA] do curso de [PREENCHER: NOME DO CURSO] da [PREENCHER: NOME DA INSTITUIÇÃO], como requisito parcial de avaliação prática de desenvolvimento Back-End.  
> **Tutor(a) / Orientador(a):** [PREENCHER: NOME DO TUTOR/ORIENTADOR]  
> **Repositório público** — [https://github.com/Artur-Cesar-22/raizes-nordeste-api](https://github.com/Artur-Cesar-22/raizes-nordeste-api)

**[PREENCHER: CIDADE – UF]**  
**[PREENCHER: ANO DE ENTREGA]**

---

## SUMÁRIO

1. INTRODUÇÃO E OBJETIVOS  
2. LEVANTAMENTO DE REQUISITOS, REGRAS DE NEGÓCIO E ESCOPO DO MVP  
3. MODELAGEM DO SISTEMA E DIAGRAMAS  
4. ARQUITETURA E IMPLEMENTAÇÃO DA API REST  
5. CONTRATOS DA API E DOCUMENTAÇÃO OPENAPI  
6. PRIVACIDADE (LGPD) E SEGURANÇA DA INFORMAÇÃO  
7. PLANO DE TESTES E EVIDÊNCIAS DE EXECUÇÃO  
8. CONCLUSÃO E EVOLUÇÕES FUTURAS  

REFERÊNCIAS  

---

## 1. INTRODUÇÃO E OBJETIVOS

Um cliente pode pedir a última tapioca pelo aplicativo no mesmo instante em que um atendente registra uma venda no balcão. Se as duas vendas forem aceitas, a loja terá um pedido que não conseguirá atender. Esse problema orientou o desenvolvimento da API da rede fictícia Raízes do Nordeste.

### 1.1 Objetivo geral

Desenvolver e testar uma API REST que acompanhe o pedido desde a escolha dos produtos até a entrega, mantendo o estoque de cada unidade consistente mesmo quando dois canais recebem pedidos ao mesmo tempo.

### 1.2 Objetivos específicos

- Identificar os atores, os canais de venda e as regras de acesso de cada perfil.
- Representar a criação e o pagamento do pedido nos diagramas de casos de uso, classes, sequência e entidade-relacionamento.
- Registrar o canal de origem, calcular os preços no servidor e reservar os produtos na unidade escolhida.
- Proteger as credenciais e manter um histórico das operações que alteram o pedido e o estoque.
- Verificar o comportamento da API em situações de aprovação, negativa, falha do serviço de pagamento e disputa pelo último item.

---

## 2. LEVANTAMENTO DE REQUISITOS, REGRAS DE NEGÓCIO E ESCOPO DO MVP

O levantamento reúne 32 requisitos funcionais e 10 não funcionais em [requisitos.md](requisitos.md). Participam do fluxo o cliente, o atendente, o cozinheiro, o gerente e o administrador. O gateway de pagamento aparece como ator externo e, nesta versão, é simulado localmente.

A API registra a origem de cada pedido em `canalPedido`. Os valores aceitos são `APP`, `TOTEM`, `BALCAO`, `PICKUP` e `WEB`. A origem indica onde a compra começou. Se o cliente fizer o pedido no aplicativo e retirar na loja, o canal continua sendo `APP`. O atendente usa `BALCAO` e só pode registrar pedidos na unidade em que trabalha.

### 2.1 Escopo da primeira versão

| Bloco | Implementado no MVP | Previsto como evolução futura |
|---|---|---|
| Autenticação e cadastro | Login com JWT HS256 (`RF08`) e autocadastro de cliente com Argon2id (`RF07`) | Cadastro administrativo de funcionários/gerentes via API (`RF21`, `RF27`) e *refresh token* |
| Cardápio | A consulta mostra os produtos ativos no catálogo e na unidade. Quando não há saldo, o produto aparece com `disponivel=false` (RF01 e RF12). | Alteração de cardápio, preços e disponibilidade sazonal (RF22, RF26 e RF30). |
| Pedidos multicanal | Criação por cliente (qualquer canal) ou atendente (`BALCAO` na própria unidade — `RF02`, `RF13`), cálculo no servidor e reserva atômica (`RF31`) | Cancelamento manual com estorno (`RF10`, `RF15`, `RF25`), expiração automática de reservas |
| Pagamento | A API aceita um pagamento por pedido e trata o resultado do simulador (RF06 e DM07). | Cobrança real, conciliação e controle de tentativas no gateway. |
| Cozinha e entrega | Fila restrita da cozinha (`PAGAMENTO_APROVADO`, `EM_PREPARO`, `PRONTO` — `RF17`–`RF20`) e entrega pelo atendente (`RF16`) | Painel tempo real (WebSockets/SSE) e notificações push ao cliente |
| Estoque e auditoria | O gerente consulta pedidos e estoque da própria loja. O administrador consulta a auditoria da rede (RF23, RF29 e RF32). | Ajustes manuais, indicadores e relatórios consolidados (RF23, RF24 e RF28). |

O acúmulo e o resgate de pontos, o consentimento para fidelidade e o uso de promoções (RF04, RF05, RF09 e RF11) ficaram como propostas. A compra no MVP independe de adesão a um programa de pontos.

O tratamento do pagamento depende da resposta do gateway. A diferença entre uma negativa e uma falha do serviço determina o que acontece com a reserva.

1. **Aprovação (HTTP 201).** O pedido passa para `PAGAMENTO_APROVADO`. A API desconta a quantidade comprada do estoque total e da quantidade reservada.
2. **Negativa (HTTP 201).** A API cria o registro do pagamento negado e libera apenas a reserva desse pedido. O pedido termina em `PAGAMENTO_NEGADO`. O código 201 indica a criação do registro, mesmo com a recusa da compra.
3. **Falha no serviço (HTTP 503).** A API desfaz a transação de pagamento. O pedido continua em `AGUARDANDO_PAGAMENTO` com a reserva intacta. Nenhum pagamento é gravado.

### 2.2 Critérios de aceite do RF02

Os sete critérios abaixo verificam a criação do pedido, a validação dos dados e a disputa pelo estoque.

| Código | Cenário definido nos requisitos (`docs/requisitos.md`) | Comportamento validado na API | HTTP esperado |
|---|---|---|---|
| `CA01` | Criação de pedido com sucesso | Consulta preços no catálogo, calcula `valorTotal` no servidor, armazena cliente, responsável e `canalPedido`, reserva o estoque na mesma transação e cria o pedido em `AGUARDANDO_PAGAMENTO` | `201` |
| `CA02` | Pedido sem canal de origem | Rejeita payload que omite `canalPedido` com erro padronizado, sem registrar pedido nem reserva | `422` |
| `CA03` | Pedido com canal de origem inválido | Rejeita valor fora do enum (`APP`, `TOTEM`, `BALCAO`, `PICKUP`, `WEB`) sem registrar o pedido | `422` |
| `CA04` | Pedido com estoque insuficiente | Rejeita solicitação acima do saldo disponível (`quantidade_total - quantidade_reservada`), revertendo qualquer reserva parcial | `409` |
| `CA05` | Pedido com produto inexistente | Rejeita `produtoId` não cadastrado com erro padronizado e *rollback* integral da transação | `404` |
| `CA06` | Tentativa de manipulação do preço | Rejeita envio de campos extras como `precoUnitario` ou `valorTotal` (`extra="forbid"`), mesmo quando coincidem com o catálogo | `422` |
| `CA07` | Compra simultânea do último item | Em duas requisições concorrentes disputando a última unidade disponível, apenas uma reserva e cria o pedido e a outra falha sem gerar saldo negativo | Um `201` e um `409` |

---

## 3. MODELAGEM DO SISTEMA E DIAGRAMAS

Os quatro arquivos editáveis ficam em `docs/diagramas`. O diagrama de casos de uso tem duas páginas, uma para a operação da loja e outra para a administração.

### 3.1 Diagrama de Casos de Uso e descrição do UC01

Na visão operacional, o cliente e o atendente podem registrar pedidos e solicitar o pagamento. O cozinheiro acompanha os pedidos liberados para preparo. Na visão administrativa, o gerente acompanha a própria unidade e o administrador consulta a auditoria da rede. As elipses amarelas indicam funções previstas para outras versões.

**Figura 1 — Diagrama de Casos de Uso (Visão Operacional)**

![Diagrama de Casos de Uso — Visão Operacional](diagramas/casos-de-uso-operacional.png)

*Fonte — Diagramas do projeto Raízes do Nordeste (2026). O processo de elaboração está descrito na seção 8.1.*

**Figura 2 — Diagrama de Casos de Uso (Visão Administrativa)**

![Diagrama de Casos de Uso — Visão Administrativa](diagramas/casos-de-uso-administrativa.png)

*Fonte — Diagramas do projeto Raízes do Nordeste (2026). O processo de elaboração está descrito na seção 8.1.*

#### UC01 — Realizar pedido

O caso de uso completo está em [casos-de-uso.md](casos-de-uso.md).

| Elemento | Especificação do `UC01 — Realizar pedido` |
|---|---|
| **Atores e requisitos** | `CLIENTE` e `ATENDENTE` (`RF02`, `RF08`, `RF13`, `RF31`, `RF32`) |
| **Pré-condições** | Usuário autenticado e autorizado. Cliente e unidade identificados. Atendente vinculado à unidade em que registra o pedido |
| **Fluxo principal** | O usuário envia a unidade, o canal e os itens com suas quantidades. A API verifica a identidade e as permissões, inicia a transação e reserva cada item após conferir o saldo. Em seguida, calcula o total, registra o pedido, os itens e a auditoria. Depois de confirmar a transação, retorna HTTP 201. |
| **Fluxos alternativos** | No balcão, o atendente informa o `clienteId` e usa o canal `BALCAO` na própria loja. Antes de enviar o pedido, o usuário pode alterar os itens e as quantidades. A API calcula o preço com os dados da compra confirmada. |
| **Pós-condições** | Pedido persistido com `id`, `valorTotal` calculado no servidor, `canalPedido`, `clienteId`, `registradoPorId`, estoque reservado, status `AGUARDANDO_PAGAMENTO` e auditoria registrada |
| **Exceções HTTP** | `401` (sem autenticação), `403` (sem permissão / canal inválido para atendente), `404` (unidade/produto inexistente), `409` (produto indisponível na unidade ou estoque insuficiente), `422` (canal ausente/inválido, quantidade inválida ou campos extras de preço/total), `500` (erro interno, sem reserva parcial) |

### 3.2 Diagrama de Classes

O diagrama reúne oito classes. `Unidade` e `Produto` se relacionam por meio de `Estoque`. Cada `Pedido` identifica o comprador e o `Usuario` que fez o registro. A classe `ItemPedido` guarda a quantidade e o preço da compra. `Pagamento` registra o resultado do simulador e `RegistroAuditoria` mantém o histórico das operações.

**Figura 3 — Diagrama de Classes do MVP**

![Diagrama de Classes do MVP](diagramas/diagrama-de-classes.png)

*Fonte — Diagramas do projeto Raízes do Nordeste (2026). O processo de elaboração está descrito na seção 8.1.*

### 3.3 Diagrama Entidade-Relacionamento (DER)

O banco usa oito tabelas. A combinação de `unidade_id` e `produto_id` é única em `estoque`. A restrição em `pagamento.pedido_id` impede que um mesmo pedido tenha dois pagamentos gravados. Outras restrições impedem saldos negativos e reservas maiores que a quantidade total.

**Figura 4 — Diagrama Entidade-Relacionamento (DER)**

![Diagrama Entidade-Relacionamento (DER)](diagramas/diagrama-entidade-relacionamento.png)

*Fonte — Diagramas do projeto Raízes do Nordeste (2026). O processo de elaboração está descrito na seção 8.1.*

### 3.4 Diagrama de Sequência (Criação de Pedido e Pagamento)

A primeira transação reserva os itens e registra o pedido. O pagamento ocorre em outra transação. O bloco `alt` mostra os dois resultados definitivos. Na aprovação, a API registra o pagamento e baixa o estoque. Na negativa, registra a recusa e libera a reserva.

**Figura 5 — Diagrama de Sequência — Criação de Pedido e Pagamento**

![Diagrama de Sequência — Criação de Pedido e Pagamento](diagramas/diagrama-de-sequencia.png)

*Fonte — Diagramas do projeto Raízes do Nordeste (2026). O processo de elaboração está descrito na seção 8.1.*

---

## 4. ARQUITETURA E IMPLEMENTAÇÃO DA API REST

### 4.1 Tecnologias utilizadas

- **Linguagem** — Python 3.12+ (validado no Windows em Python 3.14.6)
- **Framework Web / OpenAPI** — FastAPI + Uvicorn + Pydantic v2
- **Persistência** — SQLAlchemy 2.x + SQLite (`PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000`)
- **Segurança** — `argon2-cffi` (Argon2id) + `PyJWT` (HS256, expiração de 60 minutos)
- **Qualidade e testes** — `pytest` + `httpx`/`TestClient` + coleção Postman (`CT01`–`CT21`)

### 4.2 Organização em camadas

Cada camada concentra uma parte do processamento de uma solicitação.

- `app/domain` define os perfis, os canais, os estados permitidos e as exceções das regras de negócio.
- `app/infrastructure` reúne a conexão com o banco, os modelos, os dados iniciais, a autenticação e o gateway simulado.
- `app/application/services.py` verifica permissões, calcula os totais e coordena as transações e a auditoria.
- `app/api` recebe as requisições, valida os dados e monta as respostas. O arquivo `app/main.py` inicializa a API e padroniza os erros.

### 4.3 Reserva de estoque e concorrência

No SQLite, a API inicia a transação de escrita com `BEGIN IMMEDIATE`. Para reservar um item, o comando `UPDATE` exige que o produto esteja ativo na unidade e que o saldo disponível seja suficiente. O saldo é a diferença entre `quantidade_total` e `quantidade_reservada`.

Se houver uma única tapioca disponível e duas compras simultâneas, somente uma consegue reservá-la. A outra recebe HTTP 409. Se esse segundo pedido já tiver reservado outros produtos, o banco desfaz também essas reservas. Os testes de concorrência e de reversão verificam as duas situações.

---

## 5. CONTRATOS DA API E DOCUMENTAÇÃO OPENAPI

Os [contratos da API](contratos-api.md) detalham as entradas e respostas. Com o servidor em execução, a documentação interativa fica em `/docs` e o esquema OpenAPI em `/openapi.json`.

### 5.1 Resumo dos 11 endpoints (`/api/v1`)

| Método | Endpoint | Perfis autorizados | Finalidade | Códigos HTTP |
|---|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Público | Autentica usuário e emite JWT (60 min) | `200`, `401`, `422` |
| `POST` | `/api/v1/clientes` | Público | Cadastra novo cliente (`CLIENTE`) | `201`, `409`, `422` |
| `GET` | `/api/v1/unidades` | Público | Lista unidades ativas | `200` |
| `GET` | `/api/v1/unidades/{id}/cardapio` | Público | Cardápio ativo da unidade com indicador `disponivel` (`true`/`false`) | `200`, `404`, `422` |
| `POST` | `/api/v1/pedidos` | `CLIENTE`, `ATENDENTE` | Cria pedido, calcula total e reserva estoque | `201`, `401`, `403`, `404`, `409`, `422` |
| `GET` | `/api/v1/pedidos` | `CLIENTE`, `ATENDENTE`, `COZINHEIRO`, `GERENTE` | Lista pedidos no escopo do perfil (`canalPedido`, `status`) | `200`, `401`, `403`, `422` |
| `GET` | `/api/v1/pedidos/{id}` | `CLIENTE`, `ATENDENTE`, `COZINHEIRO`, `GERENTE` | Detalha pedido, itens e preços históricos | `200`, `401`, `403`, `404`, `422` |
| `POST` | `/api/v1/pedidos/{id}/pagamento` | `CLIENTE`, `ATENDENTE` | Processa pagamento mock e baixa/libera reserva do pedido | `201`, `401`, `403`, `404`, `409`, `422`, `503` |
| `PATCH` | `/api/v1/pedidos/{id}/status` | `COZINHEIRO`, `ATENDENTE` | Atualiza status conforme matriz de transições | `200`, `401`, `403`, `404`, `409`, `422` |
| `GET` | `/api/v1/unidades/{id}/estoque` | `GERENTE` | Consulta saldos de estoque da própria unidade | `200`, `401`, `403`, `404`, `422` |
| `GET` | `/api/v1/auditoria` | `ADMINISTRADOR` | Consulta trilha de auditoria com filtros | `200`, `401`, `403`, `422` |

### 5.2 Estados do pedido

O pedido começa em `AGUARDANDO_PAGAMENTO`. Após a aprovação, passa para `PAGAMENTO_APROVADO`. O cozinheiro inicia o preparo (`EM_PREPARO`) e o finaliza (`PRONTO`). O atendente confirma a entrega (`ENTREGUE`).
A negativa encerra o pedido em `PAGAMENTO_NEGADO`. Tentar pular uma etapa gera HTTP 409. Se o perfil não puder executar a operação, a API retorna HTTP 403.

### 5.3 Exemplo de criação e respostas de erro

No exemplo do CT05, o cliente pede duas tapiocas e um cuscuz pelo aplicativo. A requisição `POST /api/v1/pedidos` usa o token do cliente e envia o corpo abaixo.

```json
{
  "unidadeId": 1,
  "canalPedido": "APP",
  "itens": [
    { "produtoId": 1, "quantidade": 2 },
    { "produtoId": 2, "quantidade": 1 }
  ]
}
```

A API consulta o preço de cada produto. As duas tapiocas custam R$ 20,00 e o cuscuz custa R$ 15,00. A resposta HTTP 201 contém o valor total de R$ 35,00.

```json
{
  "id": 1,
  "unidadeId": 1,
  "clienteId": 1,
  "registradoPorId": 1,
  "canalPedido": "APP",
  "status": "AGUARDANDO_PAGAMENTO",
  "valorTotal": "35.00",
  "dataCriacao": "2026-12-17T23:36:18Z",
  "itens": [
    { "produtoId": 1, "quantidade": 2, "precoUnitario": "10.00", "subtotal": "20.00" },
    { "produtoId": 2, "quantidade": 1, "precoUnitario": "15.00", "subtotal": "15.00" }
  ]
}
```

Se faltar estoque, a API retorna HTTP 409 com uma mensagem no campo `detail`.

```json
{ "detail": "Estoque insuficiente para o produto 'Tapioca com queijo coalho'." }
```

Se faltar o campo obrigatório `canalPedido`, a resposta HTTP 422 identifica a origem do erro.

```json
{
  "detail": [
    { "loc": ["body", "canalPedido"], "msg": "Field required", "type": "missing" }
  ]
}
```

---

## 6. PRIVACIDADE (LGPD) E SEGURANÇA DA INFORMAÇÃO

O cadastro pede nome, e-mail e senha. A API guarda o hash da senha. Os dados de perfil e unidade delimitam o acesso. Como o pagamento é simulado, o cliente não informa número de cartão ou dados bancários.

O [documento de privacidade](privacidade-e-seguranca.md) relaciona os dados às finalidades e às hipóteses consideradas no estudo da Lei nº 13.709/2018. Para a execução da compra, considera a execução do contrato (art. 7º, V). Para os controles de acesso e a auditoria, considera o legítimo interesse (art. 7º, IX) e as medidas de segurança do art. 46.

### 6.1 Controles implementados no MVP

- As senhas são protegidas com Argon2id. A API não devolve a senha nem o hash.
- O token JWT vale por 60 minutos. A API exige uma chave externa de pelo menos 32 caracteres.
- A cada chamada autenticada, a API consulta o perfil e a unidade do usuário no banco. O cliente só pode acessar os próprios pedidos.
- Campos extras no corpo de uma requisição geram HTTP 422. As respostas de validação omitem `input` e `ctx` para evitar a devolução de dados sensíveis.
- A auditoria registra operações de cadastro, pedidos, estoque, pagamento e status. A aplicação ainda não registra individualmente as consultas a dados pessoais.

### 6.2 Medidas previstas para produção (fora do MVP)

Para a fidelidade, a proposta é registrar a concessão e a revogação do consentimento com data, hora e versão dos termos. A compra continuará disponível para quem decidir sair do programa. Também ficam para avaliação os prazos de retenção dos registros, o descarte ou a anonimização dos dados e os controles de acesso em produção.

---

## 7. PLANO DE TESTES E EVIDÊNCIAS DE EXECUÇÃO

O [plano de testes](plano-de-testes.md) apresenta as entradas, as condições de execução e as respostas esperadas. Os testes do pytest e as verificações do Postman são contabilizados separadamente.

### 7.1 Testes automatizados (`pytest`)

O pytest usa bancos SQLite temporários. A execução cobre 41 testes em dois arquivos.

- `tests/test_database.py` reúne 11 testes de integridade, chaves estrangeiras, restrições de dados, verificação de senhas e reversão de transações.
- `tests/test_api_mvp.py` reúne 30 testes da API. Entre os casos estão a compra simultânea do último item, a repetição de um pagamento, a falha do gateway e a restrição de acesso entre unidades.

### 7.2 Coleção Postman (`CT01`–`CT21`)

A coleção tem quatro pastas com 36 requisições e 63 verificações. Os passos de preparação fazem parte da execução.

1. **Fluxo principal (CT01 a CT11).** O cliente entra no sistema, consulta o cardápio e cria o pedido de R$ 35,00. A sequência acompanha o pagamento, o preparo, a entrega e as consultas de estoque e auditoria.
2. **Pedido no balcão (CT12).** O atendente registra uma compra em nome do cliente usando o canal `BALCAO`.
3. **Erros e permissões (CT13 a CT20).** Os cenários verificam ausência de token, restrições de perfil, dados inválidos, produto inexistente, falta de saldo e repetição de pagamento.
4. **Pagamento negado (CT21).** O gerente consulta o saldo antes da compra. O cliente pede duas tapiocas e o gateway simula a negativa. A consulta final permite conferir se a API liberou apenas as duas unidades desse pedido.

#### Matriz resumida dos cenários (`CT01`–`CT21`)

| Código | Endpoint | Esperado | Requisição na coleção Postman |
|---|---|---|---|
| `CT01` | `POST /api/v1/auth/login` | `200` + JWT (`expiresIn=3600`) | Pasta 1 > `CT01 — Autenticar cliente` |
| `CT02` | `POST /api/v1/clientes` | `201` + `perfil="CLIENTE"` (sem hash) | Pasta 1 > `CT02 — Cadastrar novo cliente` |
| `CT03` | `GET /api/v1/unidades` | `200` + Natal e Recife ativas | Pasta 1 > `CT03 — Listar unidades ativas` |
| `CT04` | `GET /api/v1/unidades/1/cardapio` | `200` + `preco` e `disponivel` | Pasta 1 > `CT04 — Consultar cardápio da unidade` |
| `CT05` | `POST /api/v1/pedidos` | `201` + `valorTotal="35.00"` + reserva | Pasta 1 > `CT05 — Criar pedido como cliente (APP)` |
| `CT06` | `GET /api/v1/pedidos?canalPedido=APP` | `200` + filtro por canal `APP` | Pasta 1 > `CT06 — Listar pedidos filtrados por canal` |
| `CT07` | `GET /api/v1/pedidos/{id}` | `200` + itens e preços históricos | Pasta 1 > `CT07 — Detalhar pedido com itens e preços históricos` |
| `CT08` | `POST /api/v1/pedidos/{id}/pagamento` | `201` + `APROVADO` + baixa | Pasta 1 > `CT08 — Processar pagamento aprovado (mock)` |
| `CT09a`–`c` | `PATCH /api/v1/pedidos/{id}/status` | `200` (`EM_PREPARO` → `PRONTO` → `ENTREGUE`) | Pasta 1 > `CT09a`, `CT09b` e `CT09c` |
| `CT10` | `GET /api/v1/unidades/1/estoque` | `200` + saldos da própria unidade | Pasta 1 > `CT10 — Consultar estoque da unidade (Gerente)` |
| `CT11` | `GET /api/v1/auditoria` | `200` + trilha completa do pedido | Pasta 1 > `CT11 — Consultar auditoria completa do pedido (Administrador)` |
| `CT12` | `POST /api/v1/pedidos` | `201` + `BALCAO` (`RF13`) | Pasta 2 > `CT12 — Criar pedido no balcão em nome do cliente (RF13)` |
| `CT13` | `GET /api/v1/pedidos` | `401` (sem token) | Pasta 3 > `CT13 — Consultar pedidos sem token (401)` |
| `CT14` | `GET /api/v1/auditoria` | `403` (`CLIENTE` sem permissão) | Pasta 3 > `CT14 — Consultar auditoria com perfil cliente (403)` |
| `CT15` | `POST /api/v1/pedidos` | `422` (`canalPedido` ausente) | Pasta 3 > `CT15 — Criar pedido sem canalPedido (422)` |
| `CT16` | `POST /api/v1/pedidos` | `422` (`quantidade=-1`) | Pasta 3 > `CT16 — Informar quantidade negativa no pedido (422)` |
| `CT17` | `POST /api/v1/pedidos` | `404` (`produtoId=9999`) | Pasta 3 > `CT17 — Pedir produto inexistente (404)` |
| `CT18` | `POST /api/v1/pedidos` | `409` (estoque insuficiente) | Pasta 3 > `CT18 — Pedir quantidade acima do estoque disponível (409)` |
| `CT19` | `POST /api/v1/pedidos/{id}/pagamento` | `409` (pagamento duplicado) | Pasta 3 > `CT19 — Repetir pagamento em pedido já processado (409)` |
| `CT20` | `POST /api/v1/pedidos` | `403` (atendente fora de `BALCAO`) | Pasta 3 > `CT20 — Atendente tentando criar pedido fora do canal BALCAO (403)` |
| `CT21a`–`c` | `GET .../estoque`, `POST /pedidos`, `POST .../pagamento` | `201` (`NEGADO` / `PAGAMENTO_NEGADO`) + reserva liberada | Pasta 4 > `Setup — Snapshot`, `CT21a`, `Setup — Conferir reserva`, `CT21b`, `CT21c` |

### 7.3 Evidências coletadas em ambiente local (Windows)

As capturas mostram a execução no Windows. Os testes do Postman usaram a API local em `http://127.0.0.1:8000`.

**Figura 6 — Testes automatizados no Windows (`pytest`)**

![Testes automatizados no Windows](evidencias/figura-6-pytest.png)

*Fonte — Captura de tela da execução local no Windows (2026).*

Na execução da Figura 6, os 41 testes passaram em 8,54 segundos. O único aviso se refere ao uso do `httpx` pelo `TestClient`. Na nova execução do projeto integrado, os 41 testes passaram em 8,12 segundos.

**Figura 7 — Documentação da API no Swagger UI (`/docs`)**

![Documentação da API no Swagger](evidencias/figura-7-swagger.webp)

*Fonte — Captura de tela da execução local no Windows (2026).*

A página `/docs` apresenta as **11 operações** da API agrupadas por recursos e seus esquemas OpenAPI.

**Figura 8 — Postman — fluxo principal, atendimento em balcão e cenários de erro (Pastas 1 a 3)**

![Postman — fluxo principal, atendimento e cenários de erro](evidencias/figura-8-postman-aprovado.webp)

*Fonte — Captura de tela da execução local no Windows (2026).*

Na execução com `RAIZES_MOCK_RESULTADO=APROVADO`, as três primeiras pastas passaram nas 51 verificações. A captura mostra o resumo da rodada e as primeiras requisições.

**Figura 9 — Postman — pagamento negado e liberação da reserva (Pasta 4)**

![Postman — pagamento negado e liberação da reserva](evidencias/figura-9-postman-negado.webp)

*Fonte — Captura de tela da execução local no Windows (2026).*

Com `RAIZES_MOCK_RESULTADO=NEGADO`, a pasta 4 passou nas 12 verificações. As consultas de estoque permitem comparar os saldos do mesmo produto antes e depois da negativa.

**Conferência do estoque da tapioca com queijo coalho no CT21** (`produtoId = 1`, Natal)

| Momento da consulta | Total | Reservada | Disponível |
|---|---:|---:|---:|
| Antes do `CT21a` (`Setup — Snapshot do estoque antes da negativa`) | 48 | 1 | 47 |
| Após a criação do pedido no `CT21a` (`Setup — Conferir reserva`) | 48 | 3 | 45 |
| Após a negativa no `CT21b`, na consulta `CT21c` | 48 | 1 | 47 |

*Fonte — Respostas JSON da consulta `GET /api/v1/unidades/1/estoque` no Postman durante o CT21 (2026).*

**Figura 10 — Registros JSON do estoque da Tapioca (`produtoId = 1`) antes, durante a reserva e após a negativa do pagamento no CT21**

![CT21 — Estoque antes do pedido: total 48, reservada 1, disponível 47](evidencias/ct21-antes.webp)
![CT21 — Estoque após reserva de 2 unidades: total 48, reservada 3, disponível 45](evidencias/ct21-reserva.png)
![CT21 — Estoque após pagamento negado: total 48, reservada 1, disponível 47](evidencias/ct21-negativa.webp)

*Fonte — Capturas de tela das respostas JSON no Postman durante a execução local do CT21 (2026).*

A unidade que já estava reservada pertencia ao pedido de balcão do CT12. A negativa do CT21 devolveu as duas tapiocas à venda e preservou essa reserva anterior. Por isso, o saldo disponível voltou a 47, e não a 48.

---

## 8. CONCLUSÃO E EVOLUÇÕES FUTURAS

A primeira versão acompanha um pedido desde a criação até a entrega. A prioridade foi garantir que o aplicativo, o balcão e os demais canais compartilhassem o mesmo saldo de cada unidade. Os testes mostraram que, na disputa pela última unidade, apenas um pedido consegue reservá-la.

O UC01 corresponde à rota `POST /api/v1/pedidos`. No modelo de classes e no banco, o pedido mantém a identificação do cliente e de quem registrou a venda. A sequência de criação e pagamento explica por que a reserva precisa existir antes da cobrança.

No teste de pagamento negado, o saldo disponível caiu de 47 para 45 e voltou a 47. Quando o gateway falha, o resultado é diferente. A API retorna HTTP 503 e mantém a reserva até que haja um resultado definitivo.

A API restringe as operações por perfil e unidade e registra as mudanças na auditoria. A execução local cobriu os 41 testes automatizados e as 63 verificações da coleção. Esses resultados se referem ao ambiente de teste com SQLite e pagamento simulado.

Uma limitação importante é que um pedido abandonado pode manter produtos reservados por tempo indeterminado. Antes de usar um gateway real, será preciso definir como liberar essas reservas e como conferir pagamentos de resultado incerto. O programa de fidelidade, os estornos e a gestão do catálogo também ficaram fora desta entrega.

### 8.1 Uso de inteligência artificial

Defini as regras de acesso por unidade e o que entraria na primeira versão do projeto. Ajustei os diagramas no Draw.io e testei a API no Windows. Um dos pontos que conferi no Postman foi se a negativa de um pagamento preservava a reserva de outro pedido.

Usei o Claude, o ChatGPT e o Antigravity para estudar os conceitos e revisar o trabalho. No [registro de uso de IA](uso-de-ia.md), descrevi o que aproveitei em cada etapa e as verificações que fiz.

---

## REFERÊNCIAS

BIRYUKOV, A., DINU, D., KHOVRATOVICH, D. e JOSEFSSON, S. **Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications**: RFC 9106. Internet Engineering Task Force (IETF), 2021. Disponível em: <https://datatracker.ietf.org/doc/html/rfc9106>. Acesso em [PREENCHER DATA].

BRASIL. **Lei nº 13.709, de 14 de agosto de 2018**. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018. Disponível em: <https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm>. Acesso em [PREENCHER DATA].

FASTAPI. **FastAPI documentation**. Disponível em: <https://fastapi.tiangolo.com/>. Acesso em [PREENCHER DATA].

JONES, M., BRADLEY, J. e SAKIMURA, N. **JSON Web Token (JWT)**: RFC 7519. Internet Engineering Task Force (IETF), 2015. Disponível em: <https://datatracker.ietf.org/doc/html/rfc7519>. Acesso em [PREENCHER DATA].

PYDANTIC. **Pydantic v2 documentation**. Disponível em: <https://docs.pydantic.dev/>. Acesso em [PREENCHER DATA].

PYTEST. **pytest documentation**. Disponível em: <https://docs.pytest.org/>. Acesso em [PREENCHER DATA].

SQLALCHEMY. **SQLAlchemy 2.0 documentation**. Disponível em: <https://docs.sqlalchemy.org/>. Acesso em [PREENCHER DATA].

SQLITE. **SQLite documentation — Transaction and Locking**. Disponível em: <https://www.sqlite.org/lang_transaction.html>. Acesso em [PREENCHER DATA].
