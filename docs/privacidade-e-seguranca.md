# Privacidade e segurança da API

A API usa contas de teste e simula o pagamento. Este documento indica quais dados ficam no banco, quem pode consultá-los e quais controles ainda dependem de implementação.

---

## 1. Dados pessoais e finalidades

A tabela relaciona os dados do projeto às finalidades previstas e às hipóteses de tratamento consideradas no estudo. Uma implantação real exige avaliar as condições de cada operação.

| Dado coletado | Entidade / Tabela | Finalidade | Base legal prevista (LGPD) | Implementado no MVP? |
|---|---|---|---|---|
| Nome completo | `usuario.nome` | Identificar o cliente ou colaborador no pedido e atendimento | Execução de contrato ou procedimentos preliminares (art. 7º, V) | Sim |
| E-mail (normalizado em minúsculas) | `usuario.email` | Identificador único de login e vínculo com pedidos | Execução de contrato (art. 7º, V) | Sim |
| Hash da senha (`Argon2id`) | `usuario.senha_hash` | Autenticação segura sem armazenar senha em texto plano | Execução de contrato e segurança do tratamento (art. 7º, V e art. 46) | Sim |
| Perfil e unidade vinculada | `usuario.perfil`, `usuario.unidade_id` | Controle de acesso baseado em papel (RBAC) e isolamento por loja | Legítimo interesse / controle interno de segurança (art. 7º, IX e art. 46) | Sim |
| Histórico de pedidos, itens e meio de pagamento | `pedido`, `item_pedido`, `pagamento` | Execução da compra, controle de estoque e rastreabilidade operacional | Execução de contrato e cumprimento de obrigação legal/regulatória (art. 7º, II e V) | Sim |
| Registros de auditoria | `registro_auditoria` | Rastreabilidade de operações críticas (pedidos, estoque, pagamentos e status) | Legítimo interesse / prevenção a fraudes e segurança (art. 7º, IX e art. 46) | Sim |
| Consentimento do programa de fidelização | *(evolução)* | Acúmulo e resgate de pontos promocionais | Consentimento expresso e revogável do titular (art. 7º, I e art. 8º) | **Não (proposta futura — RF04, RF05, RF09)** |

O pagamento simulado registra o meio de pagamento, o valor e o resultado. A API não solicita número de cartão, CVV, dados bancários, CPF, endereço residencial ou telefone.

---

## 2. Controles de segurança implementados no MVP

- **Senhas (RNF01)** — O banco guarda o hash Argon2id. As respostas da API e os registros de auditoria não incluem a senha nem o hash.
- **Autenticação (RNF02)** — O token JWT usa HS256 e vale por 60 minutos. A API verifica se `RAIZES_JWT_SECRET` tem pelo menos 32 caracteres ao iniciar.
- **Permissões por perfil e unidade (RNF03 e DM19)**
  - Perfil e unidade são recarregados do banco de dados a cada requisição autenticada.
  - `CLIENTE` acessa apenas seus próprios pedidos e nunca pode escolher perfil ou unidade no cadastro público.
  - `ATENDENTE`, `COZINHEIRO` e `GERENTE` ficam restritos à sua própria unidade (`unidade_id`).
  - `ATENDENTE` só registra pedidos no canal `BALCAO` (`RF13`). `COZINHEIRO` só visualiza pedidos `PAGAMENTO_APROVADO`, `EM_PREPARO` e `PRONTO` da sua unidade (`RF17`).
  - `ADMINISTRADOR` tem acesso exclusivo à consulta de auditoria (`GET /api/v1/auditoria`).
- **Respostas de erro**
  - Falhas de login retornam mensagem genérica (`"E-mail ou senha inválidos."`) sem indicar se o e-mail existe.
  - Erros de validação HTTP 422 removem `input` e `ctx` da resposta, evitando devolver senhas ou campos sensíveis no corpo de erro.
  - Em caso de erro interno, a resposta HTTP 500 omite os detalhes da exceção.
  - Payloads de entrada utilizam `extra="forbid"`, impedindo manipulação de preços (`valorTotal`, `precoUnitario`), privilégios (`perfil`) ou resultados de pagamento (`status`, `valor`).
- **Auditoria (RNF08 e RF32)** — A API registra o cadastro de clientes, a criação do pedido, a reserva, o resultado do pagamento, a baixa ou liberação de estoque e as mudanças de status. Só o administrador consulta a trilha pela API. Não há rotas para editar ou excluir esses registros.

A trilha registra operações que alteram dados. A aplicação ainda não registra individualmente cada leitura de dados pessoais ou da própria auditoria.

---

## 3. Medidas previstas para uma versão futura

A participação no programa de fidelidade é opcional na proposta do projeto. O MVP permite comprar sem aderir ao programa.

- **Consentimento** — A proposta é registrar a concessão e a revogação com data, hora e versão dos termos. A revogação encerra as operações de fidelidade que dependem do consentimento. O tratamento dos pontos já acumulados continua em aberto.
- **Retenção** — O MVP não executa expurgo automático. Ainda é preciso definir prazos para os pedidos e a auditoria, além dos critérios de exclusão ou anonimização.
- **Solicitações dos titulares** — Os fluxos de retificação, portabilidade e anonimização ainda não foram implementados.
- **Operação em produção** — Entre as medidas previstas estão HTTPS, controle das origens autorizadas, limite de requisições, gestão de chaves, renovação e revogação de tokens e avaliação de um banco como PostgreSQL.
