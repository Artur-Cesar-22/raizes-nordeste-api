# Descrição dos casos de uso — Raízes do Nordeste

## UC01 — Realizar pedido

### Atores

Cliente e Atendente.

### Requisitos relacionados

RF02, RF08, RF13, RF31 e RF32.

### Objetivo

Permitir que o cliente ou atendente realize um pedido no sistema, selecionando os produtos e suas respectivas quantidades. Após a confirmação e o registro do pedido, seu status será AGUARDANDO_PAGAMENTO.

### Pré-condições

- O usuário deve estar autenticado no sistema.
- O usuário deve possuir permissão para realizar pedidos.
- O cliente e a unidade devem ser identificados antes do registro do pedido.
- O atendente deve estar vinculado à unidade em que realiza o pedido.

### Pós-condições

- O pedido será registrado no banco de dados com um identificador único.
- O valor total será calculado pelo sistema.
- O canal de origem, o cliente e o responsável pelo registro serão armazenados.
- O estoque dos produtos será reservado.
- O status do pedido será AGUARDANDO_PAGAMENTO.
- A API retornará HTTP 201 com identificador, canal, status e valor total do pedido.
- A criação do pedido e a reserva serão registradas na auditoria.

### Fluxo principal

1. O usuário seleciona a unidade, os produtos e as quantidades e envia o pedido confirmado com o canal de origem obrigatório.
2. A API valida a autenticação, as permissões, os dados e o canal de origem.
3. A API consulta a disponibilidade dos produtos na unidade.
4. A API calcula o valor total com os preços cadastrados no catálogo.
5. Em uma única transação, a API revalida o estoque, registra o pedido com status AGUARDANDO_PAGAMENTO, reserva as quantidades solicitadas e registra a auditoria.
6. A API retorna HTTP 201 com o identificador, o canal, o status e o valor total do pedido.

### Fluxos alternativos

**FA01 — Pedido realizado pelo atendente**

O atendente informa o cliente e realiza o pedido na sua unidade autorizada, com canal BALCAO. A API registra o identificador do cliente e o do atendente autenticado como responsável pelo registro. Quando o cliente realiza seu próprio pedido, os dois identificadores são iguais.

**FA02 — Alteração dos produtos ou quantidades**

Antes de enviar o pedido, o usuário pode alterar os produtos e suas quantidades. A API valida e calcula o total com os dados enviados na criação. Não haverá endpoint de simulação prévia de preço no MVP.

### Exceções

| Situação | Retorno da API |
|---|---|
| Usuário não autenticado | HTTP 401 |
| Usuário sem permissão | HTTP 403 |
| Produto ou unidade inexistente | HTTP 404 |
| Produto indisponível na unidade | HTTP 409 |
| Estoque insuficiente | HTTP 409 |
| Canal de origem não informado | HTTP 422 |
| Canal de origem inválido | HTTP 422 |
| Campos extras, incluindo preço ou valor total | HTTP 422 |
| Quantidade inválida | HTTP 422 |
| Erro interno inesperado | HTTP 500 |

Caso ocorra uma falha durante a transação de criação do pedido, o sistema não deverá deixar pedidos ou reservas de estoque parcialmente registrados.

### Regras de negócio

- Os preços dos produtos são definidos pela matriz.
- O valor total do pedido deve ser calculado pela API.
- O canal de origem é obrigatório, podendo ser APP, TOTEM, BALCAO, PICKUP ou WEB.
- O atendente só pode registrar pedidos na sua unidade autorizada, utilizando o canal BALCAO.
- Não será permitido registrar pedidos sem estoque suficiente.
- O estoque deverá ser reservado no momento da criação do pedido.
- A criação do pedido e a reserva do estoque deverão ocorrer na mesma transação.
- Caso dois clientes tentem comprar o último produto disponível, apenas um deverá conseguir realizar o pedido.
- Todo pedido deverá ser criado com o status AGUARDANDO_PAGAMENTO.
- O usuário não poderá enviar campos de preço ou valor total, mesmo que coincidam com o catálogo.
- O estoque disponível é a diferença entre a quantidade total e a reservada.
- O produto deve estar ativo no catálogo e na unidade.

### Observações

A baixa definitiva do estoque acontecerá somente após a aprovação do pagamento. Na negativa definitiva, a reserva será liberada. Cada pedido terá no máximo um registro de pagamento. A expiração automática, a conciliação e as retentativas avançadas ficam para evolução; pedidos abandonados poderão manter estoque reservado no MVP.

As funcionalidades de utilização de promoções, resgate de pontos e cancelamento manual estão previstas no diagrama de casos de uso, mas não serão implementadas no MVP.

O pagamento e o preparo do pedido serão tratados separadamente, conforme a matriz de transições do documento de requisitos. O diagrama de sequência representa os fluxos de criação e pagamento; a auditoria da criação integra a mesma transação, embora não tenha uma mensagem própria no desenho.
