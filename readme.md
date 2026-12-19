# Raízes do Nordeste — API REST (MVP)

A API registra pedidos da rede Raízes do Nordeste, controla o estoque de cada unidade e acompanha o pedido até a entrega. O pagamento é simulado. É possível testar o fluxo completo pelo Swagger ou pelo Postman.

**Repositório público** — [https://github.com/Artur-Cesar-22/raizes-nordeste-api](https://github.com/Artur-Cesar-22/raizes-nordeste-api)

---

## 1. Arquitetura do projeto

A pasta `app` reúne o código da API. Em `docs` ficam os contratos, os diagramas e as evidências dos testes.

```text
raizes-nordeste-api/
├── app/
│   ├── main.py                         # Inicialização do FastAPI, lifespan e tratamento de erros
│   ├── api/
│   │   ├── dependencies.py             # Autenticação Bearer JWT e injeção do gateway mock
│   │   ├── routes.py                   # 11 endpoints REST sob /api/v1 com erros e exemplos OpenAPI
│   │   └── schemas.py                  # Schemas Pydantic (camelCase, extra=forbid, Decimal/UTC)
│   ├── application/
│   │   └── services.py                 # Regras de negócio, transações de estoque/pagamento e auditoria
│   ├── domain/
│   │   ├── enums.py                    # Perfis, canais, status, matriz de transições e regras RF17
│   │   └── exceptions.py               # Exceções de domínio desacopladas do HTTP
│   └── infrastructure/
│       ├── database.py                 # Engine SQLite, PRAGMAs (foreign_keys/busy_timeout) e BEGIN IMMEDIATE
│       ├── gateway.py                  # GatewayPagamentoMock (RAIZES_MOCK_RESULTADO)
│       ├── models.py                   # 8 modelos ORM SQLAlchemy com constraints
│       ├── security.py                 # Argon2id e JWT HS256 (expiração 60 min)
│       └── seed.py                     # Carga idempotente de unidades, produtos, usuários e estoques
├── docs/
│   ├── requisitos.md                   # Levantamento de requisitos, regras, CA01–CA07 e escopo MVP
│   ├── casos-de-uso.md                 # Descrição textual do UC01
│   ├── contratos-api.md                # Contratos completos dos 11 endpoints
│   ├── plano-de-testes.md              # Plano de testes formal (CT01–CT21) e evidências
│   ├── privacidade-e-seguranca.md      # Mapeamento LGPD, controles de segurança do MVP e evoluções
│   ├── relatorio-final-abnt.md         # Relatório acadêmico editável
│   ├── uso-de-ia.md                    # Registro das ferramentas e das atividades realizadas
│   ├── raizes.postman_collection.json  # Coleção Postman (36 requisições / 63 verificações, CT01–CT21)
│   ├── evidencias/                     # Capturas locais de execução (Pytest, Swagger, Postman e CT21)
│   └── diagramas/                      # Diagramas Draw.io originais e figuras PNG exportadas
├── tests/
│   ├── conftest.py                     # Fixtures com SQLite temporário totalmente isolado
│   ├── test_database.py                # 11 testes de integridade, constraints, Argon2 e rollback
│   └── test_api_mvp.py                 # 30 testes dos 11 endpoints, CA01–CA07, RF13, RF17, OpenAPI e concorrência
├── .env.example                        # Modelo de variáveis de ambiente (sem segredos reais)
├── pytest.ini
├── requirements.txt
└── readme.md
```

---

## 2. Pré-requisitos

- Python 3.12 ou superior. A execução local no Windows usou a versão 3.14.6.
- **Git** (opcional, para versionamento)

---

## 3. Instalação e configuração

### Windows (PowerShell)

No Windows, use `py` para criar o ambiente virtual. Se o comando `python` abrir a Microsoft Store, use o executável da pasta `.venv`.

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

> Se o PowerShell bloquear a ativação do script (`ExecutionPolicy`), substitua `python` por `.\.venv\Scripts\python.exe` em todos os comandos abaixo (por exemplo: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`).

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

---

## 4. Inicialização do banco de dados (Seed)

O comando de carga inicial cria as oito tabelas que faltam. Em um banco novo, ele inclui os dados a seguir. Se você repetir a carga, os preços, os saldos e as senhas dos registros existentes permanecem como estão.

- **2 unidades ativas** — Natal (`id=1`) e Recife (`id=2`)
- **5 produtos** — Tapioca com queijo coalho (`R$ 10,00`), Cuscuz com carne de sol (`R$ 15,00`), Macaxeira com carne de sol (`R$ 22,00`), Baião de dois (`R$ 18,00`) e Suco de cajá (`R$ 6,00`)
- **10 registros de estoque** (5 produtos em cada unidade)
- **5 contas fictícias de teste** (todas usam a senha digitada durante o seed):
  - `cliente@raizes.test` — `CLIENTE`
  - `atendente@raizes.test` — `ATENDENTE` (Natal)
  - `cozinheiro@raizes.test` — `COZINHEIRO` (Natal)
  - `gerente@raizes.test` — `GERENTE` (Natal)
  - `admin@raizes.test` — `ADMINISTRADOR`

Execute (com a `.venv` ativa ou usando `.\.venv\Scripts\python.exe`):

```powershell
python -m app.infrastructure.seed
```

Informe uma senha de teste (8 a 128 caracteres. O texto não aparece enquanto você digita).

---

## 5. Executando a API

Gere uma chave temporária para assinar os tokens. A variável `RAIZES_JWT_SECRET` precisa ter pelo menos 32 caracteres. A aplicação lê as variáveis do terminal. O arquivo [.env.example](.env.example) mostra os nomes usados. Use uma chave própria e mantenha seu valor fora do Git.

### Windows (PowerShell)

```powershell
$env:RAIZES_JWT_SECRET = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
$env:RAIZES_MOCK_RESULTADO = "APROVADO"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Linux / macOS

```bash
export RAIZES_JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
export RAIZES_MOCK_RESULTADO="APROVADO"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Documentação interativa (Swagger / OpenAPI)

Com o servidor em execução, acesse:

- **Swagger UI** — `http://127.0.0.1:8000/docs`
- **Schema OpenAPI** — `http://127.0.0.1:8000/openapi.json`

Para o teste de pagamento negado, pare o Uvicorn com `Ctrl+C`. No mesmo terminal, defina `$env:RAIZES_MOCK_RESULTADO = "NEGADO"` no PowerShell ou `export RAIZES_MOCK_RESULTADO="NEGADO"` no Linux ou macOS. Repita apenas o comando que inicia o Uvicorn. Depois do teste, volte a `APROVADO` e reinicie o servidor.

### Coleção Postman e Plano de Testes

A coleção contém 36 requisições com 63 verificações. Para reproduzir os saldos das capturas, use um banco de teste novo e mantenha o mesmo banco nas duas execuções.

1. Importe [docs/raizes.postman_collection.json](docs/raizes.postman_collection.json) no Postman.
2. Na aba **Variables** da coleção, preencha `senhaTeste` com a senha definida no seed (não salve nem exporte senhas reais).
3. Com `RAIZES_MOCK_RESULTADO="APROVADO"`, execute em ordem as pastas **1 (Fluxo principal)**, **2 (Pedido pelo Atendente — RF13)** e **3 (Cenários negativos)** — total de **51 verificações**.
4. Reinicie a API em modo `NEGADO` e execute **a pasta 4 inteira**, incluindo os logins e as consultas de estoque. As 12 verificações comparam o saldo antes e depois da negativa. Ao terminar, restaure `APROVADO`.
5. Consulte [docs/plano-de-testes.md](docs/plano-de-testes.md) para a matriz completa `CT01`–`CT21`, entradas, respostas esperadas e evidências.

---

## 6. Endpoints do MVP (`/api/v1`)

| Método | Endpoint | Acesso | Descrição |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Público | Autentica usuário e retorna token JWT (60 min) |
| `POST` | `/api/v1/clientes` | Público | Cadastra novo cliente com perfil `CLIENTE` e hash Argon2id |
| `GET` | `/api/v1/unidades` | Público | Lista unidades ativas |
| `GET` | `/api/v1/unidades/{id}/cardapio` | Público | Consulta cardápio ativo e disponibilidade da unidade |
| `POST` | `/api/v1/pedidos` | `CLIENTE`, `ATENDENTE` | Cria pedido, calcula total no servidor e reserva estoque |
| `GET` | `/api/v1/pedidos` | `CLIENTE`, `ATENDENTE`, `COZINHEIRO`, `GERENTE` | Lista pedidos conforme escopo do perfil e filtros (`canalPedido`, `status`) |
| `GET` | `/api/v1/pedidos/{id}` | `CLIENTE`, `ATENDENTE`, `COZINHEIRO`, `GERENTE` | Detalha pedido, itens e preços históricos |
| `POST` | `/api/v1/pedidos/{id}/pagamento` | `CLIENTE`, `ATENDENTE` | Processa pagamento simulado (único por pedido) e baixa/libera estoque |
| `PATCH` | `/api/v1/pedidos/{id}/status` | `COZINHEIRO`, `ATENDENTE` | Atualiza status seguindo a matriz de transições |
| `GET` | `/api/v1/unidades/{id}/estoque` | `GERENTE` | Consulta saldos de estoque (total, reservado e disponível) da própria unidade |
| `GET` | `/api/v1/auditoria` | `ADMINISTRADOR` | Consulta registros de auditoria com filtros combinados |

### Fluxo de status dos pedidos

```text
AGUARDANDO_PAGAMENTO ──(pagamento aprovado)──▶ PAGAMENTO_APROVADO ──(COZINHEIRO)──▶ EM_PREPARO ──(COZINHEIRO)──▶ PRONTO ──(ATENDENTE)──▶ ENTREGUE
         │
         ├──(pagamento negado)──▶ PAGAMENTO_NEGADO (reserva do pedido liberada. Estado final no MVP)
         └──(falha gateway 503)──▶ permanece em AGUARDANDO_PAGAMENTO (rollback. Reserva intacta)
```

### Regras principais aplicadas

- **RF13** — `ATENDENTE` só pode registrar pedidos na própria unidade, informando `clienteId` de um cliente válido e usando exclusivamente o canal `BALCAO`.
- **RF17** — `COZINHEIRO` visualiza apenas pedidos da própria unidade nos status `PAGAMENTO_APROVADO`, `EM_PREPARO` e `PRONTO`.
- A criação do pedido e a reserva de estoque fazem parte de uma transação. O pagamento ocorre em outra. O SQLite usa `BEGIN IMMEDIATE` e atualizações condicionais para evitar a venda do mesmo saldo duas vezes.
- A API usa Argon2id para as senhas, confere o perfil no banco a cada requisição autenticada e rejeita campos extras no corpo com HTTP 422.

---

## 7. Testes automatizados

Os testes utilizam bancos SQLite temporários (sem criar nem alterar o arquivo `raizes_nordeste.db` local). Para executar toda a suíte no Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

*(Com o ambiente virtual ativado, também pode ser executado como `python -m pytest -v`.)*

Os **41 testes** estão distribuídos em dois arquivos.

- `tests/test_database.py` reúne 11 testes de integridade, chaves estrangeiras, senhas e reversão de transações.
- `tests/test_api_mvp.py` reúne 30 testes das operações da API. Entre eles estão as permissões, o pagamento negado, a falha do gateway, a concorrência pelo último item e a persistência após reabrir o banco.

O [plano de testes](docs/plano-de-testes.md) relaciona cada cenário à coleção. O [registro de uso de IA](docs/uso-de-ia.md) descreve a participação das ferramentas no projeto.

---

## 8. Privacidade, limitações conhecidas do MVP e evoluções futuras

Os aspectos de LGPD, minimização de dados, controles de segurança e propostas de consentimento/retenção/anonimização estão detalhados em [docs/privacidade-e-seguranca.md](docs/privacidade-e-seguranca.md).

Ficam para versões futuras as seguintes funcionalidades descritas nos [requisitos](docs/requisitos.md) e nos [contratos](docs/contratos-api.md).

- Integração com gateway financeiro real, conciliação e chave de idempotência distribuída.
- Cancelamento manual de pedidos, estornos e novas tentativas de pagamento após negativa.
- Expiração automática de reservas de estoque (pedidos abandonados em `AGUARDANDO_PAGAMENTO` mantêm reserva no MVP).
- Movimentação manual, reposição e transferência de estoque.
- Programa de fidelização, consentimento LGPD específico de fidelidade, promoções, descontos e disponibilidade sazonal.
- Cadastro administrativo de funcionários, unidades e catálogo via API, refresh token, paginação e frontend.
- Medição de percentil 95 em ambiente de carga produtiva (RNF05) — o SQLite com `BEGIN IMMEDIATE` é adequado para validação local do MVP, não para alta concorrência em produção.
