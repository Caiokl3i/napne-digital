# NAPNE Digital

Plataforma web para o **Núcleo de Atendimento às Pessoas com Necessidades Educacionais Específicas (NAPNE)**. O sistema centraliza o acompanhamento pedagógico de alunos com necessidades educacionais específicas: cadastros, prontuário, atendimentos e reuniões.

**Demonstração:** [https://napnedigital-five.vercel.app/]([https://napnedigital.vercel.app/](https://napne-digital-mu.vercel.app/))

> Este repositório é uma cópia para fins de portfólio, preservando todo o histórico de commits do projeto original.

---

## Integrantes

- Caio Victor Santos
- Sara Mendes
- Raiany Mendes
- Adilson Valentim de Almeida Júnior
- Selthon André Gomes Leal

## Minha participação

- Desenvolvimento do backend (FastAPI, SQLAlchemy, Alembic)
- Modelagem do banco de dados e migrações
- API REST (alunos, responsáveis, turmas, atendimentos, reuniões, documentos)
- Autenticação JWT e controle de permissões por perfil
- Integração e ajustes entre frontend e backend
- Deploy (Vercel / Render) e documentação do projeto

---



## Sobre o projeto

Instituições de ensino precisam registrar de forma segura e rastreável o histórico de cada estudante atendido pelo NAPNE — quem acompanha, quais atendimentos foram realizados, o que foi discutido em reuniões e quais documentos estão vinculados ao caso.

O NAPNE Digital oferece:

- Banco de dados centralizado (SQLite em desenvolvimento)
- Três perfis de usuário com permissões distintas (Super-Administrador, Coordenador, Acompanhante)
- Prontuário eletrônico com linha do tempo de atendimentos
- API REST documentada, consumida por uma interface React

---



## Funcionalidades


| Módulo            | Descrição                                                                                                 |
| ----------------- | --------------------------------------------------------------------------------------------------------- |
| **Alunos**        | Cadastro com dados pessoais, necessidade especial, CID, turma, responsável legal e acompanhante vinculado |
| **Prontuário**    | Visão consolidada do aluno: histórico de atendimentos, documentação e linha do tempo                      |
| **Atendimentos**  | Registro de sessões com ATA editável; notificação por e-mail aos envolvidos                         |
| **Reuniões**      | Agendamento (com recorrência), agenda da semana e e-mail de aviso no momento do agendamento         |
| **Corpo docente** | Cadastro e desativação de acompanhantes *(coordenador)*; troca do Coordenador via Super-Administrador |
| **Perfil**        | Atualização de nome e e-mail, troca de senha; SIAPE não pode ser alterado                                 |
| **Coordenação**   | Super-Administrador define/substitui o Coordenador do NAPNE (sem operar o dia a dia pedagógico)          |
| **LGPD**          | Consentimento de servidores e alunos, mascaramento de prontuário, auditoria, portabilidade e criptografia de laudos |


---



## Perfis de acesso

Login com **SIAPE**, e-mail institucional ou **CPF**, e senha. A sessão utiliza token JWT.


| Perfil                     | Escopo                                                                                                                      |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| **Super-Administrador**    | Suporte/TI: cadastrar ou transferir o Coordenador do NAPNE; sem gestão pedagógica do dia a dia                              |
| **Coordenador**            | Acesso completo: alunos, reuniões, atendimentos; gerencia acompanhantes (não cria outro coordenador)                        |
| **Acompanhante**           | Acesso restrito aos alunos vinculados; registra atendimentos e consulta prontuários, sem gerenciar o corpo docente          |


---



## Stack


| Camada       | Tecnologias                           |
| ------------ | ------------------------------------- |
| Frontend     | React, TypeScript, Vite, Tailwind CSS |
| Backend      | Python, FastAPI, SQLAlchemy, Alembic  |
| Banco        | SQLite (`backend/napne.db`)           |
| Autenticação | JWT + bcrypt                          |


---



## Estrutura do repositório

```
napne-digital/
├── backend/
│   ├── app.py              # Entrada da API
│   ├── models/             # Entidades do banco
│   ├── routes/             # Endpoints REST
│   ├── services/           # Regras de negócio
│   ├── alembic/            # Migrações
│   └── scripts/            # Utilitários (admin inicial, reset)
│
└── frontend/
    ├── src/app/            # Telas e componentes
    ├── src/services/api.ts # Cliente HTTP
    └── .env.local          # URL do backend (a partir do .env.example)
```

---



## Pré-requisitos

- Python 3.11+
- Node.js 18+ (npm)
- Git

---



## Como rodar

São necessários **dois terminais**: um para a API e outro para a interface.

### 1. Backend

```powershell
cd backend

python -m venv venv
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
copy .env.example .env

alembic upgrade head
python app.py
```

Na primeira execução, o sistema cria automaticamente o(a) coordenador(a) de demo **Ana Paula Oliveira** (`coordenacao.napne@ifms.edu.br`).


| Serviço | URL                                                      |
| ------- | -------------------------------------------------------- |
| API     | [http://127.0.0.1:8000](http://127.0.0.1:8000)           |
| Swagger | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |




### 2. Frontend

```powershell
cd frontend

npm install
copy .env.example .env.local
npm run dev
```

Em `frontend/.env.local`:

```env
VITE_API_URL=http://127.0.0.1:8000
```


| Serviço   | URL                                            |
| --------- | ---------------------------------------------- |
| Interface | [http://localhost:5173](http://localhost:5173) |




### 3. Seed de demonstração (recomendado)

Para entrar e percorrer o sistema com alunos, turmas, atendimentos, reuniões, ocorrências, solicitações e documentos:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m scripts.seed_demo_data
```

Use `--force` para recriar os dados pedagógicos. O reset do banco também aplica o seed completo:

```powershell
python scripts/reset_database.py
```

Opcionalmente, defina `SEED_DEMO=true` no `.env` para popular automaticamente no startup (somente se ainda não houver alunos `DEMO-*`).

### 4. Login


| Perfil | SIAPE | E-mail | Senha |
| ------ | ----- | ------ | ----- |
| Coordenador | `1234567` | `coordenacao.napne@ifms.edu.br` | `mudar123` |
| Super-Admin | `9999999` | `suporte.ti@ifms.edu.br` | `mudar123` |
| Acompanhante | `2345678` | `maria.souza@ifms.edu.br` | `mudar123` |
| Acompanhante | `3456789` | `joao.pereira@ifms.edu.br` | `mudar123` |
| Acompanhante | `4567890` | `lucia.almeida@ifms.edu.br` | `mudar123` |


Os usuários de demo já vêm com senha definida e política LGPD aceita. A troca do Coordenador do NAPNE é feita pelo Super-Administrador em **Coordenação NAPNE**.

---



## Variáveis de ambiente



### Backend (`backend/.env`)


| Variável                      | Descrição                      | Padrão                  |
| ----------------------------- | ------------------------------ | ----------------------- |
| `DATABASE_URL`                | Conexão com o banco            | `sqlite:///./napne.db`  |
| `SECRET_KEY`                  | Chave do JWT                   | *(alterar em produção)* |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duração do token               | `60`                    |
| `CORS_ORIGINS`                | Origens permitidas do frontend | `http://localhost:5173` |
| `APP_PORT`                    | Porta da API                   | `8000`                  |
| `SMTP_ENABLED`                | Envia e-mails reais via SMTP   | `false`                 |
| `SMTP_CONSOLE`                | Imprime e-mails no terminal    | `true`                  |
| `SMTP_HOST` / `SMTP_PORT`     | Servidor SMTP                  | — / `587`               |
| `SMTP_USER` / `SMTP_PASSWORD` | Credenciais SMTP               | —                       |
| `SMTP_FROM`                   | Remetente (`From`)             | —                       |
| `SMTP_FROM_NAME`              | Nome do remetente              | `NAPNE Digital`         |
| `SMTP_USE_TLS`                | STARTTLS                      | `true`                  |
| `LGPD_POLITICA_VERSAO`        | Versão da política vigente     | `1.0`                   |
| `LGPD_DOC_ENCRYPTION`         | Criptografa novos PDFs         | `true`                  |
| `SEED_DEMO`                   | Popula dados de demo no startup | `false`                |




### Frontend (`frontend/.env.local`)


| Variável       | Descrição            |
| -------------- | -------------------- |
| `VITE_API_URL` | Endereço base da API |


---



## Scripts úteis

**Seed de demonstração** — popula alunos, turmas, atendimentos, reuniões, etc.:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m scripts.seed_demo_data
```

**Resetar o banco** — limpa tudo e recria o ambiente de demo completo (usuários + dados pedagógicos):

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python scripts/reset_database.py
```

Reinicie o backend após o reset (`python app.py`).

---

## Observações finais

Projeto desenvolvido em equipe no contexto acadêmico do **IFMS**, com o objetivo de apoiar o trabalho do NAPNE na organização e no acompanhamento de alunos com necessidades educacionais específicas.

Esta documentação descreve a versão do sistema preservada neste repositório. Para dúvidas sobre execução local, consulte as seções **Como rodar** e **Variáveis de ambiente**.

