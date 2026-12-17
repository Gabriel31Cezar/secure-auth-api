# 🔐 Secure Auth & User Management API + Filesearch Engine

Uma plataforma full-stack e API RESTful robusta para **Gestão de Identidade e Acesso (IAM)**, autenticação segura e **indexação/busca avançada de imagens**, desenvolvida com **FastAPI**, **SQLAlchemy**, **Alembic**, **Pydantic v2** e **TailwindCSS**.

O projeto combina um sistema completo de autenticação e segurança em nível de produção (OAuth2 + JWT, Refresh Token, Blacklist no logout, 2FA/TOTP, RBAC, Rate Limiting e Auditoria) com um motor avançado de varredura de diretórios protegido por Sandbox, extração de metadados EXIF/GPS, detecção de duplicatas via SHA-256 e geração dinâmica de miniaturas.

> **Nota de Privacidade:** Este repositório é mantido com foco em estudo técnico e portfólio. Arquivos sensíveis de ambiente (`.env`), bancos de dados locais (`*.db`) e arquivos pessoais de mídia são bloqueados pelo `.gitignore` e nunca são versionados.

---

## 📖 Visão Geral

Este projeto foi desenvolvido com foco em:

- Segurança por padrão (*Security by Design*) e autenticação moderna
- Arquitetura limpa, modular e separação de responsabilidades
- Validação rigorosa de dados e políticas de senha forte
- Controle de acesso granular (RBAC) e trilha de auditoria
- Proteção contra *Path Traversal* (Sandbox) e abuso de requisições (Rate Limiting)
- Indexação incremental e busca multicritério de imagens
- Extração de metadados EXIF e coordenadas GPS
- Qualidade validada por testes automatizados isolados em memória
- Interface Web responsiva integrada à API via CORS

---

## ✨ Principais Funcionalidades

### 🔑 Autenticação, Segurança & Gestão de Utilizadores (IAM)

- **Registro com validação rigorosa:** validação de e-mail, usuário e política de senha forte (Pydantic v2)
- **Primeiro usuário como administrador:** atribuição automática de papel `admin` ao primeiro registro e `user` aos demais
- **Hashing seguro de senhas:** criptografia nativa com **Bcrypt** (nenhuma senha é salva em texto limpo)
- **Autenticação stateless (OAuth2 + JWT):** emissão de `access_token` e `refresh_token` com renovação automática de sessão
- **Autenticação em 2 Fatores (2FA / TOTP):** geração de QR Code e validação por código temporário de 6 dígitos
- **Revogação imediata de sessão:** *blacklist* de tokens no logout para impedir reutilização de credenciais encerradas
- **Controle de acesso baseado em papéis (RBAC):** diferenciação entre `admin` (varreduras e auditoria) e `user` (consultas e perfil)
- **Rate Limiting:** mitigação de abuso e força bruta em rotas sensíveis com **SlowAPI**
- **Auditoria de segurança:** registro automático de eventos (`REGISTER`, `LOGIN_SUCCESS`, `LOGIN_FAILED`, `2FA_ENABLED`, `SCAN_EXECUTED`, `ACCESS_DENIED`, `LOGOUT`)

### 🔍 Filesearch Engine

- **Varredura protegida por Sandbox:** bloqueio contra ataques de *Path Traversal* (`../`), executada em segundo plano exclusivamente por administradores
- **Indexação incremental inteligente:** ignora arquivos inalterados (comparando `mtime` e tamanho) e atualiza apenas modificações
- **Extração de metadados EXIF e GPS:** leitura de câmera, modelo, data de captura, dimensões e conversão de coordenadas GPS para decimal via **Pillow**
- **Detecção de arquivos duplicados:** agrupamento de cópias idênticas por hash **SHA-256**
- **Geração dinâmica de miniaturas:** entrega sob demanda de *thumbnails* em JPEG para carregamento leve no dashboard
- **Busca multicritério paginada:** filtros combinados por texto, câmera, intervalo de datas e presença de GPS
- **Estatísticas em tempo real:** total de imagens, espaço ocupado (MB), distribuição por câmeras e contagem de duplicatas

### 🖥️ Interface Web (`frontend/index.html`)

- Dashboard responsivo em **HTML5, TailwindCSS e JavaScript (Fetch API)**
- Fluxo completo de cadastro, login com suporte a código 2FA e renovação automática de token
- Tela de configuração de **2FA com QR Code** direto no navegador
- Painel de estatísticas, disparo de varredura Sandbox (Admin), galeria com miniaturas e visualização de duplicatas
- Tabela exclusiva de **Logs de Auditoria** para administradores

---

## 🏗️ Arquitetura do Projeto

O sistema segue uma arquitetura modular baseada em separação de responsabilidades:

```text
Dashboard Web (HTML / TailwindCSS / JS)
                 │
                 ▼
       FastAPI (CORS + SlowAPI)
                 │
                 ▼
          FastAPI Routers
     (auth, users, filesearch)
                 │
                 ▼
    Services & Security Layer
 (JWT, Bcrypt, 2FA, Indexer, Search)
                 │
                 ▼
    SQLAlchemy ORM + Alembic
                 │
                 ▼
          SQLite Database
```

### Organização das Camadas

```text
Routers     → Endpoints HTTP, autenticação e controle de acesso (RBAC)
Services    → Regras de negócio, indexação incremental e motor de busca
Schemas     → Validação de entrada/saída com Pydantic v2
Models      → Entidades ORM (Users, Blacklist, AuditLogs, IndexedImages)
Security    → Hashing Bcrypt, JWT, TOTP 2FA e Rate Limiter
Alembic     → Controle e versionamento de migrações do banco de dados
Filesearch  → Scanner sandbox, extrator EXIF/GPS, SHA-256 e miniaturas
Frontend    → Interface web responsiva consumindo a API via Fetch API
```

---

## 🚀 Tecnologias Utilizadas

- **Backend:** Python 3.12+, FastAPI, Uvicorn, Pydantic v2, SlowAPI
- **Banco de Dados & Migrações:** SQLAlchemy 2.x, Alembic, SQLite
- **Segurança:** PyJWT, Bcrypt, TOTP (2FA), Variáveis de Ambiente (`.env`)
- **Processamento de Imagens:** Pillow (EXIF, GPS e miniaturas)
- **Testes Automatizados:** Pytest, HTTPX (banco SQLite isolado em memória)
- **Frontend:** HTML5, TailwindCSS, JavaScript (Fetch API)
- **Versionamento:** Git e GitHub

---

## 📁 Estrutura do Projeto

```text
secure-auth-api/
│
├── alembic/
│   ├── versions/                  # Scripts de migração versionados
│   ├── env.py
│   └── script.py.mako
│
├── app/
│   ├── filesearch/
│   │   ├── services/
│   │   │   ├── indexer.py         # Indexação incremental, SHA-256 e EXIF
│   │   │   └── search_engine.py   # Busca multicritério, stats e duplicatas
│   │   ├── cli.py
│   │   ├── exif_extractor.py
│   │   ├── fs_scanner.py
│   │   └── models.py              # Modelo IndexedImage
│   │
│   ├── routers/
│   │   ├── auth.py                # Registro, Login, Refresh, Logout e 2FA
│   │   ├── users.py               # Perfil e Logs de Auditoria (Admin)
│   │   └── filesearch.py          # Scan Sandbox, Busca, Stats, Duplicatas e Miniaturas
│   │
│   ├── config.py                  # Configurações via variáveis de ambiente
│   ├── database.py                # Engine e sessão SQLAlchemy
│   ├── db_migrations.py           # Inicialização auxiliar do banco
│   ├── main.py                    # App FastAPI, CORS, Rate Limiter e rotas
│   ├── models.py                  # Modelos de usuários, tokens e auditoria
│   ├── schemas.py                 # Schemas Pydantic v2
│   └── security.py                # Bcrypt, JWT, TOTP 2FA e limiter
│
├── frontend/
│   └── index.html                 # Dashboard Web Full-Stack
│
├── tests/
│   ├── conftest.py                # Banco SQLite em memória e cliente de testes
│   ├── test_auth.py               # Testes de IAM, RBAC, 2FA, Blacklist e Rate Limit
│   ├── test_exif_extractor.py     # Testes de extração EXIF/GPS
│   ├── test_filesearch_api.py     # Testes de Sandbox, stats, duplicatas e miniaturas
│   ├── test_fs_scanner.py         # Testes do scanner de diretórios
│   ├── test_indexer.py            # Testes do indexador e SHA-256
│   └── test_search_engine.py      # Testes de busca, filtros e paginação
│
├── alembic.ini
├── pytest.ini                     # Configuração limpa de saída do Pytest
├── requirements.txt
├── LICENSE
├── .gitignore
└── README.md
```

---

## ⚙️ Instalação

### Pré-requisitos

- Python 3.12 ou superior
- Git

### 1. Clonando o Projeto

```bash
git clone https://github.com/Gabriel31Cezar/secure-auth-api.git
cd secure-auth-api
```

### 2. Criando o Ambiente Virtual

**Windows**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalando Dependências

```bash
pip install -r requirements.txt
```

---

## 🔧 Configuração

Crie um arquivo `.env` na raiz do projeto (ignorado pelo Git) com as variáveis de ambiente:

```env
SECRET_KEY=sua_chave_secreta_forte_aqui
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
ALLOWED_SCAN_DIR=.
```

- **`ALLOWED_SCAN_DIR`** define a pasta raiz permitida para o scanner (Sandbox). Qualquer tentativa de acessar caminhos fora dela (ex.: `../`) é bloqueada automaticamente com erro `403 Forbidden`.

---

## ▶️ Executando a API e o Dashboard

### 1. Iniciar o Servidor da API

```bash
uvicorn app.main:app --reload
```

Aplicação disponível em:

```text
http://127.0.0.1:8000
```

### 2. Acessar a Documentação Interativa

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

### 3. Abrir o Dashboard Web

Com o servidor Uvicorn em execução no terminal, abra o arquivo `frontend/index.html` diretamente no navegador.

---

## 🔐 Fluxo de Autenticação JWT & 2FA

### 1. Registrar Utilizador

```http
POST /auth/register
```

### 2. Realizar Login

```http
POST /auth/login
```

Resposta:

```json
{
  "access_token": "jwt-access-token",
  "refresh_token": "jwt-refresh-token",
  "token_type": "bearer"
}
```

*(Caso o 2FA esteja ativado, envie o código de 6 dígitos no cabeçalho `X-TOTP-Code`.)*

### 3. Utilizar o Token

```http
Authorization: Bearer <access_token>
```

### 4. Renovar Sessão ou Encerrar

- **`POST /auth/refresh`** — renova o `access_token` utilizando o `refresh_token`
- **`POST /auth/logout`** — adiciona o token atual à *blacklist* e encerra a sessão

---

## 🛠️ Endpoints da API

### Sistema

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `GET` | `/` | Status da API | Público |
| `GET` | `/health` | Verificação de saúde (*healthcheck*) | Público |

### Auth (IAM & 2FA)

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Cadastro com validação de senha forte | Público (Rate Limited) |
| `POST` | `/auth/login` | Login OAuth2 + emissão de tokens JWT | Público |
| `POST` | `/auth/refresh` | Renovação de sessão via *refresh token* | Autenticado |
| `POST` | `/auth/logout` | Revogação do token na *blacklist* | Autenticado |
| `POST` | `/auth/2fa/setup` | Geração de segredo e QR Code TOTP | Autenticado |
| `POST` | `/auth/2fa/verify` | Ativação do 2FA com código de 6 dígitos | Autenticado |

### Users & Auditoria

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `GET` | `/users/me` | Retorna o perfil do usuário autenticado | Autenticado |
| `GET` | `/users/audit-logs` | Lista os logs de auditoria de segurança | **Admin (RBAC)** |

### Filesearch

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `POST` | `/filesearch/scan` | Inicia varredura em segundo plano (Sandbox) | **Admin (RBAC)** |
| `GET` | `/filesearch/search` | Busca multicritério paginada | Autenticado |
| `GET` | `/filesearch/stats` | Estatísticas de indexação, câmeras e duplicatas | Autenticado |
| `GET` | `/filesearch/duplicates` | Grupos de imagens duplicadas por SHA-256 | Autenticado |
| `GET` | `/filesearch/thumbnail/{id}` | Retorna miniatura JPEG da imagem | Autenticado |

---

## 📸 Extração EXIF & Geolocalização GPS

Quando disponíveis nos metadados das imagens indexadas, o sistema extrai e armazena automaticamente:

- Fabricante e modelo da câmera
- Data e hora original de captura
- Dimensões da imagem (largura × altura)
- Latitude e longitude convertidas para formato decimal (para filtros de imagens com ou sem GPS)

---

## 🧪 Testes Automatizados

O projeto conta com uma suíte completa de **21 testes automatizados** executados em banco SQLite temporário em memória RAM (sem poluir o banco local `sql_app.db`) e com saída limpa configurada via `pytest.ini`.

Os testes cobrem:

- Validação de senha forte e regras de cadastro (`admin` / `user`)
- Login, *refresh token* e bloqueio de token após logout (*blacklist*)
- Fluxo completo de configuração e verificação de 2FA (TOTP)
- Controle de acesso RBAC (`403 Forbidden`) e Rate Limiting (`429`)
- Proteção Sandbox contra *Path Traversal* (`403 Forbidden`)
- Estatísticas, detecção de duplicatas e geração de miniaturas
- Scanner de diretórios, extrator EXIF/GPS, indexação incremental e motor de busca

### Executar os Testes

```bash
pytest -v
```

---

## 🔒 Recursos de Segurança

- Hashing de senhas com **Bcrypt**
- Autenticação **OAuth2 + JWT** (`access_token` e `refresh_token`)
- **2FA / TOTP** com QR Code
- **Blacklist de tokens** no logout
- **RBAC** (`admin` vs. `user`) e **Auditoria de eventos**
- **Rate Limiting** com SlowAPI
- **Sandbox** contra *Path Traversal* no módulo `filesearch`
- Isolamento de segredos com `.env` e `.gitignore` rigoroso
- Validação de dados com **Pydantic v2** e **Dependency Injection**

---

## 📈 Roadmap

- [x] **v1.0** — API de Autenticação JWT, Hashing Bcrypt e Pydantic v2
- [x] **v1.1** — Migrações com Alembic, `.env`, Refresh Token, Logout Blacklist, RBAC, 2FA (TOTP), Rate Limiting e Auditoria
- [x] **v1.2** — Motor `filesearch` com Sandbox, EXIF/GPS, duplicatas SHA-256, miniaturas e suíte de 21 testes Pytest
- [x] **v1.3** — Dashboard Web Full-Stack (`frontend/index.html`) integrado via CORS
- [ ] **Futuro** — Migração para PostgreSQL, containerização com Docker, restrição estrita de origens CORS e cache de consultas

---

## 📄 Licença

Este projeto está licenciado sob a licença MIT. Consulte o arquivo `LICENSE` para mais detalhes.

---

## 👨‍💻 Autor

**Gabriel Cezar**

Estudante de Sistemas de Informação focado em desenvolvimento Backend com Python, arquitetura RESTful, segurança de aplicações e boas práticas de engenharia de software.# 🔐 Secure Auth & User Management API + Filesearch Engine

Uma plataforma full-stack e API RESTful robusta para **Gestão de Identidade e Acesso (IAM)**, autenticação segura e **indexação/busca avançada de imagens**, desenvolvida com **FastAPI**, **SQLAlchemy**, **Alembic**, **Pydantic v2** e **TailwindCSS**.

O projeto combina um sistema completo de autenticação e segurança em nível de produção (OAuth2 + JWT, Refresh Token, Blacklist no logout, 2FA/TOTP, RBAC, Rate Limiting e Auditoria) com um motor avançado de varredura de diretórios protegido por Sandbox, extração de metadados EXIF/GPS, detecção de duplicatas via SHA-256 e geração dinâmica de miniaturas.

> **Nota de Privacidade:** Este repositório é mantido com foco em estudo técnico e portfólio. Arquivos sensíveis de ambiente (`.env`), bancos de dados locais (`*.db`) e arquivos pessoais de mídia são bloqueados pelo `.gitignore` e nunca são versionados.

---

## 📖 Visão Geral

Este projeto foi desenvolvido com foco em:

- Segurança por padrão (*Security by Design*) e autenticação moderna
- Arquitetura limpa, modular e separação de responsabilidades
- Validação rigorosa de dados e políticas de senha forte
- Controle de acesso granular (RBAC) e trilha de auditoria
- Proteção contra *Path Traversal* (Sandbox) e abuso de requisições (Rate Limiting)
- Indexação incremental e busca multicritério de imagens
- Extração de metadados EXIF e coordenadas GPS
- Qualidade validada por testes automatizados isolados em memória
- Interface Web responsiva integrada à API via CORS

---

## ✨ Principais Funcionalidades

### 🔑 Autenticação, Segurança & Gestão de Utilizadores (IAM)

- **Registro com validação rigorosa:** validação de e-mail, usuário e política de senha forte (Pydantic v2)
- **Primeiro usuário como administrador:** atribuição automática de papel `admin` ao primeiro registro e `user` aos demais
- **Hashing seguro de senhas:** criptografia nativa com **Bcrypt** (nenhuma senha é salva em texto limpo)
- **Autenticação stateless (OAuth2 + JWT):** emissão de `access_token` e `refresh_token` com renovação automática de sessão
- **Autenticação em 2 Fatores (2FA / TOTP):** geração de QR Code e validação por código temporário de 6 dígitos
- **Revogação imediata de sessão:** *blacklist* de tokens no logout para impedir reutilização de credenciais encerradas
- **Controle de acesso baseado em papéis (RBAC):** diferenciação entre `admin` (varreduras e auditoria) e `user` (consultas e perfil)
- **Rate Limiting:** mitigação de abuso e força bruta em rotas sensíveis com **SlowAPI**
- **Auditoria de segurança:** registro automático de eventos (`REGISTER`, `LOGIN_SUCCESS`, `LOGIN_FAILED`, `2FA_ENABLED`, `SCAN_EXECUTED`, `ACCESS_DENIED`, `LOGOUT`)

### 🔍 Filesearch Engine

- **Varredura protegida por Sandbox:** bloqueio contra ataques de *Path Traversal* (`../`), executada em segundo plano exclusivamente por administradores
- **Indexação incremental inteligente:** ignora arquivos inalterados (comparando `mtime` e tamanho) e atualiza apenas modificações
- **Extração de metadados EXIF e GPS:** leitura de câmera, modelo, data de captura, dimensões e conversão de coordenadas GPS para decimal via **Pillow**
- **Detecção de arquivos duplicados:** agrupamento de cópias idênticas por hash **SHA-256**
- **Geração dinâmica de miniaturas:** entrega sob demanda de *thumbnails* em JPEG para carregamento leve no dashboard
- **Busca multicritério paginada:** filtros combinados por texto, câmera, intervalo de datas e presença de GPS
- **Estatísticas em tempo real:** total de imagens, espaço ocupado (MB), distribuição por câmeras e contagem de duplicatas

### 🖥️ Interface Web (`frontend/index.html`)

- Dashboard responsivo em **HTML5, TailwindCSS e JavaScript (Fetch API)**
- Fluxo completo de cadastro, login com suporte a código 2FA e renovação automática de token
- Tela de configuração de **2FA com QR Code** direto no navegador
- Painel de estatísticas, disparo de varredura Sandbox (Admin), galeria com miniaturas e visualização de duplicatas
- Tabela exclusiva de **Logs de Auditoria** para administradores

---

## 🏗️ Arquitetura do Projeto

O sistema segue uma arquitetura modular baseada em separação de responsabilidades:

```text
Dashboard Web (HTML / TailwindCSS / JS)
                 │
                 ▼
       FastAPI (CORS + SlowAPI)
                 │
                 ▼
          FastAPI Routers
     (auth, users, filesearch)
                 │
                 ▼
    Services & Security Layer
 (JWT, Bcrypt, 2FA, Indexer, Search)
                 │
                 ▼
    SQLAlchemy ORM + Alembic
                 │
                 ▼
          SQLite Database
```

### Organização das Camadas

```text
Routers     → Endpoints HTTP, autenticação e controle de acesso (RBAC)
Services    → Regras de negócio, indexação incremental e motor de busca
Schemas     → Validação de entrada/saída com Pydantic v2
Models      → Entidades ORM (Users, Blacklist, AuditLogs, IndexedImages)
Security    → Hashing Bcrypt, JWT, TOTP 2FA e Rate Limiter
Alembic     → Controle e versionamento de migrações do banco de dados
Filesearch  → Scanner sandbox, extrator EXIF/GPS, SHA-256 e miniaturas
Frontend    → Interface web responsiva consumindo a API via Fetch API
```

---

## 🚀 Tecnologias Utilizadas

- **Backend:** Python 3.12+, FastAPI, Uvicorn, Pydantic v2, SlowAPI
- **Banco de Dados & Migrações:** SQLAlchemy 2.x, Alembic, SQLite
- **Segurança:** PyJWT, Bcrypt, TOTP (2FA), Variáveis de Ambiente (`.env`)
- **Processamento de Imagens:** Pillow (EXIF, GPS e miniaturas)
- **Testes Automatizados:** Pytest, HTTPX (banco SQLite isolado em memória)
- **Frontend:** HTML5, TailwindCSS, JavaScript (Fetch API)
- **Versionamento:** Git e GitHub

---

## 📁 Estrutura do Projeto

```text
secure-auth-api/
│
├── alembic/
│   ├── versions/                  # Scripts de migração versionados
│   ├── env.py
│   └── script.py.mako
│
├── app/
│   ├── filesearch/
│   │   ├── services/
│   │   │   ├── indexer.py         # Indexação incremental, SHA-256 e EXIF
│   │   │   └── search_engine.py   # Busca multicritério, stats e duplicatas
│   │   ├── cli.py
│   │   ├── exif_extractor.py
│   │   ├── fs_scanner.py
│   │   └── models.py              # Modelo IndexedImage
│   │
│   ├── routers/
│   │   ├── auth.py                # Registro, Login, Refresh, Logout e 2FA
│   │   ├── users.py               # Perfil e Logs de Auditoria (Admin)
│   │   └── filesearch.py          # Scan Sandbox, Busca, Stats, Duplicatas e Miniaturas
│   │
│   ├── config.py                  # Configurações via variáveis de ambiente
│   ├── database.py                # Engine e sessão SQLAlchemy
│   ├── db_migrations.py           # Inicialização auxiliar do banco
│   ├── main.py                    # App FastAPI, CORS, Rate Limiter e rotas
│   ├── models.py                  # Modelos de usuários, tokens e auditoria
│   ├── schemas.py                 # Schemas Pydantic v2
│   └── security.py                # Bcrypt, JWT, TOTP 2FA e limiter
│
├── frontend/
│   └── index.html                 # Dashboard Web Full-Stack
│
├── tests/
│   ├── conftest.py                # Banco SQLite em memória e cliente de testes
│   ├── test_auth.py               # Testes de IAM, RBAC, 2FA, Blacklist e Rate Limit
│   ├── test_exif_extractor.py     # Testes de extração EXIF/GPS
│   ├── test_filesearch_api.py     # Testes de Sandbox, stats, duplicatas e miniaturas
│   ├── test_fs_scanner.py         # Testes do scanner de diretórios
│   ├── test_indexer.py            # Testes do indexador e SHA-256
│   └── test_search_engine.py      # Testes de busca, filtros e paginação
│
├── alembic.ini
├── pytest.ini                     # Configuração limpa de saída do Pytest
├── requirements.txt
├── LICENSE
├── .gitignore
└── README.md
```

---

## ⚙️ Instalação

### Pré-requisitos

- Python 3.12 ou superior
- Git

### 1. Clonando o Projeto

```bash
git clone https://github.com/Gabriel31Cezar/secure-auth-api.git
cd secure-auth-api
```

### 2. Criando o Ambiente Virtual

**Windows**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalando Dependências

```bash
pip install -r requirements.txt
```

---

## 🔧 Configuração

Crie um arquivo `.env` na raiz do projeto (ignorado pelo Git) com as variáveis de ambiente:

```env
SECRET_KEY=sua_chave_secreta_forte_aqui
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
ALLOWED_SCAN_DIR=.
```

- **`ALLOWED_SCAN_DIR`** define a pasta raiz permitida para o scanner (Sandbox). Qualquer tentativa de acessar caminhos fora dela (ex.: `../`) é bloqueada automaticamente com erro `403 Forbidden`.

---

## ▶️ Executando a API e o Dashboard

### 1. Iniciar o Servidor da API

```bash
uvicorn app.main:app --reload
```

Aplicação disponível em:

```text
http://127.0.0.1:8000
```

### 2. Acessar a Documentação Interativa

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

### 3. Abrir o Dashboard Web

Com o servidor Uvicorn em execução no terminal, abra o arquivo `frontend/index.html` diretamente no navegador.

---

## 🔐 Fluxo de Autenticação JWT & 2FA

### 1. Registrar Utilizador

```http
POST /auth/register
```

### 2. Realizar Login

```http
POST /auth/login
```

Resposta:

```json
{
  "access_token": "jwt-access-token",
  "refresh_token": "jwt-refresh-token",
  "token_type": "bearer"
}
```

*(Caso o 2FA esteja ativado, envie o código de 6 dígitos no cabeçalho `X-TOTP-Code`.)*

### 3. Utilizar o Token

```http
Authorization: Bearer <access_token>
```

### 4. Renovar Sessão ou Encerrar

- **`POST /auth/refresh`** — renova o `access_token` utilizando o `refresh_token`
- **`POST /auth/logout`** — adiciona o token atual à *blacklist* e encerra a sessão

---

## 🛠️ Endpoints da API

### Sistema

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `GET` | `/` | Status da API | Público |
| `GET` | `/health` | Verificação de saúde (*healthcheck*) | Público |

### Auth (IAM & 2FA)

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Cadastro com validação de senha forte | Público (Rate Limited) |
| `POST` | `/auth/login` | Login OAuth2 + emissão de tokens JWT | Público |
| `POST` | `/auth/refresh` | Renovação de sessão via *refresh token* | Autenticado |
| `POST` | `/auth/logout` | Revogação do token na *blacklist* | Autenticado |
| `POST` | `/auth/2fa/setup` | Geração de segredo e QR Code TOTP | Autenticado |
| `POST` | `/auth/2fa/verify` | Ativação do 2FA com código de 6 dígitos | Autenticado |

### Users & Auditoria

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `GET` | `/users/me` | Retorna o perfil do usuário autenticado | Autenticado |
| `GET` | `/users/audit-logs` | Lista os logs de auditoria de segurança | **Admin (RBAC)** |

### Filesearch

| Método | Endpoint | Descrição | Acesso |
| --- | --- | --- | --- |
| `POST` | `/filesearch/scan` | Inicia varredura em segundo plano (Sandbox) | **Admin (RBAC)** |
| `GET` | `/filesearch/search` | Busca multicritério paginada | Autenticado |
| `GET` | `/filesearch/stats` | Estatísticas de indexação, câmeras e duplicatas | Autenticado |
| `GET` | `/filesearch/duplicates` | Grupos de imagens duplicadas por SHA-256 | Autenticado |
| `GET` | `/filesearch/thumbnail/{id}` | Retorna miniatura JPEG da imagem | Autenticado |

---

## 📸 Extração EXIF & Geolocalização GPS

Quando disponíveis nos metadados das imagens indexadas, o sistema extrai e armazena automaticamente:

- Fabricante e modelo da câmera
- Data e hora original de captura
- Dimensões da imagem (largura × altura)
- Latitude e longitude convertidas para formato decimal (para filtros de imagens com ou sem GPS)

---

## 🧪 Testes Automatizados

O projeto conta com uma suíte completa de **21 testes automatizados** executados em banco SQLite temporário em memória RAM (sem poluir o banco local `sql_app.db`) e com saída limpa configurada via `pytest.ini`.

Os testes cobrem:

- Validação de senha forte e regras de cadastro (`admin` / `user`)
- Login, *refresh token* e bloqueio de token após logout (*blacklist*)
- Fluxo completo de configuração e verificação de 2FA (TOTP)
- Controle de acesso RBAC (`403 Forbidden`) e Rate Limiting (`429`)
- Proteção Sandbox contra *Path Traversal* (`403 Forbidden`)
- Estatísticas, detecção de duplicatas e geração de miniaturas
- Scanner de diretórios, extrator EXIF/GPS, indexação incremental e motor de busca

### Executar os Testes

```bash
pytest -v
```

---

## 🔒 Recursos de Segurança

- Hashing de senhas com **Bcrypt**
- Autenticação **OAuth2 + JWT** (`access_token` e `refresh_token`)
- **2FA / TOTP** com QR Code
- **Blacklist de tokens** no logout
- **RBAC** (`admin` vs. `user`) e **Auditoria de eventos**
- **Rate Limiting** com SlowAPI
- **Sandbox** contra *Path Traversal* no módulo `filesearch`
- Isolamento de segredos com `.env` e `.gitignore` rigoroso
- Validação de dados com **Pydantic v2** e **Dependency Injection**

---

## 📈 Roadmap

- [x] **v1.0** — API de Autenticação JWT, Hashing Bcrypt e Pydantic v2
- [x] **v1.1** — Migrações com Alembic, `.env`, Refresh Token, Logout Blacklist, RBAC, 2FA (TOTP), Rate Limiting e Auditoria
- [x] **v1.2** — Motor `filesearch` com Sandbox, EXIF/GPS, duplicatas SHA-256, miniaturas e suíte de 21 testes Pytest
- [x] **v1.3** — Dashboard Web Full-Stack (`frontend/index.html`) integrado via CORS
- [ ] **Futuro** — Migração para PostgreSQL, containerização com Docker, restrição estrita de origens CORS e cache de consultas

---

## 📄 Licença

Este projeto está licenciado sob a licença MIT. Consulte o arquivo `LICENSE` para mais detalhes.

---

## 👨‍💻 Autor

**Gabriel Cezar**

Estudante de Sistemas de Informação focado em desenvolvimento Backend com Python, arquitetura RESTful, segurança de aplicações e boas práticas de engenharia de software.