# Contratos da API — Raízes do Nordeste

## 1. Definições gerais

Os cinco canais usam a mesma API para registrar e consultar pedidos. Este documento descreve os dados de entrada, as respostas e as permissões das 11 operações disponíveis em `/api/v1`.

### 1.1. Padrões técnicos

| Configuração | Definição |
|---|---|
| Arquitetura da API | REST |
| Linguagem | Python |
| Framework | FastAPI |
| Banco de dados | SQLite |
| ORM | SQLAlchemy |
| Validação de dados | Pydantic |
| Formato de comunicação | JSON |
| Versionamento | v1 |
| Prefixo dos endpoints | /api/v1 |
| Autenticação | JWT |
| Armazenamento de senhas | Hash Argon2id |
| Documentação interativa | Swagger / OpenAPI |
| Testes automatizados | Pytest |

### 1.2. Canais de atendimento

O campo `canalPedido` é obrigatório. A API aceita cinco valores.

- APP
- TOTEM
- BALCAO
- PICKUP
- WEB

A API registra o canal ao criar o pedido e aceita esse campo como filtro na listagem.

### 1.3. Perfis de acesso

| Perfil | Responsabilidades no MVP |
|---|---|
| CLIENTE | Criar pedidos, realizar pagamentos e consultar seus próprios pedidos. |
| ATENDENTE | Registrar pedidos de balcão, consultar pedidos, processar pagamentos e confirmar entregas na própria unidade. |
| COZINHEIRO | Consultar pedidos da sua unidade e atualizar as etapas de preparação. |
| GERENTE | Consultar pedidos e estoques da sua unidade. |
| ADMINISTRADOR | Consultar registros de auditoria. |

As permissões deverão ser validadas pelo back-end, considerando o perfil do usuário autenticado e seu vínculo com a unidade.

## 2. Padronização das requisições e respostas

### 2.1. Nomenclatura

| Elemento | Padrão | Exemplo |
|---|---|---|
| Endpoints | Minúsculas e substantivos | /pedidos |
| Atributos JSON | camelCase | valorTotal |
| Atributos Python | snake_case | valor_total |
| Tabelas do banco | snake_case | item_pedido |
| Valores enumerados | Caixa alta | AGUARDANDO_PAGAMENTO |

### 2.2. Tipos de dados

| Tipo de informação | Representação |
|---|---|
| Identificadores | Inteiros |
| Textos | Strings |
| Quantidades | Inteiros |
| Valores monetários | Strings decimais com duas casas nas respostas JSON |
| Indicadores lógicos | Booleanos |
| Datas e horários | ISO 8601 em UTC |
| Valores opcionais | null |

Os valores monetários serão tratados internamente utilizando Decimal, evitando operações financeiras com ponto flutuante.

### 2.3. Autenticação

Os endpoints protegidos deverão receber um token JWT no cabeçalho Authorization, utilizando o padrão Bearer Token.

**Exemplo**

```http
Authorization: Bearer token_jwt
```

A identificação do usuário responsável pela operação deverá ser obtida a partir da autenticação, sem depender de informações fornecidas pelo cliente da API.

### 2.4. Respostas de sucesso

As respostas de sucesso deverão retornar os dados do recurso solicitado ou criado, utilizando o código HTTP correspondente à operação.

**Exemplo**

```json
{
    "id": 1,
    "nome": "Raízes do Nordeste - Natal",
    "cidade": "Natal",
    "ativa": true
}
```

Consultas com vários resultados retornam listas JSON. Se nenhum registro corresponder aos filtros, a resposta será `[]`.

### 2.5. Respostas de erro

A API usa o campo `detail` para explicar o erro. Nos conflitos de estoque, por exemplo, a mensagem informa qual produto está em falta.

**Exemplo**

```json
{
    "detail": "Estoque insuficiente para o produto 'Tapioca com queijo coalho'."
}
```

Nos erros de validação, `detail` pode conter uma lista com a localização do campo (`loc`), a mensagem (`msg`) e o tipo do erro (`type`).

Informações internas do sistema, senhas, tokens e detalhes sensíveis de exceções não deverão ser expostos nas respostas de erro.

### 2.6. Regras gerais de negócio

- A API consulta os preços do catálogo e calcula o total do pedido.
- Campos não previstos no contrato da requisição deverão ser rejeitados.
- A disponibilidade dos produtos deverá considerar a unidade selecionada.
- A quantidade disponível será calculada pela diferença entre o estoque total e a quantidade reservada.
- A criação do pedido e a reserva de estoque deverão ocorrer na mesma transação.
- O banco aceita no máximo um pagamento por pedido.
- Na aprovação, a API desconta a quantidade comprada do estoque total e da reserva.
- Na negativa, a API libera apenas a quantidade reservada para aquele pedido.
- Após uma negativa definitiva, o cliente precisa criar outro pedido. Uma falha do gateway mantém a reserva e não gera pagamento.
- As alterações de status deverão respeitar o fluxo definido na modelagem do sistema.
- Operações sensíveis deverão gerar registros de auditoria.
- Usuários vinculados a uma unidade não poderão acessar indevidamente os dados de outras unidades.

### 2.7. Status dos pedidos

Os pedidos poderão assumir os seguintes status:

- AGUARDANDO_PAGAMENTO
- PAGAMENTO_APROVADO
- PAGAMENTO_NEGADO
- EM_PREPARO
- PRONTO
- ENTREGUE

### 2.8. Status dos pagamentos

O Gateway Mock poderá retornar os seguintes resultados:

- APROVADO
- NEGADO

O processamento de pagamentos será simulado, sem integração com instituições financeiras reais.

## 3. Códigos de retorno HTTP

- **200 (OK)** — Consulta, processamento ou atualização realizada com sucesso.
- **201 (Created)** — Recurso criado com sucesso.
- **401 (Unauthorized)** — Credenciais inválidas ou ausência de autenticação válida.
- **403 (Forbidden)** — Usuário autenticado sem permissão para executar a operação.
- **404 (Not Found)** — Recurso solicitado não encontrado.
- **409 (Conflict)** — Conflito com uma regra de negócio ou estado atual do recurso.
- **422 (Unprocessable Entity)** — Dados da requisição inválidos.
- **500 (Internal Server Error)** — Erro interno inesperado no processamento.
- **503 (Service Unavailable)** — Falha no gateway simulado. A API mantém o pedido em `AGUARDANDO_PAGAMENTO` e preserva a reserva.

## 4. Endpoints

### 4.1. Autenticação

**Endpoint** — POST /api/v1/auth/login

**Descrição** — Autenticar um usuário cadastrado e fornecer um token de acesso para utilização dos endpoints protegidos.

**Acesso** — Público.

**Corpo da requisição**

```json
{
    "email": "cliente@raizes.test",
    "senha": "SenhaExemplo123!"
}
```

**Resposta — HTTP 200**

```json
{
    "accessToken": "token_jwt",
    "tokenType": "bearer",
    "expiresIn": 3600
}
```

**Códigos de retorno**

- **200 (OK)** — Autenticação realizada com sucesso.
- **401 (Unauthorized)** — E-mail ou senha inválidos.
- **422 (Unprocessable Entity)** — Dados obrigatórios ausentes ou inválidos.

**Regras de negócio**

- O usuário deverá estar previamente cadastrado.
- A senha informada deverá ser validada utilizando Argon2id.
- O token deverá identificar o usuário autenticado.
- O token terá validade de 60 minutos.
- O refresh token não será contemplado no MVP.
- As permissões deverão considerar o perfil e a unidade do usuário.
- Credenciais inválidas deverão retornar uma mensagem genérica, sem informar se o e-mail está cadastrado.
- A senha e seu hash não deverão ser retornados pela API.

### 4.2. Clientes

**Endpoint** — POST /api/v1/clientes

**Descrição** — Realizar o cadastro de um novo cliente na plataforma.

**Acesso** — Público.

**Corpo da requisição**

```json
{
    "nome": "João da Silva",
    "email": "joao@exemplo.com",
    "senha": "SenhaExemplo123!"
}
```

**Resposta — HTTP 201**

```json
{
    "id": 6,
    "nome": "João da Silva",
    "email": "joao@exemplo.com",
    "perfil": "CLIENTE"
}
```

**Códigos de retorno**

- **201 (Created)** — Cliente cadastrado com sucesso.
- **409 (Conflict)** — E-mail já cadastrado.
- **422 (Unprocessable Entity)** — Dados obrigatórios ausentes ou inválidos.

**Regras de negócio**

- O nome, o e-mail e a senha são obrigatórios.
- O e-mail deverá possuir formato válido e ser único.
- O e-mail deverá ser normalizado para letras minúsculas.
- A senha deverá possuir no mínimo 8 caracteres.
- A senha deverá ser armazenada utilizando Argon2id.
- O perfil CLIENTE deverá ser atribuído automaticamente pelo back-end.
- O cliente não deverá possuir vínculo obrigatório com uma unidade.
- Não será permitido informar o perfil ou a unidade no corpo da requisição.
- Os demais perfis de usuários serão cadastrados inicialmente pelo seed.
- O cadastro não realizará a autenticação automática do cliente.
- A senha e seu hash não deverão ser retornados pela API.

### 4.3. Unidades

**Endpoint** — GET /api/v1/unidades

**Descrição** — Listar as unidades de atendimento ativas do Raízes do Nordeste.

**Acesso** — Público.

**Parâmetros** — Não possui.

**Resposta — HTTP 200**

```json
[
    {
        "id": 1,
        "nome": "Raízes do Nordeste - Natal",
        "cidade": "Natal",
        "ativa": true
    },
    {
        "id": 2,
        "nome": "Raízes do Nordeste - Recife",
        "cidade": "Recife",
        "ativa": true
    }
]
```

**Códigos de retorno**

- **200 (OK)** — Consulta realizada com sucesso.

**Regras de negócio**

- Somente unidades ativas deverão ser retornadas.
- Caso não existam unidades ativas, deverá ser retornada uma lista vazia.
- O cadastro e a manutenção das unidades não serão contemplados pela API no MVP.
- As unidades iniciais serão cadastradas pelo seed.

### 4.4. Cardápio

**Endpoint** — GET /api/v1/unidades/{id}/cardapio

**Descrição** — Consultar os produtos disponíveis para realização de pedidos em uma unidade específica.

**Acesso** — Público.

**Parâmetros de rota**

- **id** — Identificador inteiro da unidade.

**Exemplo de requisição** — GET /api/v1/unidades/1/cardapio

**Resposta — HTTP 200**

```json
[
    {
        "id": 1,
        "nome": "Tapioca com queijo coalho",
        "descricao": "Tapioca recheada com queijo coalho",
        "preco": "10.00",
        "disponivel": true
    },
    {
        "id": 2,
        "nome": "Cuscuz com carne de sol",
        "descricao": "Cuscuz nordestino com carne de sol",
        "preco": "15.00",
        "disponivel": true
    }
]
```

**Códigos de retorno**

- **200 (OK)** — Cardápio consultado com sucesso.
- **404 (Not Found)** — Unidade inexistente ou inativa.
- **422 (Unprocessable Entity)** — Identificador da unidade inválido.

**Regras de negócio**

- A unidade deverá existir e estar ativa.
- Somente produtos ativos deverão ser apresentados.
- O produto deverá possuir um registro de estoque na unidade consultada.
- O produto deverá estar ativo na unidade.
- A quantidade disponível será calculada pela diferença entre a quantidade total e a quantidade reservada.
- Produtos sem quantidade disponível serão apresentados com o atributo disponivel igual a false.
- O preço apresentado deverá corresponder ao preço cadastrado na tabela produto.
- As quantidades internas de estoque não deverão ser expostas no cardápio.
- Caso não existam produtos elegíveis, deverá ser retornada uma lista vazia.
- A disponibilidade deverá ser validada novamente no momento da criação do pedido.

### 4.5. Pedidos

#### 4.5.1. Criação de pedido

**Endpoint** — POST /api/v1/pedidos

**Descrição** — Registrar um novo pedido, calcular seu valor total e realizar a reserva dos produtos no estoque da unidade selecionada.

**Acesso** — CLIENTE e ATENDENTE.

**Corpo da requisição**

```json
{
    "unidadeId": 1,
    "canalPedido": "APP",
    "itens": [
        {
            "produtoId": 1,
            "quantidade": 2
        },
        {
            "produtoId": 2,
            "quantidade": 1
        }
    ]
}
```

Quando o pedido for registrado por um ATENDENTE, deverá ser informado também o atributo `clienteId`, identificando o cliente responsável pelo pedido, utilizando obrigatoriamente o canal `BALCAO` (RF13).

**Resposta — HTTP 201**

```json
{
    "id": 1,
    "clienteId": 1,
    "registradoPorId": 1,
    "unidadeId": 1,
    "canalPedido": "APP",
    "status": "AGUARDANDO_PAGAMENTO",
    "valorTotal": "35.00",
    "dataCriacao": "2026-12-16T23:00:00Z",
    "itens": [
        {
            "produtoId": 1,
            "quantidade": 2,
            "precoUnitario": "10.00",
            "subtotal": "20.00"
        },
        {
            "produtoId": 2,
            "quantidade": 1,
            "precoUnitario": "15.00",
            "subtotal": "15.00"
        }
    ]
}
```

**Códigos de retorno**

- **201 (Created)** — Pedido criado e estoque reservado com sucesso.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para registrar o pedido na unidade ou no canal informado (ex.: atendente fora da própria unidade ou fora do canal `BALCAO`).
- **404 (Not Found)** — Cliente, produto ou unidade não encontrado, ou unidade inativa.
- **409 (Conflict)** — Estoque insuficiente ou produto indisponível.
- **422 (Unprocessable Entity)** — Dados obrigatórios ausentes ou inválidos (incluindo campos extras como preço/total, cliente informando `clienteId` ou atendente omitindo `clienteId`).

**Regras de negócio**

- O pedido deverá possuir pelo menos um item.
- A quantidade de cada item deverá ser um número inteiro maior que zero.
- Não será permitido informar o mesmo produto mais de uma vez na lista de itens.
- O canal do pedido deverá corresponder a um dos valores definidos na seção 1.2.
- A unidade deverá existir e estar ativa.
- Os produtos deverão estar ativos no sistema e na unidade selecionada.
- O CLIENTE somente poderá registrar pedidos em seu próprio nome, sem informar `clienteId` na requisição.
- O ATENDENTE somente poderá registrar pedidos em sua unidade, utilizando exclusivamente o canal `BALCAO` (RF13) e informando o `clienteId` de um usuário com perfil `CLIENTE`.
- O responsável pelo registro deverá ser identificado automaticamente através da autenticação.
- Os preços dos produtos deverão ser consultados no banco de dados.
- Não será permitido informar preços, subtotais ou valores totais na requisição.
- O subtotal será calculado multiplicando a quantidade pelo preço unitário.
- O valor total será calculado pela soma dos subtotais.
- O preço unitário vigente deverá ser armazenado em cada item do pedido.
- A API consulta a disponibilidade na unidade escolhida.
- Na mesma transação, a API verifica o saldo ao reservar cada item. Se algum item faltar, desfaz as reservas desse pedido.
- A criação do pedido, seus itens, a reserva de estoque e os registros de auditoria deverão ocorrer na mesma transação.
- O pedido deverá assumir inicialmente o status AGUARDANDO_PAGAMENTO.
- A quantidade total do estoque não deverá ser reduzida nesta etapa.
- Em caso de falha, todas as alterações da transação deverão ser desfeitas.

#### 4.5.2. Listagem de pedidos

**Endpoint** — GET /api/v1/pedidos

**Descrição** — Consultar os pedidos conforme as permissões do usuário autenticado.

**Acesso** — CLIENTE, ATENDENTE, COZINHEIRO e GERENTE.

**Parâmetros de consulta opcionais**

- **canalPedido** — Filtrar pedidos pelo canal de atendimento.
- **status** — Filtrar pedidos pelo status atual.

**Exemplo de requisição**

GET /api/v1/pedidos?canalPedido=APP&status=AGUARDANDO_PAGAMENTO

**Resposta — HTTP 200**

```json
[
    {
        "id": 1,
        "clienteId": 1,
        "registradoPorId": 1,
        "unidadeId": 1,
        "canalPedido": "APP",
        "status": "AGUARDANDO_PAGAMENTO",
        "valorTotal": "35.00",
        "dataCriacao": "2026-12-16T23:00:00Z"
    }
]
```

**Códigos de retorno**

- **200 (OK)** — Consulta realizada com sucesso.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para consultar pedidos (ex.: perfil `ADMINISTRADOR`).
- **422 (Unprocessable Entity)** — Parâmetros de consulta inválidos.

**Regras de negócio**

- O `CLIENTE` visualiza somente os seus próprios pedidos.
- O `ATENDENTE` e o `GERENTE` visualizam somente os pedidos da unidade à qual estão vinculados.
- O `COZINHEIRO` visualiza somente os pedidos da sua unidade nos status `PAGAMENTO_APROVADO`, `EM_PREPARO` e `PRONTO` (RF17).
- Os filtros opcionais `canalPedido` e `status` podem ser informados isoladamente ou em conjunto.
- Os registros deverão ser apresentados do mais recente para o mais antigo.
- Caso não existam pedidos para o escopo ou filtros informados, deverá ser retornada uma lista vazia.

#### 4.5.3. Detalhamento de pedido

**Endpoint** — GET /api/v1/pedidos/{id}

**Descrição** — Consultar os dados completos de um pedido específico, incluindo itens, quantidades e preços históricos praticados no momento da compra.

**Acesso** — CLIENTE, ATENDENTE, COZINHEIRO e GERENTE.

**Parâmetros de rota**

- **id** — Identificador inteiro do pedido.

**Resposta — HTTP 200**

```json
{
    "id": 1,
    "clienteId": 1,
    "registradoPorId": 1,
    "unidadeId": 1,
    "canalPedido": "APP",
    "status": "PAGAMENTO_APROVADO",
    "valorTotal": "35.00",
    "dataCriacao": "2026-12-16T23:00:00Z",
    "itens": [
        {
            "produtoId": 1,
            "quantidade": 2,
            "precoUnitario": "10.00",
            "subtotal": "20.00"
        },
        {
            "produtoId": 2,
            "quantidade": 1,
            "precoUnitario": "15.00",
            "subtotal": "15.00"
        }
    ]
}
```

**Códigos de retorno**

- **200 (OK)** — Pedido consultado com sucesso.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para consultar este pedido (outro cliente, outra unidade ou pedido fora do escopo da cozinha).
- **404 (Not Found)** — Pedido não encontrado.
- **422 (Unprocessable Entity)** — Identificador do pedido inválido.

**Regras de negócio**

- O `CLIENTE` somente poderá consultar seus próprios pedidos.
- O `ATENDENTE` e o `GERENTE` somente poderão consultar pedidos da sua unidade.
- O `COZINHEIRO` somente poderá consultar pedidos da sua unidade nos status `PAGAMENTO_APROVADO`, `EM_PREPARO` ou `PRONTO` (RF17 e RF18).
- Os preços unitários e subtotais deverão refletir os valores gravados no momento da criação do pedido, mesmo após futuras alterações no catálogo.

#### 4.5.4. Atualização de status do pedido

**Endpoint** — PATCH /api/v1/pedidos/{id}/status

**Descrição** — Atualizar o status operacional do pedido durante o preparo na cozinha e a confirmação da entrega.

**Acesso** — COZINHEIRO e ATENDENTE.

**Parâmetros de rota**

- **id** — Identificador inteiro do pedido.

**Corpo da requisição**

```json
{
    "status": "EM_PREPARO"
}
```

**Valores aceitos para `status`**

- `EM_PREPARO` (permitido ao `COZINHEIRO`, a partir de `PAGAMENTO_APROVADO`)
- `PRONTO` (permitido ao `COZINHEIRO`, a partir de `EM_PREPARO`)
- `ENTREGUE` (permitido ao `ATENDENTE`, a partir de `PRONTO`)

**Resposta — HTTP 200**

```json
{
    "id": 1,
    "clienteId": 1,
    "registradoPorId": 1,
    "unidadeId": 1,
    "canalPedido": "APP",
    "status": "EM_PREPARO",
    "valorTotal": "35.00",
    "dataCriacao": "2026-12-16T23:00:00Z"
}
```

**Códigos de retorno**

- **200 (OK)** — Status do pedido atualizado com sucesso.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para a transição ou vinculado a outra unidade.
- **404 (Not Found)** — Pedido não encontrado.
- **409 (Conflict)** — Transição incompatível com o status atual do pedido (não é permitido pular etapas nem alterar estados finais).
- **422 (Unprocessable Entity)** — Identificador ou status informado inválido.

**Regras de negócio**

- Apenas transições previstas na matriz de status (seção 7.3 de `docs/requisitos.md`) deverão ser aceitas.
- O `COZINHEIRO` e o `ATENDENTE` somente poderão atualizar pedidos da sua própria unidade.
- A validação do estado anterior, a atualização do pedido e o registro de auditoria deverão ocorrer na mesma transação.

### 4.6. Pagamentos

**Endpoint** — POST /api/v1/pedidos/{id}/pagamento

**Descrição** — Processar o pagamento simulado de um pedido e atualizar sua situação financeira e as respectivas quantidades de estoque.

**Acesso** — CLIENTE e ATENDENTE.

**Parâmetros de rota**

- **id** — Identificador inteiro do pedido.

**Corpo da requisição**

```json
{
    "meioPagamento": "PIX"
}
```

**Meios de pagamento aceitos**

- PIX
- CARTAO_CREDITO
- CARTAO_DEBITO
- DINHEIRO

**Resposta — HTTP 201 — Pagamento aprovado**

```json
{
    "id": 1,
    "pedidoId": 1,
    "status": "APROVADO",
    "statusPedido": "PAGAMENTO_APROVADO",
    "valor": "35.00",
    "meioPagamento": "PIX",
    "dataCriacao": "2026-12-16T23:05:00Z"
}
```

**Resposta — HTTP 201 — Pagamento negado**

```json
{
    "id": 1,
    "pedidoId": 1,
    "status": "NEGADO",
    "statusPedido": "PAGAMENTO_NEGADO",
    "valor": "35.00",
    "meioPagamento": "PIX",
    "dataCriacao": "2026-12-16T23:05:00Z"
}
```

**Códigos de retorno**

- **201 (Created)** — Processamento concluído e registro de pagamento criado, independentemente da aprovação ou negação.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para realizar o pagamento.
- **404 (Not Found)** — Pedido não encontrado.
- **409 (Conflict)** — Pedido já processado, status incompatível ou inconsistência no estoque reservado.
- **422 (Unprocessable Entity)** — Identificador ou meio de pagamento inválido.
- **503 (Service Unavailable)** — O gateway simulado devolveu uma resposta inesperada. A API desfaz a transação de pagamento e mantém o pedido e a reserva como estavam.

**Regras de negócio**

- O CLIENTE somente poderá realizar pagamentos de seus próprios pedidos.
- O ATENDENTE somente poderá processar pagamentos de pedidos da sua unidade.
- O pedido deverá estar no status AGUARDANDO_PAGAMENTO.
- Cada pedido poderá possuir somente um registro de pagamento.
- O valor do pagamento deverá corresponder ao valor total registrado no pedido.
- Não será permitido informar o valor ou o resultado do pagamento na requisição.
- O resultado deverá ser determinado pelo Gateway Mock.
- Em caso de aprovação, a quantidade total e a quantidade reservada deverão ser reduzidas de acordo com os itens do pedido.
- Em caso de negação, somente a quantidade reservada deverá ser reduzida.
- O pedido deverá assumir o status correspondente ao resultado do pagamento.
- Pedidos com pagamento negado não poderão receber novas tentativas de pagamento no MVP.
- A criação do pagamento, a atualização do pedido, as alterações de estoque e os registros de auditoria deverão ocorrer na mesma transação.
- Requisições repetidas ou simultâneas não deverão gerar pagamentos ou movimentações de estoque duplicadas.
- Em caso de falha na transação, todas as alterações deverão ser desfeitas.
- Nenhuma informação bancária ou dado sensível de cartão deverá ser armazenado ou exposto pela API.

### 4.7. Estoque

**Endpoint** — GET /api/v1/unidades/{id}/estoque

**Descrição** — Consultar a situação do estoque de uma determinada unidade.

**Acesso** — GERENTE.

**Parâmetros de rota**

- **id** — Identificador inteiro da unidade.

**Resposta — HTTP 200**

```json
[
    {
        "produtoId": 1,
        "nome": "Tapioca com queijo coalho",
        "quantidadeTotal": 50,
        "quantidadeReservada": 2,
        "quantidadeDisponivel": 48,
        "ativoNaUnidade": true
    },
    {
        "produtoId": 2,
        "nome": "Cuscuz com carne de sol",
        "quantidadeTotal": 40,
        "quantidadeReservada": 1,
        "quantidadeDisponivel": 39,
        "ativoNaUnidade": true
    }
]
```

**Códigos de retorno**

- **200 (OK)** — Estoque consultado com sucesso.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para consultar o estoque da unidade.
- **404 (Not Found)** — Unidade não encontrada.
- **422 (Unprocessable Entity)** — Identificador da unidade inválido.

**Regras de negócio**

- O GERENTE somente poderá consultar o estoque da unidade à qual está vinculado.
- A quantidade disponível deverá ser calculada pela diferença entre a quantidade total e a quantidade reservada.
- A consulta deverá apresentar todos os registros de estoque da unidade, incluindo produtos indisponíveis ou inativos.
- Nenhuma quantidade poderá possuir valor negativo.
- A quantidade reservada não poderá ultrapassar a quantidade total.
- Caso não existam registros de estoque, deverá ser retornada uma lista vazia.
- As quantidades iniciais serão cadastradas pelo seed.
- Ajustes manuais, reposições e transferências de estoque não serão contemplados pela API no MVP.

### 4.8. Auditoria

**Endpoint** — GET /api/v1/auditoria

**Descrição** — Consultar os registros de auditoria das operações realizadas no sistema.

**Acesso** — ADMINISTRADOR.

**Parâmetros de consulta opcionais**

- **usuarioId** — Filtrar pelo usuário responsável.
- **unidadeId** — Filtrar pela unidade.
- **entidade** — Filtrar pela entidade relacionada à operação.
- **entidadeId** — Filtrar pelo identificador da entidade.
- **acao** — Filtrar pelo tipo de operação realizada.

**Exemplo de requisição**

GET /api/v1/auditoria?entidade=PEDIDO&entidadeId=1

**Resposta — HTTP 200**

```json
[
    {
        "id": 1,
        "usuarioId": 1,
        "unidadeId": 1,
        "acao": "CRIACAO_PEDIDO",
        "entidade": "PEDIDO",
        "entidadeId": 1,
        "dataHora": "2026-12-16T23:00:00Z",
        "detalhes": "Pedido #1 criado no canal APP com valor total de R$ 35,00.",
        "origem": "USUARIO"
    }
]
```

**Códigos de retorno**

- **200 (OK)** — Registros de auditoria consultados com sucesso.
- **401 (Unauthorized)** — Autenticação ausente ou inválida.
- **403 (Forbidden)** — Usuário sem permissão para consultar a auditoria.
- **422 (Unprocessable Entity)** — Parâmetros de consulta inválidos.

**Regras de negócio**

- Somente usuários com perfil ADMINISTRADOR poderão consultar os registros de auditoria.
- O administrador poderá consultar registros de todas as unidades.
- Os filtros informados simultaneamente deverão ser aplicados em conjunto.
- Os registros deverão ser apresentados do mais recente para o mais antigo.
- A identificação do responsável pela operação deverá ser obtida através da autenticação.
- Operações automáticas poderão possuir usuarioId igual a null.
- Operações sem vínculo com uma unidade poderão possuir unidadeId igual a null.
- A origem deverá identificar se a operação foi realizada por um USUARIO ou pelo SISTEMA.
- Os registros deverão ser gerados automaticamente pelo back-end.
- Não serão disponibilizados endpoints para edição ou exclusão dos registros.
- Senhas, hashes, tokens e informações sensíveis não deverão ser armazenados nos detalhes da auditoria.
- Caso não existam registros correspondentes aos filtros, deverá ser retornada uma lista vazia.

**Operações que deverão gerar registros de auditoria no MVP**

- Cadastro de cliente.
- Criação de pedido.
- Reserva de estoque.
- Aprovação de pagamento.
- Negação de pagamento.
- Baixa de estoque.
- Liberação de estoque reservado.
- Alteração de status do pedido.

## 5. Considerações finais

### 5.1. Dados ilustrativos

Os dados dos exemplos são fictícios. Os identificadores e horários podem mudar de uma execução para outra. Os preços dos exemplos de pedido correspondem à carga inicial de um banco novo.

### 5.2. Integridade das operações

A criação do pedido e a reserva dos itens ocorrem na mesma transação. O pagamento usa outra transação, que reúne a atualização do pedido, o registro do pagamento, a movimentação de estoque e a auditoria. Se uma etapa falhar, o banco desfaz as alterações daquela transação.

### 5.3. Simulação de pagamentos

A variável `RAIZES_MOCK_RESULTADO` controla o resultado no servidor. Os valores previstos são `APROVADO` e `NEGADO`. O cliente informa apenas o meio de pagamento. O servidor calcula o valor e trata uma resposta inesperada como falha do serviço.

### 5.4. Limitações do MVP

Não serão contempladas nesta versão:

- Integrações com instituições financeiras reais.
- Cancelamentos e estornos de pedidos.
- Novas tentativas de pagamento para pedidos negados.
- Expiração automática das reservas de estoque.
- Reposição e transferência manual de estoque.
- Paginação das consultas.
- Renovação automática de tokens.
- Cadastro e manutenção administrativa de funcionários, produtos e unidades.

Enquanto o pedido aguarda pagamento, a reserva continua ativa. O MVP não libera automaticamente o saldo de pedidos abandonados.

### 5.5. Documentação e validação

Com a API em execução, abra `/docs` para testar as rotas ou `/openapi.json` para consultar os esquemas. A [coleção Postman](raizes.postman_collection.json) e o [plano de testes](plano-de-testes.md) mostram como reproduzir os cenários.
