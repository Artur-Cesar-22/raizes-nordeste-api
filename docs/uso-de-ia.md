# Uso de IA no projeto

## Por que utilizei IA?

Durante o desenvolvimento do projeto Raízes do Nordeste, utilizei o Claude e o ChatGPT para estudar os conceitos e me orientar nas etapas. A ideia é usar essas ferramentas para tirar dúvidas, entendendo melhor os conceitos do projeto e recebendo sugestões também.

## Registro de utilização

### 02/12/2026

**Claude**

- Configuração do ambiente, dúvidas sobre Git e início dos requisitos.
- Aproveitei as explicações e os comandos sugeridos. Fiz a configuração do ambiente, criei o laboratório, testei a API pelo Swagger e criei o repositório do projeto.

**ChatGPT**

- Análise do estudo de caso e ajuda na elaboração dos requisitos.
- Aproveitei sugestões de requisitos, atores, regras de negócio, critérios de aceite e organização do documento. Também discuti algumas situações, como a diferença entre um pagamento negado e uma falha no gateway. Ainda estou revisando os requisitos.
- Revisão dos requisitos e do registro de uso de IA.
- A ferramenta apontou alguns pontos que faltavam nos requisitos e ajudou na redação deste arquivo. Também conferiu o histórico dos commits que enviei.

### 05/12/2026

**ChatGPT**

- Exercícios e orientações sobre casos de uso e relacionamentos UML.
- Realizei exercícios de associação, include, extend e generalização e construí o diagrama no Draw.io.

### 06/12/2026

**ChatGPT**

- Revisão do diagrama e dos requisitos do projeto.
- Corrigi conexões, cores e relacionamentos. Revisei as regras de cancelamento e decidi deixar os cancelamentos manuais e estornos fora do MVP. Também realizei exercícios sobre as operações automáticas do sistema.
- Descrição textual do UC01.
- Fiz exercícios sobre atores, pré e pós-condições, fluxo, exceções e regras de negócio.
- Complementação do diagrama de classes e revisão visual.
- Montei a estrutura de classes e conexões no Draw.io e Enviei prints para receber feedback.
- Orientações para o DER e o diagrama de sequência. reaproveitei o diagrama de classes para o DER e construí o diagrama de sequência no Draw.io. Enviei prints para revisão das conexões, transações e bloco ALT.

### 07/12/2026

**ChatGPT**

- Estudo da arquitetura em camadas e ajuda na configuração do ambiente virtual, dependências e banco de dados. Também realizei exercícios sobre os conceitos estudados.

### 09/12/2026

**ChatGPT**

- Ajuda na construção do seed e validação das dependências. Também foram realizados os testes com pytest.

### 09/12/2026 - 16/12/2026

**ChatGPT**

- Realizei as propostas dos contratos da API com ajuda do ChatGPT, considerando os requisitos e as decisões anteriores do projeto.
- Fiz a alteração de algumas propostas com base nas dicas técnicas e solicitei alterações na organização e formatação do documento.

### 17/12/2026 - 18/12/2026

**ChatGPT e Antigravity**

- Pedi ajuda para entender como montar o MVP a partir dos modelos e do seed que eu já tinha no projeto. O ChatGPT gerou uma versão de referência e o Antigravity gerou e ajustou partes do código e dos testes.
- Rodei a API no meu computador, conferi as rotas no Swagger e fiz os testes pelo Postman. Uma das coisas que quis conferir foi se, ao negar o pagamento de um pedido, o sistema liberava só os produtos daquele pedido. Comparei o estoque antes e depois e vi que a reserva do outro pedido continuou lá.

### 19/12/2026

**ChatGPT e Antigravity**

- Usei o Antigravity para integrar os arquivos ao meu repositório. Conferi as dependências e rodei novamente o pytest. Os 41 testes passaram.
- Pedi ajuda ao ChatGPT para identificar possíveis erros no código e conferir se o que estava nos documentos batia com o funcionamento da API. Percebi, por exemplo, que faltava ligar o atendente ao pagamento no diagrama de casos de uso. Fiz esse ajuste no Draw.io e corrigi a ordem da reserva de estoque no diagrama de sequência.
- Atualizei a descrição do UC01 e acrescentei o código 503 nos contratos da API. Também pedi ao ChatGPT que revisasse a redação e a formatação dos documentos, inclusive deste registro.

## Observações

Estou utilizando a IA como apoio durante o projeto, tanto para elaborar materiais quanto para entender melhor o que estou desenvolvendo.

Conforme for avançando no projeto, vou atualizar este arquivo com as demais utilizações da IA, o que aproveitei e os testes que realizei.

## Orientação da tutoria

No dia 02/12/2026, entrei em contato com a tutoria para tirar dúvidas sobre o uso da IA durante o desenvolvimento do projeto.

No dia 03/12/2026, recebi a confirmação de que posso utilizar essas ferramentas para receber feedback sobre os requisitos e diagramas que elaborei.

A professora também orientou que eu avaliasse as sugestões antes de aplicar qualquer alteração, mantendo a coerência entre os requisitos, diagramas e código, além de registrar o uso da IA durante o desenvolvimento.