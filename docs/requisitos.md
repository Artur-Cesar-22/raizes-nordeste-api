# Levantamento de Requisitos — Raízes do Nordeste (Back-end)

## 1. Atores, canais e módulos

### 1.1. Atores humanos

| Ator | Função no sistema |
|---|---|
| Cliente | Consulta o cardápio, realiza pedidos, acompanha o status e utiliza o programa de fidelização. |
| Atendente | Registra pedidos no balcão, auxilia os clientes, solicita cancelamentos e confirma entregas. |
| Cozinheiro | Consulta pedidos aprovados, prepara os alimentos e atualiza o status dos pedidos. |
| Gerente da unidade | Gerencia estoque, cardápio local, funcionários, vendas e operações da sua unidade. |
| Administrador da matriz | Gerencia unidades, catálogo de produtos, preços, indicadores, relatórios e auditorias da rede. |

### 1.2. Ator externo

| Ator | Função no sistema | Origem |
|---|---|---|
| Gateway de pagamento | Processa pagamentos e retorna o resultado da transação ao sistema principal. | Caso – Seção 5 e Roteiro |

**Justificativa:** o gateway de pagamento é considerado um ator externo porque o processamento dos pagamentos ocorre em um serviço independente. O sistema principal apenas solicita o pagamento, recebe o resultado, registra as informações e atualiza o status do pedido. No projeto, essa integração será simulada por meio de um mock.

### 1.3. Canais de atendimento

| Canal | Identificador | Função | Origem |
|---|---|---|---|
| Aplicativo | APP | Realização de pedidos pelo aplicativo oficial. | Caso – Seção 2 |
| Totem | TOTEM | Realização de pedidos por autoatendimento. | Caso – Seção 2 |
| Balcão | BALCAO | Realização de pedidos com auxílio do atendente. | Caso – Seção 2 |
| Retirada rápida | PICKUP | Realização de pedidos em um fluxo específico de retirada rápida. | Caso – Seção 2 e Roteiro |
| Plataforma web | WEB | Realização de pedidos pela plataforma web. | Roteiro |

Os canais não são considerados atores, pois representam os meios pelos quais os usuários interagem com o sistema.

### 1.4. Módulos internos

| Módulo | Função |
|---|---|
| Estoque | Controla a disponibilidade, as entradas, as saídas e as reservas dos produtos em cada unidade. |
| Financeiro | Registra informações financeiras, resultados dos pagamentos e disponibiliza relatórios. |

Os módulos internos não são considerados atores, pois fazem parte do próprio sistema.

### 1.5. Hipótese sobre os perfis de acesso

Embora o roteiro apresente o ator Gerente/Administrador de forma agrupada, optou-se pela separação em dois perfis distintos.

O gerente terá acesso restrito à unidade em que atua, enquanto o administrador terá acesso às informações gerenciais de toda a rede, respeitando as restrições de segurança e privacidade dos dados pessoais.

---

## 2. Requisitos funcionais

### 2.1. Cliente

| ID | Requisito funcional | Origem |
|---|---|---|
| RF01 | O sistema deve permitir que o cliente consulte o cardápio e os produtos disponíveis na unidade selecionada. | Caso – Seção 2 |
| RF02 | O sistema deve permitir que o cliente realize pedidos informando a unidade, os produtos, as quantidades e o canal de origem obrigatório (APP, TOTEM, BALCAO, PICKUP ou WEB). O sistema deverá identificar o cliente, consultar os preços cadastrados, calcular o valor total e atribuir o status inicial ao pedido. | Caso – Seção 2 e Roteiro |
| RF03 | O sistema deve permitir que o cliente consulte o status dos seus pedidos. | Caso – Seção 2 |
| RF04 | O sistema deve permitir que o cliente acumule pontos no programa de fidelização somente após a aprovação do pagamento e desde que possua consentimento ativo. | Caso – Seção 4 e Roteiro |
| RF05 | O sistema deve permitir que o cliente conceda e revogue o consentimento para utilização dos seus dados pessoais no programa de fidelização. | Caso – Seção 4 e complemento proposto |
| RF09 | O sistema deve permitir que o cliente resgate pontos acumulados para obter benefícios, desde que possua consentimento ativo e saldo suficiente. | Caso – Seção 4 e Roteiro |
| RF10 | O sistema deve permitir que o cliente solicite o cancelamento de seus pedidos, respeitando as regras de cancelamento. A operação deverá ser registrada para fins de auditoria. | Caso – Seção 3, Roteiro e decisão de modelagem |
| RF11 | O sistema deve permitir que o cliente utilize promoções e descontos para os quais esteja elegível. | Caso – Seções 2 e 4 e Roteiro |

**Prioridades provisórias:** o RF09 possui prioridade média, enquanto o RF11 possui prioridade baixa, podendo permanecer documentado como proposta na primeira versão do sistema.

### 2.2. Cadastro e autenticação

| ID | Requisito funcional | Origem |
|---|---|---|
| RF07 | O sistema deve permitir o cadastro de usuários com seus respectivos perfis de acesso, respeitando as permissões de cada perfil para criação de contas. | Roteiro |
| RF08 | O sistema deve permitir que os usuários realizem sua autenticação utilizando credenciais válidas, respeitando seus respectivos perfis e permissões de acesso. | Roteiro |

### 2.3. Sistema/Pagamento

| ID | Requisito funcional | Origem |
|---|---|---|
| RF06 | O sistema deve solicitar o pagamento ao gateway externo simulado (mock), receber o resultado da transação, registrar a resposta e atualizar o status do pedido. | Caso – Seção 5 e Roteiro |

### 2.4. Atendente

| ID | Requisito funcional | Origem |
|---|---|---|
| RF12 | O sistema deve permitir que o atendente consulte o cardápio e a disponibilidade dos produtos da sua unidade. | Caso – Seção 2 |
| RF13 | O sistema deve permitir que o atendente registre pedidos em nome do cliente, identificando BALCAO como canal de origem. | Caso – Seção 2 e Roteiro |
| RF14 | O sistema deve permitir que o atendente consulte os pedidos da sua unidade e seus respectivos status. | Caso – Seções 2 e 3 |
| RF15 | O sistema deve permitir que o atendente solicite o cancelamento de pedidos, respeitando suas permissões. | Caso – Seção 3 e Roteiro |
| RF16 | O sistema deve permitir que o atendente confirme a entrega de pedidos prontos ao cliente. | Roteiro |

### 2.5. Cozinha

| ID | Requisito funcional | Origem |
|---|---|---|
| RF17 | O sistema deve permitir que o cozinheiro consulte os pedidos com pagamento aprovado da sua unidade. | Caso – Seções 3 e 5 e Roteiro |
| RF18 | O sistema deve permitir que o cozinheiro consulte os produtos e as quantidades de cada pedido. | Roteiro |
| RF19 | O sistema deve permitir que o cozinheiro altere o status do pedido aprovado para EM_PREPARO. | Decisão de modelagem |
| RF20 | O sistema deve permitir que o cozinheiro atualize o status do pedido para PRONTO após concluir seu preparo. | Roteiro |

### 2.6. Gerente da unidade

| ID | Requisito funcional | Origem |
|---|---|---|
| RF21 | O sistema deve permitir que o gerente cadastre, edite e desative usuários com perfil de atendente ou cozinheiro exclusivamente da sua unidade. | Caso – Seção 3 e decisão de modelagem |
| RF22 | O sistema deve permitir que o gerente ative ou desative produtos do catálogo da franquia no cardápio da sua unidade. | Caso – Seção 2 e decisão de modelagem |
| RF23 | O sistema deve permitir que o gerente consulte o estoque e registre entradas, saídas e ajustes. | Caso – Seção 3 e Roteiro |
| RF24 | O sistema deve permitir que o gerente consulte vendas, metas e indicadores de desempenho da sua unidade. | Caso – Seção 3 |
| RF25 | O sistema deve permitir que o gerente autorize cancelamentos e descontos dentro das regras estabelecidas pela franquia. | Caso – Seção 3 e decisão de modelagem |

### 2.7. Administrador da matriz

| ID | Requisito funcional | Origem |
|---|---|---|
| RF26 | O sistema deve permitir que o administrador cadastre, edite e gerencie as unidades da franquia. | Roteiro |
| RF27 | O sistema deve permitir que o administrador cadastre gerentes, vincule-os às unidades e gerencie os acessos dos funcionários da rede. | Roteiro e decisão de modelagem |
| RF28 | O sistema deve permitir que o administrador consulte relatórios de vendas, resultados financeiros e produtos mais consumidos, utilizando filtros por unidade, região e período. | Caso – Seção 3 |
| RF29 | O sistema deve permitir que o administrador consulte os registros de auditoria referentes a cancelamentos, descontos e ajustes. | Caso – Seção 3 |
| RF30 | O sistema deve permitir que o administrador configure o catálogo de produtos, preços, períodos de disponibilidade sazonal, promoções e regras de fidelização da franquia. | Caso – Seções 2, 3 e 4 e decisão de modelagem |

---

## 3. Decisões de modelagem

| Decisão | Descrição e justificativa |
|---|---|
| DM01 – Canal PICKUP | Será mantido no campo `canalPedido`, conforme o roteiro, para pedidos originados em um fluxo específico de retirada rápida. Pedidos realizados pelo aplicativo para retirada continuarão identificados como APP, utilizando um atributo separado para a modalidade de recebimento. |
| DM02 – Canal WEB | Será mantido conforme exigência do roteiro, embora não esteja explicitamente mencionado no estudo de caso. |
| DM03 – Gerente e administrador | Serão considerados perfis distintos, pois o gerente possui acesso restrito à sua unidade, enquanto o administrador possui abrangência sobre toda a rede. |
| DM04 – Sazonalidade | A disponibilidade sazonal será tratada como regra de negócio vinculada ao RF01, considerando a unidade, o estoque e o período de disponibilidade do produto. |
| DM05 – Consentimento revogado | Após a revogação, o cliente deixará de participar das operações de fidelização que dependem do consentimento, sem perder o acesso às funcionalidades básicas de compra. |
| DM06 – Pagamento negado | O sistema registrará a negativa, atribuirá ao pedido o status PAGAMENTO_NEGADO e não permitirá o início do preparo. |
| DM07 – Gateway indisponível | O sistema registrará a falha e manterá o pedido no status AGUARDANDO_PAGAMENTO. Antes de realizar uma nova cobrança, deverá verificar o resultado da transação anterior, evitando duplicidade por meio de mecanismos de idempotência. |
| DM08 – Cálculo dos preços | O Back-end será responsável por consultar os preços cadastrados e calcular o valor total dos pedidos. Os valores enviados pelo cliente não serão considerados como fonte confiável, evitando manipulações na API. |
| DM09 – Padronização dos preços e produtos | A matriz será responsável pelo cadastro dos produtos e pela definição dos preços, inicialmente padronizados para toda a rede. O gerente poderá ativar ou desativar produtos em sua unidade, mas não poderá criar produtos ou alterar preços de forma independente. |
| DM10 – Cadastro de funcionários | O cliente poderá realizar seu próprio cadastro. O gerente poderá cadastrar atendentes e cozinheiros da sua unidade, enquanto o administrador poderá cadastrar gerentes e administrar os acessos da rede. |
| DM11 – Código HTTP 422 | Será utilizado o código HTTP 422 para erros de validação dos dados enviados à API, seguindo o comportamento padrão do FastAPI. |
| DM12 – Cancelamentos | Clientes e atendentes poderão solicitar cancelamentos, enquanto o gerente será responsável por autorizá-los conforme as regras de negócio. Todas as operações deverão ser auditadas. |
| DM13 – Atualização dos pedidos | O cozinheiro será responsável por iniciar e finalizar o preparo. O atendente será responsável por confirmar a entrega ao cliente. |
| DM14 – Multicanalidade | O canal de origem será registrado obrigatoriamente no pedido, permitindo consultas, filtros e rastreabilidade das operações. |
| DM15 – Controle de estoque | O sistema deverá validar e reservar o estoque durante a criação do pedido, efetivando a baixa após a aprovação do pagamento. Em caso de estoque insuficiente, deverá impedir a criação do pedido e retornar HTTP 409. |

---

## 4. Critério de aceite — RF02

**Requisito avaliado:** realização de pedidos.

### CA01 – Criação de pedido com sucesso

**Dado** que o cliente está identificado no sistema e os produtos estão disponíveis na unidade selecionada;

**Quando** o cliente realizar um pedido informando a unidade, os produtos, as quantidades e um canal de origem válido;

**Então** o sistema deverá consultar os preços cadastrados, calcular o valor total, registrar o pedido com um identificador único, armazenar o canal de origem e atribuir o status AGUARDANDO_PAGAMENTO.

### CA02 – Pedido sem canal de origem

**Dado** que o cliente está realizando um pedido;

**Quando** a solicitação for enviada sem o preenchimento do campo `canalPedido`;

**Então** o sistema deverá rejeitar a solicitação, retornar o código HTTP 422 com uma mensagem de erro padronizada e não registrar o pedido.

### CA03 – Pedido com canal de origem inválido

**Dado** que o cliente está realizando um pedido;

**Quando** a solicitação for enviada com um canal de origem diferente dos valores permitidos;

**Então** o sistema deverá rejeitar a solicitação, retornar o código HTTP 422 e não registrar o pedido.

### CA04 – Pedido com estoque insuficiente

**Dado** que o cliente selecionou um produto cuja quantidade disponível em estoque é inferior à quantidade solicitada;

**Quando** o cliente tentar realizar o pedido;

**Então** o sistema deverá rejeitar a solicitação, retornar o código HTTP 409 com uma mensagem informando a insuficiência de estoque e não registrar o pedido.

### CA05 – Pedido com produto inexistente

**Dado** que o cliente está realizando um pedido;

**Quando** a solicitação apresentar um identificador de produto inexistente;

**Então** o sistema deverá rejeitar a solicitação, apresentar uma mensagem de erro padronizada e não registrar o pedido.

### CA06 – Tentativa de manipulação do preço

**Dado** que um produto possui um preço definido no catálogo da franquia;

**Quando** o cliente tentar enviar um valor diferente daquele cadastrado;

**Então** o sistema não deverá utilizar o preço informado pelo cliente, garantindo que o cálculo do pedido seja realizado exclusivamente com os valores cadastrados no Back-end.

---

## 5. Pontos pendentes de definição

| ID | Ponto pendente | Definição necessária |
|---|---|---|
| PD01 | Status dos pedidos | Definir todos os status possíveis e suas respectivas transições. |
| PD02 | Cancelamentos | Definir em quais etapas o pedido poderá ser cancelado, quem poderá autorizar e quais serão os impactos financeiros e de estoque. |
| PD03 | Acúmulo de pontos | Definir a quantidade de pontos gerados por compra, critérios de cálculo e validade. |
| PD04 | Resgate de pontos | Definir valores mínimos, benefícios disponíveis e regras de utilização. |
| PD05 | Revogação do consentimento | Definir o tratamento dos pontos e dados existentes após a revogação. |
| PD06 | Retentativas de pagamento | Definir os limites de tentativas, intervalos, tratamento de falhas e mecanismos de idempotência. |
| PD07 | Reserva de estoque | Definir o prazo máximo de reserva, critérios de liberação e tratamento de pedidos não pagos. |
| PD08 | Disponibilidade sazonal | Definir como serão cadastrados os períodos de disponibilidade dos produtos. |
| PD09 | Promoções e descontos | Definir critérios de elegibilidade, validade e possibilidade de acumular benefícios. |
| PD10 | Perfis e permissões | Validar a matriz de acesso e estabelecer as restrições definitivas de cada perfil. |
| PD11 | Modalidade de recebimento | Definir se o atributo separado para retirada será implementado no MVP ou permanecerá como proposta. |
| PD12 | Região das unidades | Definir a classificação regional que será utilizada nos relatórios consolidados e no DER. |
| PD13 | Priorização do MVP | Classificar os requisitos conforme sua importância e definir quais serão implementados e quais permanecerão documentados. |
| PD14 | Auditoria | Definir a estrutura dos registros, operações monitoradas, permissões de consulta e período de retenção. |
| PD15 | Padronização dos erros | Definir o contrato de respostas de erro da API, incluindo o código HTTP aplicável ao cenário de produto inexistente. |

---

**Observação de consolidação:** foram mantidos os cinco títulos solicitados e os requisitos RF01 a RF30, com suas versões mais recentes. Os requisitos RF31 (controle automático de estoque), RF32 (geração automática de auditoria) e RNF01 a RNF10, elaborados na etapa posterior, não foram incluídos nesta consolidação por estarem fora do recorte solicitado. Todas as decisões representam o planejamento do projeto, não funcionalidades já implementadas ou testadas.
