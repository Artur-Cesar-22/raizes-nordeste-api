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

Considerei o gateway um ator externo porque o pagamento é processado fora do nosso sistema. A API só solicita o pagamento, recebe e registra o resultado e atualiza o pedido. Vou usar um mock para simular esse serviço, sem realizar cobranças reais.

### 1.3. Canais de atendimento

| Canal | Identificador | Função | Origem |
|---|---|---|---|
| Aplicativo | APP | Realização de pedidos pelo aplicativo oficial. | Caso – Seção 2 |
| Totem | TOTEM | Realização de pedidos por autoatendimento. | Caso – Seção 2 |
| Balcão | BALCAO | Realização de pedidos com auxílio do atendente. | Caso – Seção 2 |
| Retirada rápida | PICKUP | Realização de pedidos em um fluxo específico de retirada rápida. | Caso – Seção 2 e Roteiro |
| Plataforma web | WEB | Realização de pedidos pela plataforma web. | Roteiro |

Separei os canais dos atores porque são formas de acessar o sistema, e não pessoas ou serviços que atuam nele.

### 1.4. Módulos internos

| Módulo | Função |
|---|---|
| Estoque | Controla a disponibilidade, as entradas, as saídas e as reservas dos produtos em cada unidade. |
| Financeiro | Registra informações financeiras, resultados dos pagamentos e disponibiliza relatórios. |

Estoque e financeiro fazem parte do próprio sistema. Por isso, não entram como atores externos.

### 1.5. Hipótese sobre os perfis de acesso

No roteiro, gerente e administrador aparecem juntos, mas prefiro separar esses dois perfis. Cada gerente deve cuidar da sua própria unidade, evitando que tenha acesso a informações de outras lojas sem necessidade. O administrador terá uma visão geral da rede, respeitando as regras de privacidade.

---

## 2. Requisitos funcionais

### 2.1. Cliente

| ID | Requisito funcional | Origem |
|---|---|---|
| RF01 | Permitir que o cliente consulte o cardápio e os produtos disponíveis na unidade selecionada. | Caso – Seção 2 |
| RF02 | Permitir que o cliente faça pedidos informando a unidade, os produtos, as quantidades e o canal de origem obrigatório (APP, TOTEM, BALCAO, PICKUP ou WEB). O sistema deverá identificar o cliente, consultar os preços cadastrados, calcular o valor total e atribuir o status inicial ao pedido. | Caso – Seção 2 e Roteiro |
| RF03 | Permitir que o cliente consulte o status dos seus pedidos, com filtro por `canalPedido` na listagem. | Caso – Seção 2 |
| RF04 | Permitir que o cliente acumule pontos no programa de fidelização somente após a aprovação do pagamento e desde que possua consentimento ativo. | Caso – Seção 4 e Roteiro |
| RF05 | Permitir que o cliente conceda e revogue o consentimento para utilização dos seus dados pessoais no programa de fidelização. | Caso – Seção 4 e complemento proposto |
| RF09 | Permitir que o cliente resgate pontos acumulados para obter benefícios, desde que possua consentimento ativo e saldo suficiente. | Caso – Seção 4 e Roteiro |
| RF10 | Permitir que o cliente cancele diretamente seus pedidos antes do início do preparo, com estorno caso já estejam pagos. Após o início do preparo e antes da entrega, deverá solicitar autorização ao gerente. Todas essas operações deverão ser registradas na auditoria. | Caso – Seção 3, Roteiro e decisão de modelagem |
| RF11 | Permitir que o cliente use promoções e descontos para os quais tenha direito. | Caso – Seções 2 e 4 e Roteiro |

Na seção 7, separei o que pretendo implementar primeiro do que ficará para depois.

### 2.2. Cadastro e autenticação

| ID | Requisito funcional | Origem |
|---|---|---|
| RF07 | Permitir o cadastro de usuários com seus respectivos perfis de acesso, respeitando as permissões de cada perfil para criação de contas. | Roteiro |
| RF08 | Permitir que os usuários façam login com credenciais válidas, respeitando seus respectivos perfis e permissões de acesso. | Roteiro |

### 2.3. Sistema/Pagamento

| ID | Requisito funcional | Origem |
|---|---|---|
| RF06 | Solicitar o pagamento ao gateway externo simulado (mock), receber o resultado da transação, registrar a resposta e atualizar o status do pedido. | Caso – Seção 5 e Roteiro |

### 2.4. Atendente

| ID | Requisito funcional | Origem |
|---|---|---|
| RF12 | Permitir que o atendente consulte o cardápio e a disponibilidade dos produtos da sua unidade. | Caso – Seção 2 |
| RF13 | Permitir que o atendente registre pedidos em nome do cliente, identificando BALCAO como canal de origem. | Caso – Seção 2 e Roteiro |
| RF14 | Permitir que o atendente consulte os pedidos da sua unidade e seus respectivos status. | Caso – Seções 2 e 3 |
| RF15 | Permitir que o atendente solicite o cancelamento de pedidos, respeitando suas permissões. | Caso – Seção 3 e Roteiro |
| RF16 | Permitir que o atendente confirme a entrega de pedidos prontos ao cliente. | Roteiro |

### 2.5. Cozinha

| ID | Requisito funcional | Origem |
|---|---|---|
| RF17 | Permitir que o cozinheiro consulte os pedidos com pagamento aprovado da sua unidade. | Caso – Seções 3 e 5 e Roteiro |
| RF18 | Permitir que o cozinheiro consulte os produtos e as quantidades de cada pedido. | Roteiro |
| RF19 | Permitir que o cozinheiro altere o status do pedido aprovado para EM_PREPARO. | Decisão de modelagem |
| RF20 | Permitir que o cozinheiro atualize o status do pedido para PRONTO após concluir seu preparo. | Roteiro |

### 2.6. Gerente da unidade

| ID | Requisito funcional | Origem |
|---|---|---|
| RF21 | Permitir que o gerente cadastre, edite e desative usuários com perfil de atendente ou cozinheiro exclusivamente da sua unidade. | Caso – Seção 3 e decisão de modelagem |
| RF22 | Permitir que o gerente ative ou desative produtos do catálogo da franquia no cardápio da sua unidade. | Caso – Seção 2 e decisão de modelagem |
| RF23 | Permitir que o gerente consulte o estoque e registre entradas, saídas e ajustes. | Caso – Seção 3 e Roteiro |
| RF24 | Permitir que o gerente consulte vendas, metas e indicadores de desempenho da sua unidade. | Caso – Seção 3 |
| RF25 | Permitir que o gerente autorize cancelamentos e descontos dentro das regras estabelecidas pela franquia. | Caso – Seção 3 e decisão de modelagem |

### 2.7. Administrador da matriz

| ID | Requisito funcional | Origem |
|---|---|---|
| RF26 | Permitir que o administrador cadastre, edite e gerencie as unidades da franquia. | Roteiro |
| RF27 | Permitir que o administrador cadastre gerentes, vincule-os às unidades e gerencie os acessos dos funcionários da rede. | Roteiro e decisão de modelagem |
| RF28 | Permitir que o administrador consulte relatórios de vendas, resultados financeiros e produtos mais consumidos, utilizando filtros por unidade, região e período. | Caso – Seção 3 |
| RF29 | Permitir que o administrador consulte os registros de auditoria referentes a cancelamentos, descontos e ajustes. | Caso – Seção 3 |
| RF30 | Permitir que o administrador configure o catálogo de produtos, preços, períodos de disponibilidade sazonal, promoções e regras de fidelização da franquia. | Caso – Seções 2, 3 e 4 e decisão de modelagem |

---

### 2.8. Regras automáticas do sistema

| ID | Requisito funcional | Origem |
|---|---|---|
| RF31 | Reservar estoque por unidade ao criar um pedido, efetivar a baixa uma única vez quando o pagamento for aprovado e liberar a reserva quando houver negativa definitiva ou expiração sem pagamento. A reserva deve impedir vendas acima do saldo disponível. | Roteiro e decisões de modelagem |
| RF32 | Registrar automaticamente as operações sensíveis, identificando o usuário ou processo responsável, a unidade, a ação, a data e o horário. | Caso – Seções 3 e 4 e Roteiro |

---

## 3. Decisões de modelagem

| Decisão | Descrição e justificativa |
|---|---|
| DM01 – Canal PICKUP | Vou manter PICKUP no campo `canalPedido` para pedidos feitos pelo fluxo de retirada rápida, conforme o roteiro. Um pedido feito pelo aplicativo para retirada continua sendo APP. A modalidade de recebimento fica em um campo separado. |
| DM02 – Canal WEB | Vou manter WEB porque está no roteiro, mesmo que o estudo de caso não cite esse canal diretamente. |
| DM03 – Gerente e administrador | Prefiro separar gerente e administrador. O gerente cuida apenas da sua unidade, enquanto o administrador tem acesso gerencial à rede. |
| DM04 – Sazonalidade | A disponibilidade de produtos sazonais depende da unidade, do estoque e do período do ano em que podem ser vendidos. Essa regra faz parte do RF01. |
| DM05 – Consentimento revogado | Se o cliente retirar o consentimento, ele deixa de participar das operações de fidelidade que dependem dele, mas continua podendo fazer compras normalmente. |
| DM06 – Pagamento negado | Se o pagamento for negado definitivamente, o pedido fica como `PAGAMENTO_NEGADO`, o estoque reservado é liberado e a cozinha não inicia o preparo. Para simplificar o MVP, a proposta é que uma nova compra gere outro pedido após a confirmação da negativa. |
| DM07 – Gateway indisponível | Uma falha de comunicação não significa que o pagamento foi negado. O sistema registra a falha e mantém o pedido como `AGUARDANDO_PAGAMENTO`. Antes de cobrar novamente, precisa consultar o resultado anterior e evitar cobranças duplicadas usando idempotência. |
| DM08 – Cálculo dos preços | O valor do pedido deve ser calculado pela API com os preços do catálogo. A proposta é não aceitar campos de preço ou total enviados pelo cliente, rejeitando campos extras com HTTP 422. Isso evita que alguém altere o valor da compra. |
| DM09 – Padronização dos preços e produtos | A matriz cadastra os produtos e define os preços, inicialmente iguais para toda a rede. O gerente pode ativar ou desativar produtos na sua unidade, mas não pode cadastrar novos produtos nem mudar seus preços sozinho. |
| DM10 – Cadastro de funcionários | O cliente pode criar sua própria conta. O gerente cadastra atendentes e cozinheiros da sua unidade. O administrador cadastra gerentes e administra os acessos da rede. |
| DM11 – Código HTTP 422 | Vou usar HTTP 422 para dados inválidos enviados à API, seguindo o padrão do FastAPI. |
| DM12 – Cancelamentos | Decidi permitir que o cliente cancele seu pedido antes do início do preparo. Se o pedido já estiver pago, será necessário estornar o pagamento e devolver os produtos ao estoque. Após o início do preparo, o cancelamento precisará da autorização do gerente. O atendente poderá solicitar cancelamentos, respeitando suas permissões. Todas essas operações deverão ser registradas na auditoria. |
| DM13 – Atualização dos pedidos | A cozinha inicia e finaliza o preparo. O atendente confirma a entrega do pedido ao cliente. |
| DM14 – Multicanalidade | Todo pedido precisa ter um canal de origem registrado. Assim será possível consultar e filtrar as vendas por canal. |
| DM15 – Controle de estoque | Ao criar o pedido, a API valida e reserva o estoque. A baixa definitiva acontece após a aprovação do pagamento. Se não houver estoque suficiente, o pedido não será criado e a API retorna HTTP 409. |
| DM16 – Expiração da reserva | A sugestão inicial é reservar o produto por 10 minutos. Se o cliente não pagar, o produto deve voltar a ficar disponível, mas só depois de confirmar que a tentativa não poderá mais ser aprovada. Se o resultado for desconhecido, o pedido continua pendente de conciliação. |
| DM17 – Concorrência | Se dois clientes tentarem comprar o último produto, só um pode conseguir reservar. A criação do pedido e a reserva devem acontecer juntas, em uma transação atômica no banco. A outra solicitação recebe HTTP 409. |
| DM18 – Idempotência | Cada tentativa de pagamento terá um identificador único. Se a mesma tentativa for repetida, não pode gerar outra cobrança nem outra baixa de estoque. Em caso de falha de comunicação, é preciso consultar o resultado anterior. |
| DM19 – Isolamento das unidades | A ideia é tratar cada unidade de forma independente quanto aos acessos. Os funcionários só consultam ou alteram dados da unidade autorizada, inclusive nas consultas ao banco feitas pela API. A matriz tem acesso gerencial à rede. Não é preciso assumir que todas as unidades têm CNPJs diferentes. |

---

## 4. Critério de aceite — RF02

**Requisito avaliado:** realização de pedidos.

### CA01 – Criação de pedido com sucesso

**Dado** que o cliente está identificado no sistema e os produtos estão disponíveis na unidade selecionada;

**Quando** o cliente realizar um pedido informando a unidade, os produtos, as quantidades e um canal de origem válido;

**Então** o sistema deverá consultar os preços cadastrados, calcular o valor total, registrar o pedido com um identificador único, armazenar o canal de origem, reservar o estoque na mesma transação, atribuir o status AGUARDANDO_PAGAMENTO e retornar HTTP 201.

### CA02 – Pedido sem canal de origem

**Dado** que o cliente está fazendo um pedido;

**Quando** o pedido for enviado sem o campo `canalPedido`;

**Então** a API retorna HTTP 422 com uma mensagem de erro padronizada e não registra o pedido.

### CA03 – Pedido com canal de origem inválido

**Dado** que o cliente está fazendo um pedido;

**Quando** o pedido for enviado com um canal que não está na lista de valores permitidos;

**Então** a API retorna HTTP 422 com erro padronizado e não registra o pedido.

### CA04 – Pedido com estoque insuficiente

**Dado** que o cliente selecionou um produto cuja quantidade disponível em estoque é inferior à quantidade solicitada;

**Quando** o cliente tentar realizar o pedido;

**Então** o sistema deverá rejeitar a solicitação, retornar o código HTTP 409 com uma mensagem informando a insuficiência de estoque e não registrar o pedido.

### CA05 – Pedido com produto inexistente

**Dado** que o cliente está fazendo um pedido;

**Quando** o pedido tiver o ID de um produto que não existe;

**Então** a API retorna HTTP 404 com erro padronizado e não registra o pedido.

### CA06 – Tentativa de manipulação do preço

**Dado** que um produto possui um preço definido no catálogo da franquia;

**Quando** o cliente tentar enviar um valor diferente daquele cadastrado;

**Então** o sistema deverá rejeitar o campo de preço ou valor total com HTTP 422, sem registrar o pedido. Em solicitações válidas, o cálculo será feito exclusivamente com os preços cadastrados no Back-end.

---

### CA07 – Compra simultânea do último item

**Dado** que há somente um item disponível na unidade;

**Quando** dois clientes tentarem reservar esse item ao mesmo tempo;

**Então** somente um pedido válido deverá ser criado (HTTP 201), enquanto o outro receberá HTTP 409. O estoque disponível não poderá ficar negativo.

---

## 5. Pontos pendentes de definição

| ID | Ponto pendente | Definição necessária |
|---|---|---|
| PD01 | Status dos pedidos | Detalhar a matriz de transições a partir do fluxo inicial da seção 7. |
| PD02 | Cancelamentos | Definir em quais etapas o pedido poderá ser cancelado, quem poderá autorizar e quais serão os impactos financeiros e de estoque. |
| PD03 | Acúmulo de pontos | Definir a quantidade de pontos gerados por compra, critérios de cálculo e validade. |
| PD04 | Resgate de pontos | Definir valores mínimos, benefícios disponíveis e regras de utilização. |
| PD05 | Revogação do consentimento | Definir o tratamento dos pontos e dados existentes após a revogação. |
| PD06 | Retentativas de pagamento | Detalhar os intervalos de consulta, o contrato de idempotência e a resolução de transações com resultado desconhecido. |
| PD07 | Reserva de estoque | Validar o prazo proposto de 10 minutos e definir o mecanismo de expiração e conciliação. |
| PD08 | Disponibilidade sazonal | Definir como serão cadastrados os períodos de disponibilidade dos produtos. |
| PD09 | Promoções e descontos | Definir critérios de elegibilidade, validade e possibilidade de acumular benefícios. |
| PD10 | Perfis e permissões | Validar a matriz de acesso e estabelecer as restrições definitivas de cada perfil. |
| PD11 | Modalidade de recebimento | Definir os valores e o contrato do atributo de modalidade de recebimento; proposta para evolução posterior, sem retirar PICKUP do enum obrigatório. |
| PD12 | Região das unidades | Definir a classificação regional que será utilizada nos relatórios consolidados e no DER. |
| PD13 | Priorização do MVP | Proposta consolidada na seção 7; falta revisão final do aluno. |
| PD14 | Auditoria | Definir a estrutura dos registros, operações monitoradas, permissões de consulta e período de retenção. |
| PD15 | Padronização dos erros | Definir o contrato de respostas de erro da API, incluindo o formato JSON de erro. Produto inexistente retornará HTTP 404. |

---

## 6. Requisitos não funcionais

| ID | Categoria | Requisito | Como verificar | Origem |
|---|---|---|---|---|
| RNF01 | Segurança | Armazenar senhas com hash próprio para senhas, como Argon2id ou bcrypt, sem expor a senha ou o hash nas respostas. | Verificar o banco e as respostas da API. | Roteiro |
| RNF02 | Autenticação | Utilizar token com validade definida para autenticar usuários. | Testar token válido, ausente, inválido e expirado. | Roteiro |
| RNF03 | Autorização | Restringir as operações por perfil, unidade e titularidade dos dados. | Testar acesso sem permissão e entre unidades diferentes. | Roteiro e Caso – Seções 3 e 4 |
| RNF04 | Privacidade | Coletar apenas dados necessários, documentar finalidades e bases legais, restringir acesso a dados pessoais e prever registro e revogação do consentimento da fidelização, retenção e anonimização quando aplicável. | Revisar dados coletados, respostas, permissões e política documentada. | Caso – Seção 4 e Roteiro |
| RNF05 | Desempenho | Proposta: 95% das consultas simples devem responder em até 2 segundos em um cenário de teste definido e registrado. | Medir o percentil 95; documentar ambiente, volume de dados e carga. | Caso – Seção 6 e Roteiro; meta proposta |
| RNF06 | Disponibilidade | Manter os dados persistidos após reiniciar a API e prever recuperação após falhas, sem depender da disponibilidade contínua do gateway. | Reiniciar a API, consultar registros e simular falhas. | Caso – Seções 5 e 6 e Roteiro |
| RNF07 | Escalabilidade | Permitir o cadastro de novas unidades sem alterações no código das regras de negócio e manter a separação das responsabilidades da aplicação. | Verificar arquitetura e cadastrar nova unidade de teste, inclusive por seed no MVP. | Caso – Seções 3 e 6 |
| RNF08 | Auditoria | Registrar operações sensíveis, restringir a consulta aos autorizados e não gravar senhas, tokens ou dados de pagamento sensíveis nos logs. | Consultar registros gerados em testes e verificar permissões. | Caso – Seções 3 e 4 e Roteiro |
| RNF09 | Confiabilidade | Garantir consistência do estoque em operações simultâneas, tratar falhas de pagamento e evitar duplicidade de cobrança e baixa. | Testar concorrência, negativa, falha e repetição da mesma tentativa. | Caso – Seções 5 e 6 e Roteiro |
| RNF10 | Documentação | Disponibilizar Swagger/OpenAPI coerente com os endpoints implementados, exemplos, códigos HTTP e formato de erro consistente. | Comparar os contratos com as respostas reais. | Roteiro |

## 7. Priorização e escopo do MVP

Para a primeira versão, a proposta é seguir o Fluxo A do roteiro: pedido, pagamento simulado e atualização de status. Prefiro ter esse processo funcionando do início ao fim antes de partir para funções administrativas mais completas. Na revisão das prioridades, estoque, permissões e auditoria básica ficaram como prioridade alta para evitar problemas nas vendas e manter o histórico das operações.

Usei três prioridades: alta para o que entra no MVP, média para o que pode ser feito depois (inclusive as partes mais avançadas) e baixa para o que ficará como proposta. Esta tabela é um planejamento, não uma lista de funções já prontas.

| ID | Prioridade | Recorte planejado |
|---|---|---|
| RF01 | Alta | Consulta de cardápio por unidade; sazonalidade avançada fica para evolução. |
| RF02 | Alta | Criação de pedido com canal, preços calculados e validação de estoque. |
| RF03 | Alta | Consulta dos próprios pedidos, status e filtro por canal. |
| RF04 | Baixa | Acúmulo de pontos como proposta. |
| RF05 | Baixa | Gestão do consentimento para fidelização como proposta vinculada ao programa; proteção de dados do MVP permanece obrigatória. |
| RF06 | Alta | Pagamento mock aprovado, negado e falha de comunicação. |
| RF07 | Alta | Cadastro de cliente; perfis internos iniciais por seed, sem permitir autoatribuição de privilégios. |
| RF08 | Alta | Login por token e verificação de permissões. |
| RF09 | Baixa | Resgate de pontos como proposta. |
| RF10 | Média | Cancelamento direto, solicitação de cancelamento e estorno de pagamento ficam para uma versão futura.|
| RF11 | Baixa | Promoções como proposta. |
| RF12 | Alta | Cardápio e disponibilidade da unidade do atendente. |
| RF13 | Alta | Registro de pedido pelo atendente com canal BALCAO. |
| RF14 | Alta | Consulta e filtro de pedidos da unidade. |
| RF15 | Média | Solicitação manual de cancelamento como evolução. |
| RF16 | Alta | Confirmação de entrega de pedido pronto. |
| RF17 | Alta | Consulta de pedidos aprovados da unidade. |
| RF18 | Alta | Consulta de itens e quantidades. |
| RF19 | Alta | Iniciar preparo de pedido aprovado. |
| RF20 | Alta | Finalizar preparo. |
| RF21 | Média | Gestão de funcionários; perfis internos de teste por seed. |
| RF22 | Média | Gestão de cardápio; cardápio inicial por seed. |
| RF23 | Alta | Consulta e movimentação básica por unidade; ajustes avançados ficam para evolução. |
| RF24 | Média | Indicadores locais como evolução. |
| RF25 | Média | Autorização manual de cancelamentos e descontos como evolução. |
| RF26 | Média | Gestão de unidades; unidades iniciais por seed. |
| RF27 | Média | Gestão administrativa de perfis; vínculos iniciais por seed. |
| RF28 | Média | Relatórios consolidados como evolução. |
| RF29 | Alta | Consulta restrita de auditoria básica; relatórios avançados ficam para evolução. |
| RF30 | Média | Gestão de catálogo e preços como evolução (dados iniciais por seed); promoções e fidelização têm prioridade baixa. |
| RF31 | Alta | Reserva, baixa, liberação e controle de concorrência. |
| RF32 | Alta | Geração automática de auditoria básica. |

### 7.1. Fluxo inicial do pedido

1. Cliente ou atendente autenticado consulta o cardápio e cria o pedido em uma unidade.
2. O sistema valida os itens, calcula o total, registra o canal e reserva o estoque. Status inicial: `AGUARDANDO_PAGAMENTO`.
3. O pagamento mock aprovado muda o status para `PAGAMENTO_APROVADO` e efetiva a baixa uma única vez.
4. A cozinha atualiza para `EM_PREPARO` e depois `PRONTO`.
5. O atendente confirma a entrega e o status passa para `ENTREGUE`.
6. Se o pagamento for definitivamente negado, o status será `PAGAMENTO_NEGADO` e a reserva será liberada.
7. Se houver falha de comunicação, o pedido permanece `AGUARDANDO_PAGAMENTO` até a conciliação. Não se inicia outra cobrança enquanto o resultado anterior estiver desconhecido.
8. Se o prazo expirar sem pagamento e sem possibilidade de aprovação tardia, o pedido será marcado `CANCELADO` e o estoque liberado. O processo será auditado.

Os nomes dos status e o uso de seed (dados iniciais de teste) são sugestões para facilitar o desenvolvimento. Ainda falta definir todas as mudanças de status permitidas e quem pode realizá-las.

### 7.2. Limites da primeira versão

Pretendo desenvolver uma API que rode localmente, salve os dados no banco, tenha login e permissões, retorne erros em um padrão JSON e possa ser testada pelo Swagger e pela coleção de testes. Não vou desenvolver as telas do aplicativo, totem ou web nesta versão, nem integrar pagamentos reais. Vou registrar o canal de cada pedido na API.

Na primeira versão, o foco será segurança, privacidade básica, consistência dos dados, auditoria e documentação. Desempenho e disponibilidade em produção, escalabilidade com muitos acessos, regras completas de retenção e fidelidade ficam documentados para avaliação e melhorias futuras. Mesmo assim, quero tratar falhas no pagamento e manter os dados salvos quando a API for reiniciada. O que realmente foi feito e testado será informado na entrega.

## 8. Referências e registro da revisão

- Projeto Multidisciplinar — Orientações e Estudo de Caso, Rede Raízes do Nordeste, 2026, seções 2 a 6.
- Projeto Multidisciplinar — Trilha Back-end, 2026, seções de análise e requisitos, API, segurança, entrega técnica e plano de testes.

Usei o ChatGPT como apoio para organizar, redigir e revisar este levantamento, com base no roteiro e nas decisões que fui discutindo durante o estudo. A separação das unidades, a devolução do estoque em caso de pedido não pago e a necessidade de verificar o pagamento anterior foram pontos que levantei nas atividades. O detalhamento técnico e a revisão das prioridades tiveram apoio da IA. Ainda preciso revisar as sugestões, principalmente o prazo de 10 minutos, a rejeição de campos extras e o recorte detalhado do MVP. Por enquanto, este arquivo descreve o que está planejado, não o que já foi implementado ou testado.
