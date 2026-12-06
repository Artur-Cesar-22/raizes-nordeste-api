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
| RF02 | Permitir que o cliente faça pedidos informando a unidade, os produtos, as quantidades e o canal de origem obrigatório (APP, TOTEM, BALCAO, PICKUP ou WEB). O sistema identifica o cliente e o usuário responsável pelo registro, consulta os preços cadastrados, calcula o valor total e atribui o status inicial. O total é retornado após a criação do pedido. | Caso – Seção 2 e Roteiro |
| RF03 | Permitir que o cliente consulte o status dos seus pedidos, com filtro por `canalPedido` na listagem. | Caso – Seção 2 |
| RF04 | Permitir que o cliente acumule pontos no programa de fidelização somente após a aprovação do pagamento e desde que possua consentimento ativo. | Caso – Seção 4 e Roteiro |
| RF05 | Permitir que o cliente conceda e revogue o consentimento para utilização dos seus dados pessoais no programa de fidelização. | Caso – Seção 4 e complemento proposto |
| RF09 | Permitir que o cliente resgate pontos acumulados para obter benefícios, desde que possua consentimento ativo e saldo suficiente. | Caso – Seção 4 e Roteiro |
| RF10 | Permitir que o cliente cancele diretamente seus pedidos antes do início do preparo, com estorno caso já estejam pagos. Após o início do preparo e antes da entrega, deverá solicitar autorização ao gerente. Todas essas operações deverão ser registradas na auditoria. | Caso – Seção 3, Roteiro e decisão de modelagem |
| RF11 | Permitir que o cliente use promoções e descontos para os quais tenha direito. | Caso – Seções 2 e 4 e Roteiro |

Os requisitos desta seção descrevem o sistema como um todo. A seção 7 define o recorte do MVP e distingue as funcionalidades futuras das propostas ainda em estudo.

### 2.2. Cadastro e autenticação

| ID | Requisito funcional | Origem |
|---|---|---|
| RF07 | Permitir o cadastro de usuários com seus respectivos perfis de acesso, respeitando as permissões de cada perfil para criação de contas. | Roteiro |
| RF08 | Permitir que os usuários façam login com credenciais válidas, respeitando seus respectivos perfis e permissões de acesso. | Roteiro |

### 2.3. Sistema/Pagamento

| ID | Requisito funcional | Origem |
|---|---|---|
| RF06 | Solicitar o pagamento ao gateway externo simulado (mock), receber o resultado, registrar a resposta e atualizar o status do pedido. No MVP, o mock retorna aprovação ou negativa definitiva, com no máximo um pagamento por pedido. | Caso – Seção 5 e Roteiro |

### 2.4. Atendente

| ID | Requisito funcional | Origem |
|---|---|---|
| RF12 | Permitir que o atendente consulte o cardápio e a disponibilidade dos produtos da sua unidade. | Caso – Seção 2 |
| RF13 | Permitir que o atendente registre pedidos em nome do cliente na sua unidade, identificando o cliente, o atendente responsável pelo registro e BALCAO como canal de origem. | Caso – Seção 2 e Roteiro |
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
| RF29 | Permitir que o administrador consulte os registros de auditoria das operações sensíveis, incluindo pagamentos, alterações de status e estoque. Cancelamentos, descontos e ajustes manuais serão auditados quando essas funcionalidades forem implementadas. | Caso – Seção 3 e Roteiro |
| RF30 | Permitir que o administrador configure o catálogo de produtos, preços, períodos de disponibilidade sazonal, promoções e regras de fidelização da franquia. | Caso – Seções 2, 3 e 4 e decisão de modelagem |

---

### 2.8. Regras automáticas do sistema

| ID | Requisito funcional | Origem |
|---|---|---|
| RF31 | Reservar estoque por unidade ao criar um pedido, efetivar a baixa uma única vez quando o pagamento for aprovado e liberar a reserva quando houver negativa definitiva. A reserva deve impedir vendas acima do saldo disponível. A expiração automática será tratada como evolução. | Roteiro e decisões de modelagem |
| RF32 | Registrar automaticamente as operações sensíveis, identificando o usuário ou processo responsável, a unidade, a ação, a data e o horário. | Caso – Seções 3 e 4 e Roteiro |

---

## 3. Decisões de modelagem

| Decisão | Descrição e justificativa |
|---|---|
| DM01 – Canal PICKUP | Vou manter PICKUP no campo `canalPedido` para pedidos feitos pelo fluxo de retirada rápida, conforme o roteiro. Um pedido feito pelo aplicativo para retirada continua sendo APP. A modalidade de recebimento em campo separado fica como proposta futura. |
| DM02 – Canal WEB | Vou manter WEB porque está no roteiro, mesmo que o estudo de caso não cite esse canal diretamente. |
| DM03 – Gerente e administrador | Prefiro separar gerente e administrador. O gerente cuida apenas da sua unidade, enquanto o administrador tem acesso gerencial à rede. |
| DM04 – Sazonalidade | No MVP, o cardápio considera o produto ativo no catálogo, ativo na unidade e o saldo disponível. Os períodos de disponibilidade sazonal ficam para evolução. |
| DM05 – Consentimento revogado | Se o cliente retirar o consentimento, ele deixa de participar das operações de fidelidade que dependem dele, mas continua podendo fazer compras normalmente. |
| DM06 – Pagamento negado | Se o pagamento for negado definitivamente, o pedido fica como `PAGAMENTO_NEGADO`, o estoque reservado é liberado e a cozinha não inicia o preparo. Uma nova compra exige outro pedido. A aprovação ou negativa é registrada junto com a alteração de status, estoque e auditoria na mesma transação. |
| DM07 – Gateway indisponível | O mock do MVP simula somente aprovação e negativa definitiva, sem cobrança real. Um erro inesperado não equivale a uma negativa: não se deve baixar nem liberar a reserva por causa dele. Falhas de comunicação com resultado desconhecido, conciliação e retentativas com gateway real ficam para evolução. |
| DM08 – Cálculo dos preços | O valor do pedido é calculado pela API com os preços do catálogo e retornado após o registro. Não haverá endpoint de simulação de preço no MVP. Campos de preço, total ou outros campos desconhecidos nos modelos de entrada do pedido e dos itens serão rejeitados com HTTP 422, mesmo que o valor coincida com o catálogo. A configuração de validação e os testes ainda serão implementados. |
| DM09 – Padronização dos preços e produtos | A matriz define os produtos e preços, inicialmente iguais para toda a rede. O estoque vincula produto e unidade e possui o campo `ativoNaUnidade` (`ativo_na_unidade` no DER). No MVP, esses dados são inicializados por seed. A alteração do cardápio pelo gerente e a gestão do catálogo pela matriz ficam para evolução. |
| DM10 – Cadastro de funcionários | O cliente pode criar sua própria conta, sem escolher privilégios administrativos. Os funcionários e seus vínculos são inicializados por seed no MVP. Cadastro e gestão de funcionários pelo gerente e pelo administrador ficam para evolução. |
| DM11 – Código HTTP 422 | Vou usar HTTP 422 para dados inválidos enviados à API, seguindo o padrão do FastAPI. |
| DM12 – Cancelamentos | Evolução: o cliente poderá cancelar antes do início do preparo, com estorno se já estiver pago. Após o início do preparo e antes da entrega, precisará de autorização do gerente. O atendente poderá solicitar cancelamento. Essas operações serão auditadas. Os impactos no estoque após o preparo ainda precisam de definição. Não haverá cancelamento manual nem estorno no MVP. |
| DM13 – Atualização dos pedidos | A cozinha inicia e finaliza o preparo. O atendente confirma a entrega do pedido ao cliente. |
| DM14 – Multicanalidade | Todo pedido precisa ter um canal de origem registrado. Assim será possível consultar e filtrar as vendas por canal. |
| DM15 – Controle de estoque | Ao criar o pedido, a API valida e reserva o estoque. A quantidade disponível é a diferença entre quantidade total e reservada. Na aprovação, ambas diminuem pela quantidade comprada; na negativa, somente a reservada diminui. Se faltar estoque ou o produto estiver indisponível para venda, a criação é rejeitada com HTTP 409. A reserva é revalidada dentro da transação. As operações são auditadas com o pedido e as quantidades afetadas; entradas, saídas e ajustes manuais ficam para evolução. |
| DM16 – Expiração da reserva | Evolução: estudar a reserva por 10 minutos, com liberação somente após confirmar que não haverá aprovação tardia. O prazo ainda não está definido. No MVP, pedidos abandonados podem manter estoque reservado, pois não haverá expiração automática nem cancelamento manual. |
| DM17 – Concorrência | Se dois clientes tentarem comprar o último produto, só um pode conseguir reservar. A criação do pedido e a reserva devem acontecer juntas, em uma transação atômica no banco. A outra solicitação recebe HTTP 409. |
| DM18 – Idempotência | No MVP, há no máximo um registro de pagamento por pedido (restrição UNIQUE em `pagamento.pedido_id`). Antes de processar o resultado, o sistema verifica atomicamente se o pedido ainda está `AGUARDANDO_PAGAMENTO`. Status, estoque, pagamento e auditoria são gravados na mesma transação. Uma solicitação repetida após a conclusão recebe HTTP 409 sem nova baixa, liberação ou pagamento persistido. Isso é proteção básica contra duplicidade local, não garantia de idempotência de um gateway real. Chaves de idempotência, retentativas e conciliação ficam para evolução. |
| DM19 – Isolamento das unidades | A ideia é tratar cada unidade de forma independente quanto aos acessos. Os funcionários só consultam ou alteram dados da unidade autorizada, inclusive nas consultas ao banco feitas pela API. A matriz tem acesso gerencial à rede. Não é preciso assumir que todas as unidades têm CNPJs diferentes. |

---

## 4. Critério de aceite — RF02

**Requisito avaliado:** realização de pedidos.

### CA01 – Criação de pedido com sucesso

**Dado** que o cliente está identificado no sistema e os produtos estão disponíveis na unidade selecionada;

**Quando** o cliente realizar um pedido informando a unidade, os produtos, as quantidades e um canal de origem válido;

**Então** o sistema deverá consultar os preços cadastrados, calcular o valor total, registrar o pedido com um identificador único, armazenar o canal de origem, reservar o estoque na mesma transação, atribuir o status AGUARDANDO_PAGAMENTO e retornar HTTP 201 com identificador, canal, status e valor total. O cliente e o responsável pelo registro também deverão ser armazenados.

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

**Quando** o cliente enviar campos de preço ou valor total não previstos no contrato, mesmo que coincidam com os valores cadastrados;

**Então** o sistema deverá rejeitar a solicitação com HTTP 422, sem registrar o pedido. Em solicitações válidas, o cálculo será feito exclusivamente com os preços cadastrados no Back-end.

---

### CA07 – Compra simultânea do último item

**Dado** que há somente um item disponível na unidade;

**Quando** dois clientes tentarem reservar esse item ao mesmo tempo;

**Então** somente um pedido válido deverá ser criado (HTTP 201), enquanto o outro receberá HTTP 409. O estoque disponível não poderá ficar negativo.

---

## 5. Pontos pendentes de definição

| ID | Ponto pendente | Definição necessária |
|---|---|---|
| PD01 | Status dos pedidos | Definido para o MVP na matriz da seção 7.3. Cancelamento e expiração ficam para evolução. |
| PD02 | Cancelamentos | Evolução: regras iniciais em DM12; detalhar estorno, falhas e impactos no estoque após o preparo. |
| PD03 | Acúmulo de pontos | Definir a quantidade de pontos gerados por compra, critérios de cálculo e validade. |
| PD04 | Resgate de pontos | Definir valores mínimos, benefícios disponíveis e regras de utilização. |
| PD05 | Revogação do consentimento | Definir o tratamento dos pontos e dados existentes após a revogação. |
| PD06 | Retentativas de pagamento | Evolução: definir chaves de idempotência, consultas e resolução de transações com resultado desconhecido. |
| PD07 | Reserva de estoque | Evolução: validar o prazo proposto de 10 minutos e o mecanismo de expiração. Reserva transacional sem expiração faz parte do MVP. |
| PD08 | Disponibilidade sazonal | Definir como serão cadastrados os períodos de disponibilidade dos produtos. |
| PD09 | Promoções e descontos | Definir critérios de elegibilidade, validade e possibilidade de acumular benefícios. |
| PD10 | Perfis e permissões | Matriz básica proposta na seção 7.4; detalhar os contratos e validar permissões nos testes. |
| PD11 | Modalidade de recebimento | Definir os valores e o contrato do atributo de modalidade de recebimento; proposta para evolução posterior, sem retirar PICKUP do enum obrigatório. |
| PD12 | Região das unidades | Definir a classificação regional que será utilizada nos relatórios consolidados e no DER. |
| PD13 | Priorização do MVP | Recorte revisado na seção 7; validar na entrega o que foi realmente implementado. |
| PD14 | Auditoria | Estrutura básica no DER e escopo na seção 7.4; retenção e relatórios avançados ficam para evolução. |
| PD15 | Padronização dos erros | Definir o contrato de respostas de erro da API, incluindo o formato JSON de erro. Produto inexistente retornará HTTP 404. |

---

## 6. Requisitos não funcionais

| ID | Categoria | Requisito | Como verificar | Origem |
|---|---|---|---|---|
| RNF01 | Segurança | Armazenar senhas com hash próprio para senhas, como Argon2id ou bcrypt, sem expor a senha ou o hash nas respostas. | Verificar o banco e as respostas da API. | Roteiro |
| RNF02 | Autenticação | Utilizar token com validade definida para autenticar usuários. | Testar token válido, ausente, inválido e expirado. | Roteiro |
| RNF03 | Autorização | Restringir as operações por perfil, unidade e titularidade dos dados. | Testar acesso sem permissão e entre unidades diferentes. | Roteiro e Caso – Seções 3 e 4 |
| RNF04 | Privacidade | No MVP, coletar apenas dados necessários, restringir acesso e documentar finalidades. Consentimento específico da fidelização, retenção e anonimização serão detalhados em evolução, quando aplicáveis. | Revisar dados coletados, respostas, permissões e política documentada. | Caso – Seção 4 e Roteiro |
| RNF05 | Desempenho | Proposta: 95% das consultas simples devem responder em até 2 segundos em um cenário de teste definido e registrado. | Medir o percentil 95; documentar ambiente, volume de dados e carga. | Caso – Seção 6 e Roteiro; meta proposta |
| RNF06 | Disponibilidade | No MVP, manter os dados persistidos após reiniciar a API e evitar registros parciais em falhas locais. Recuperação avançada e indisponibilidade do gateway real ficam para evolução. | Reiniciar a API, consultar registros e testar falha de transação. | Caso – Seções 5 e 6 e Roteiro |
| RNF07 | Escalabilidade | Permitir o cadastro de novas unidades sem alterações no código das regras de negócio e manter a separação das responsabilidades da aplicação. | Verificar arquitetura e cadastrar nova unidade de teste, inclusive por seed no MVP. | Caso – Seções 3 e 6 |
| RNF08 | Auditoria | Registrar operações sensíveis, restringir a consulta aos autorizados e não gravar senhas, tokens ou dados de pagamento sensíveis nos logs. | Consultar registros gerados em testes e verificar permissões. | Caso – Seções 3 e 4 e Roteiro |
| RNF09 | Confiabilidade | Garantir consistência do estoque em operações simultâneas e impedir baixa, liberação e registro de pagamento duplicados no MVP. Idempotência de integração e conciliação ficam para evolução. | Testar concorrência, negativa, rollback e repetição após conclusão. | Caso – Seções 5 e 6 e Roteiro |
| RNF10 | Documentação | Disponibilizar Swagger/OpenAPI coerente com os endpoints implementados, exemplos, códigos HTTP e formato de erro consistente. | Comparar os contratos com as respostas reais. | Roteiro |

## 7. Priorização e escopo do MVP

Para a primeira versão, a proposta é seguir o Fluxo A do roteiro: pedido, pagamento simulado e atualização de status. Prefiro ter esse processo funcionando do início ao fim antes de partir para funções administrativas mais completas. Na revisão do escopo, mantive estoque transacional, permissões e auditoria básica para evitar inconsistências nas vendas e manter o histórico das operações.

**MVP:** funcionalidade prevista para implementação nesta entrega, limitada ao recorte indicado. **Evolução:** funcionalidade reconhecida no escopo do sistema, mas fora desta entrega. **Proposta:** possibilidade ainda em estudo, sem compromisso de implementação nesta entrega. A tabela é um planejamento, não uma lista de funções já prontas. Os requisitos gerais da seção 2 permanecem documentados.

| ID | Escopo | Recorte planejado |
|---|---|---|
| RF01 | MVP | Consulta de cardápio por unidade com produto ativo globalmente e na unidade, e saldo disponível; sazonalidade fica para evolução. |
| RF02 | MVP | Criação de pedido com canal, preços calculados e validação de estoque. |
| RF03 | MVP | Consulta dos próprios pedidos, status e filtro por canal. |
| RF04 | Proposta | Acúmulo de pontos como proposta. |
| RF05 | Proposta | Gestão do consentimento para fidelização como proposta vinculada ao programa; proteção de dados do MVP permanece obrigatória. |
| RF06 | MVP | Pagamento mock aprovado ou negado; um pagamento por pedido. Conciliação e retentativas ficam para evolução. |
| RF07 | MVP | Cadastro de cliente; perfis internos iniciais por seed, sem permitir autoatribuição de privilégios. |
| RF08 | MVP | Login por token e verificação de permissões. |
| RF09 | Proposta | Resgate de pontos como proposta. |
| RF10 | Evolução | Cancelamento direto, solicitação de cancelamento e estorno de pagamento ficam para uma versão futura.|
| RF11 | Proposta | Promoções como proposta. |
| RF12 | MVP | Cardápio e disponibilidade da unidade do atendente. |
| RF13 | MVP | Registro pelo atendente na sua unidade, com cliente e responsável identificados e canal BALCAO. |
| RF14 | MVP | Consulta e filtro de pedidos da unidade. |
| RF15 | Evolução | Solicitação manual de cancelamento como evolução. |
| RF16 | MVP | Confirmação de entrega de pedido pronto. |
| RF17 | MVP | Consulta de pedidos aprovados da unidade. |
| RF18 | MVP | Consulta de itens e quantidades. |
| RF19 | MVP | Iniciar preparo de pedido aprovado. |
| RF20 | MVP | Finalizar preparo. |
| RF21 | Evolução | Gestão de funcionários; perfis internos de teste por seed. |
| RF22 | Evolução | Alteração do cardápio pelo gerente; disponibilidade inicial por unidade por seed. |
| RF23 | MVP | Somente consulta de estoque da própria unidade; entradas, saídas e ajustes manuais ficam para evolução. |
| RF24 | Evolução | Indicadores locais como evolução. |
| RF25 | Evolução | Autorização manual de cancelamentos e descontos como evolução. |
| RF26 | Evolução | Gestão de unidades; unidades iniciais por seed. |
| RF27 | Evolução | Gestão administrativa de perfis; vínculos iniciais por seed. |
| RF28 | Evolução | Relatórios consolidados como evolução. |
| RF29 | MVP | Consulta restrita de auditoria básica; relatórios avançados ficam para evolução. |
| RF30 | Evolução | Gestão de catálogo e preços como evolução (dados iniciais por seed); promoções e fidelização ficam como propostas. |
| RF31 | MVP | Reserva, baixa e liberação por negativa, com transações e controle de concorrência. Expiração automática fica para evolução. |
| RF32 | MVP | Geração automática de auditoria básica. |

### 7.1. Fluxo do pedido no MVP

1. Cliente ou atendente autenticado consulta o cardápio e envia o pedido com unidade, produtos, quantidades e canal obrigatório.
2. A API valida dados e permissões, verifica disponibilidade, calcula o total e registra o pedido e a reserva na mesma transação, revalidando o saldo. Retorna HTTP 201 com identificador, canal, status `AGUARDANDO_PAGAMENTO` e valor total.
3. O cliente ou atendente autorizado solicita o pagamento. O mock retorna aprovação ou negativa definitiva.
4. Se aprovado, o sistema grava o pagamento, atualiza o status para `PAGAMENTO_APROVADO`, diminui o estoque total e reservado e registra a auditoria, em uma única transação.
5. Se negado, o sistema grava o pagamento, atualiza o status para `PAGAMENTO_NEGADO`, libera a reserva e registra a auditoria, em uma única transação. Uma nova compra exige outro pedido.
6. Somente no caminho aprovado, a cozinha atualiza para `EM_PREPARO` e depois `PRONTO`.
7. O atendente confirma a entrega e o status passa para `ENTREGUE`.

O diagrama de sequência representa a criação e o pagamento. O preparo e a entrega são detalhados na matriz de transições abaixo.

### 7.2. Limites da primeira versão

Pretendo desenvolver uma API que rode localmente, salve os dados no banco, tenha login e permissões, retorne erros em um padrão JSON e possa ser testada pelo Swagger e pela coleção de requisições. Não vou desenvolver telas do aplicativo, totem ou web nesta versão, nem integrar pagamentos reais. Vou registrar o canal de cada pedido na API.

Não haverá simulação prévia de preço por endpoint, expiração automática de reserva, cancelamento manual, estorno, conciliação, retentativas avançadas nem chave de idempotência de integração. Pedidos abandonados poderão manter saldo reservado; essa é uma limitação do MVP, que não é destinado ao uso em produção. Dados de unidades, produtos, estoques e funcionários serão inicializados por seed (dados de teste).

A meta de desempenho do RNF05 e a escalabilidade em produção permanecem como propostas de avaliação. Segurança, privacidade básica, persistência, consistência do estoque, auditoria e documentação continuam no MVP. O que realmente for feito e testado será informado na entrega.

### 7.3. Matriz de transições de status (PD01)

| Estado atual | Próximo estado | Responsável | Efeito |
|---|---|---|---|
| Pedido inexistente | AGUARDANDO_PAGAMENTO | Cliente ou atendente autorizado | Criar pedido e reservar estoque. |
| AGUARDANDO_PAGAMENTO | PAGAMENTO_APROVADO | Sistema, após aprovação do mock | Registrar pagamento, baixar estoque total e reservado e auditar. |
| AGUARDANDO_PAGAMENTO | PAGAMENTO_NEGADO | Sistema, após negativa definitiva do mock | Registrar pagamento, liberar reserva e auditar. |
| PAGAMENTO_APROVADO | EM_PREPARO | Cozinheiro da unidade | Iniciar preparo e auditar. |
| EM_PREPARO | PRONTO | Cozinheiro da unidade | Finalizar preparo e auditar. |
| PRONTO | ENTREGUE | Atendente da unidade | Confirmar entrega e auditar. |

`PAGAMENTO_NEGADO` e `ENTREGUE` são estados finais no MVP. Não é permitido pular etapas nem alterar status livremente. Uma transição inválida retorna HTTP 409; sem autenticação válida, HTTP 401; sem permissão, HTTP 403. A alteração deve verificar o estado anterior dentro da transação, evitando que uma solicitação concorrente aplique a mesma operação duas vezes. Os status de pagamento persistidos são `APROVADO` e `NEGADO`.

### 7.4. Acessos e auditoria básica

| Perfil | Operações previstas no MVP |
|---|---|
| CLIENTE | Cadastro próprio, login, cardápio por unidade, criação, consulta e pagamento dos próprios pedidos. |
| ATENDENTE | Login, cardápio da sua unidade, registro e pagamento de pedidos em nome do cliente, consulta dos pedidos da unidade e confirmação de entrega. |
| COZINHEIRO | Login, consulta de pedidos da sua unidade com pagamento aprovado (incluindo pedidos em preparo), consulta dos itens e atualização de preparo. |
| GERENTE | Login e consulta do estoque da própria unidade. |
| ADMINISTRADOR | Login e consulta de auditoria da rede. |

O campo `clienteId` identifica o comprador e `registradoPorId` identifica quem cadastrou o pedido (no DER, `cliente_id` e `registrado_por_id`). O perfil vem da conta autenticada, e não de um valor escolhido pelo usuário na requisição. O campo `canalPedido` é obrigatório na API (`canal_pedido` no banco) e aceita APP, TOTEM, BALCAO, PICKUP e WEB. O atendente usa BALCAO; a consulta de pedidos deve permitir filtro por canal, respeitando o acesso autorizado.

A auditoria básica registra criação de pedido e reserva, resultado do pagamento, baixa ou liberação do estoque e mudanças de status. Cada registro identifica ação, entidade, identificador, data/hora, unidade quando aplicável, usuário quando identificado, origem e detalhes. Para operações de estoque vinculadas a pedidos, os detalhes indicam o pedido, produto, quantidade e alteração realizada. A geração automática ocorre junto com a operação registrada; não devem ser gravados senhas, tokens ou dados sensíveis de pagamento. Não haverá tabela separada de movimentações manuais no MVP.

## 8. Referências e registro da revisão

- Projeto Multidisciplinar — Orientações e Estudo de Caso, Rede Raízes do Nordeste, 2026, seções 2 a 6.
- Projeto Multidisciplinar — Trilha Back-end, 2026, seções de análise e requisitos, API, segurança, entrega técnica e plano de testes.

Usei o ChatGPT como apoio para organizar, redigir e revisar este levantamento, com base no roteiro e nas decisões que fui discutindo durante o estudo. A separação das unidades, a devolução do estoque em caso de pedido não pago e a necessidade de verificar o pagamento anterior foram pontos que levantei nas atividades. O detalhamento técnico e a revisão das prioridades tiveram apoio da IA. Nesta revisão, utilizei a IA também para alinhar os requisitos e o UC01 aos diagramas revisados e organizar a matriz de status e o escopo reduzido. O prazo de 10 minutos e a conciliação ficam como estudos futuros. A rejeição de campos extras e as proteções transacionais ainda precisam ser implementadas e testadas. Por enquanto, este arquivo descreve o que está planejado, não o que já foi implementado ou testado.
