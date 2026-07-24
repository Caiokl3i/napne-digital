# NAPNE Digital

Plataforma web para o **Núcleo de Atendimento às Pessoas com Necessidades Educacionais Específicas (NAPNE)**. O sistema centraliza o acompanhamento pedagógico de alunos com necessidades educacionais específicas: cadastros, prontuário, atendimentos e reuniões.

**Demonstração:** [https://napnedigital-five.vercel.app/](https://napnedigital-five.vercel.app/)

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
- Dois perfis de usuário com permissões distintas
- Prontuário eletrônico com linha do tempo de atendimentos
- API REST documentada, consumida por uma interface React

---



## Funcionalidades


| Módulo            | Descrição                                                                                                 |
| ----------------- | --------------------------------------------------------------------------------------------------------- |
| **Alunos**        | Cadastro com dados pessoais, necessidade especial, CID, turma, responsável legal e acompanhante vinculado |
| **Prontuário**    | Visão consolidada do aluno: histórico de atendimentos, documentação e linha do tempo                      |
| **Atendimentos**  | Registro de sessões com ATA editável após a criação                                                       |
| **Reuniões**      | Agendamento, agenda da semana e acompanhamento de status                                                  |
| **Corpo docente** | Cadastro e desativação de coordenadores e acompanhantes *(somente coordenador)*                           |
| **Perfil**        | Atualização de nome e e-mail, troca de senha; SIAPE não pode ser alterado                                 |


---



## Perfis de acesso

Login com **SIAPE** (7 dígitos) e senha. A sessão utiliza token JWT.


| Perfil           | Escopo                                                                                                                    |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------- |
| **Coordenador**  | Acesso completo: todos os alunos, gestão da equipe, reuniões e atendimentos                                               |
| **Acompanhante** | Acesso restrito aos alunos vinculados; pode registrar atendimentos e consultar prontuários, sem gerenciar o corpo docente |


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

Na primeira execução, o sistema cria automaticamente a coordenadora **Eva Maria Testa Teles**.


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




### 3. Login


| Campo | Valor      |
| ----- | ---------- |
| SIAPE | `1234567`  |
| Senha | `mudar123` |


Após o login, o coordenador cadastra acompanhantes em **Corpo Docente**. Cada membro acessa com o próprio SIAPE.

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




### Frontend (`frontend/.env.local`)


| Variável       | Descrição            |
| -------------- | -------------------- |
| `VITE_API_URL` | Endereço base da API |


---



## Scripts úteis

**Resetar o banco** — remove dados de teste e recria apenas a coordenadora Eva:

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

