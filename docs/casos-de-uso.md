# Descrição dos casos de uso — Raízes do Nordeste

## UC01 — Realizar pedido

### Atores

Cliente e Atendente.

### Requisitos relacionados

RF02, RF08, RF13, RF31 e RF32.

### Objetivo

O cliente ou o atendente confirma a compra. A API calcula o total, reserva os produtos da unidade e cria o pedido com o status `AGUARDANDO_PAGAMENTO`.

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

1. O usuário escolhe a unidade, os produtos e as quantidades. Ao confirmar o pedido, informa o canal de origem.
2. A API valida a autenticação, as permissões e os dados enviados.
3. A API inicia uma transação e consulta a disponibilidade dos produtos na unidade.
4. Para cada item, a API confere o saldo e reserva a quantidade solicitada.
5. A API calcula o valor total com os preços do catálogo.
6. A API registra o pedido com o status `AGUARDANDO_PAGAMENTO`, grava os itens e registra a criação e as reservas na auditoria.
7. A API confirma a transação e retorna HTTP 201 com o identificador, o canal, o status e o valor total do pedido.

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

Se faltar um produto depois que outro item já tiver sido reservado, a API desfaz a transação inteira. Nenhum item desse pedido fica reservado.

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

O pagamento é uma operação separada. A aprovação reduz o saldo total e a reserva. A negativa libera apenas a reserva do pedido. Se o gateway falhar, o pedido continua em `AGUARDANDO_PAGAMENTO` e mantém a reserva. Cada pedido admite no máximo um pagamento registrado.

O MVP não inclui expiração automática da reserva, nova tentativa após negativa, conciliação, promoções, resgate de pontos ou cancelamento manual. Um pedido abandonado pode continuar com estoque reservado.

O [diagrama de sequência](diagramas/diagrama-de-sequencia.png) mostra a criação e o pagamento. A gravação da auditoria faz parte da transação de criação. As etapas de preparo e entrega estão na seção 7.3 dos [requisitos](requisitos.md).
