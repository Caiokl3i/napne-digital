# Roadmap de Evolução Tecnológica

**Plano de Ação Pós-Pré-Banca**  
**Projeto:** Sistema NAPNE Digital (IFMS — Câmpus Três Lagoas)

Este documento consolida as recomendações da pré-banca e as ordena por **facilidade de implementação** e **valor para a defesa final**, com base no estado atual do código (React + FastAPI).

---

## Ordem de implementação (comece por aqui)

| # | Item | Dificuldade | Por que nesta ordem |
|---|------|-------------|---------------------|
| 1 | Silenciar alertas de alunos inativos | ⭐ Fácil | Já existe status `Ativo`/`Inativo`; basta filtrar no Dashboard |
| 2 | Limitar atividades recentes + “Ver histórico” | ⭐ Fácil | Já há `.slice(0, 8)`; só ajustar para 10 e ligar o botão |
| 3 | Fechar modais + toast de sucesso | ⭐ Fácil | Maioria dos modais já fecha; Sonner existe, mas não está em uso |
| 4 | Ampliar níveis de ensino no cadastro | ⭐⭐ Fácil–Média | Migration + enum/select; mudança isolada no model `aluno` |
| 5 | Política de primeiro acesso (senha temporária) | ⭐⭐ Média | Flag no usuário + tela de bloqueio; autenticação já usa JWT/bcrypt |
| 6 | Manual / Ajuda / FAQ | ⭐⭐ Fácil–Média | Comece por PDF ou página estática; depois opcionalmente no sistema |
| 7 | Login por e-mail ou CPF (além do SIAPE) | ⭐⭐⭐ Média | Reescreve auth; CPF ainda não existe na tabela de usuários |
| 8 | Recorrência de eventos na agenda | ⭐⭐⭐ Média | Form + geração em lote de reuniões; schema ainda sem recorrência |
| 9 | Exportação de atas em PDF com hash | ⭐⭐⭐ Média | Novo endpoint + biblioteca PDF; ATA em texto já existe |
| 10 | Super-Administrador (troca de coordenador) | ⭐⭐⭐⭐ Média–Difícil | Novo cargo, matriz de permissões e fim da regra “1 coordenador” |
| 11 | Notificações por e-mail (SMTP) | ⭐⭐⭐⭐ Média–Difícil | Infra de e-mail + templates; sem deps de mail hoje |
| 12 | Estudo de viabilidade / plano de negócio | 📄 Documento | Não é código; faça em paralelo para a banca |
| 13 | Google Calendar API | ⭐⭐⭐⭐⭐ Difícil | OAuth, credenciais e sync por usuário |
| 14 | LGPD completa | ⭐⭐⭐⭐⭐ Difícil | Transversal: mascaramento, consentimento, criptografia de laudos |

### Sugestão de sprints

| Sprint | Foque em | Objetivo |
|--------|----------|----------|
| **Sprint 1** | Itens 1 → 3 | Quick wins de UX (rápido e visível na demo) |
| **Sprint 2** | Itens 4 → 6 | Abrangência acadêmica + segurança no 1º acesso + material da banca |
| **Sprint 3** | Itens 7 → 9 | Auth flexível + produtividade (agenda e PDF) |
| **Sprint 4** | Itens 10 → 11 | Governança e comunicação |
| **Paralelo / depois** | Itens 12 → 14 | Negócios, Calendar e LGPD (maior esforço) |

---

## Detalhamento por item

### 1. Silenciamento de notificações de alunos inativos — ⭐ Fácil

| | |
|---|---|
| **Recomendação** | Evitar que alertas de estudantes desligados, formados ou inativos poluam a área de avisos. |
| **Ação técnica** | Filtrar no Dashboard: se `status === Inativo`, omitir alertas/notificações daquele aluno. |
| **Situação hoje** | Status Ativo/Inativo já existe; alertas do Overview ainda consideram alunos inativos. |

### 2. Limitação de paginação na visão geral — ⭐ Fácil

| | |
|---|---|
| **Recomendação** | Evitar sobrecarga visual e lentidão nas atividades recentes. |
| **Ação técnica** | Exibir no máximo **10** itens; botão **“Ver histórico completo”** com listagem/auditoria. |
| **Situação hoje** | Já há limite cliente (8 itens); o botão “Ver todas” não navega para lugar nenhum. |

### 3. Fechamento automático de formulários (modais) — ⭐ Fácil

| | |
|---|---|
| **Recomendação** | Formulários não devem permanecer abertos após salvar. |
| **Ação técnica** | Fechar modal no sucesso (HTTP 201) e exibir *toast* de confirmação. |
| **Situação hoje** | Vários modais já fecham; componente Sonner existe, mas não está montado/usado. |

### 4. Ampliação dos níveis de ensino — ⭐⭐ Fácil–Média

| | |
|---|---|
| **Recomendação** | Abranger a realidade acadêmica dos IFs, não só o técnico. |
| **Ação técnica** | Alterar cadastro/banco para: Ensino Médio Integrado/Subsequente, Superior, PROEJA e Pós-Graduação. |
| **Situação hoje** | Campo `curso` livre; UI limitada a Informática/Eletrotécnica. |

### 5. Política de primeiro acesso (senha temporária) — ⭐⭐ Média

| | |
|---|---|
| **Recomendação** | Senha inicial gerada no cadastro, com troca obrigatória no primeiro login. |
| **Ação técnica** | Flag `primeiro_acesso` (ou equivalente); bloquear navegação até redefinir senha forte. |
| **Situação hoje** | Cadastro define senha manual; existe troca de senha no perfil, sem obrigatoriedade. |

### 6. Manual de usabilidade / Ajuda-FAQ — ⭐⭐ Fácil–Média

| | |
|---|---|
| **Recomendação** | Facilitar o aprendizado das equipes pedagógicas. |
| **Ação técnica** | Guia em PDF **ou** seção Ajuda/FAQ no sistema, com passo a passo das funções principais. |
| **Situação hoje** | Só README/ROADMAP; sem tela de ajuda. |

### 7. Login por e-mail ou CPF — ⭐⭐⭐ Média

| | |
|---|---|
| **Recomendação** | Não depender só do SIAPE (acompanhantes externos podem não ter). |
| **Ação técnica** | Login aceitar **SIAPE**, **e-mail institucional** ou **CPF** como identificador. |
| **Situação hoje** | Auth exclusiva por SIAPE (7 dígitos); usuários não têm campo CPF. |

### 8. Recorrência de eventos na agenda — ⭐⭐⭐ Média

| | |
|---|---|
| **Recomendação** | Permitir agendamentos sistemáticos (ex.: acompanhamento semanal). |
| **Ação técnica** | Opção “Definir Recorrência” (diária, semanal, quinzenal, mensal) gerando eventos em lote. |
| **Situação hoje** | Reuniões com data/hora única; calendário mensal já existe na UI. |

### 9. Exportação de atas com assinatura digital — ⭐⭐⭐ Média

| | |
|---|---|
| **Recomendação** | Emitir PDF de atas com comprovação de autoria. |
| **Ação técnica** | Exportar PDF + selo/hash criptográfico ligado ao usuário que registrou a ata. |
| **Situação hoje** | ATA editável em texto nos atendimentos; sem export PDF nem hash. |

### 10. Super-Administrador (suporte/TI) — ⭐⭐⭐⭐ Média–Difícil

| | |
|---|---|
| **Recomendação** | Prever troca de coordenador sem depender de gambiarra no banco. |
| **Ação técnica** | Perfil **Super-Administrador** para cadastrar/alterar o Coordenador; Coordenador gerencia acompanhantes, pedagogos e psicólogos. |
| **Situação hoje** | Perfis Super-Administrador, Coordenador e Acompanhante; transferência de coordenação via UI de Suporte/TI. |

### 11. Notificações por e-mail (SMTP) — ⭐⭐⭐⭐ Média–Difícil

| | |
|---|---|
| **Recomendação** | Avisar participantes ao agendar reunião/atendimento. |
| **Ação técnica** | Enviar e-mail (SMTP) com detalhes do compromisso no momento do agendamento. |
| **Situação hoje** | Serviço SMTP configurável (`SMTP_*`); avisos em reuniões/atendimentos; modo console para demos locais. |
| **Nota** | Separado do Google Calendar: SMTP sozinho já entrega valor com menos complexidade. |

### 12. Estudo de viabilidade econômica — 📄 Documento

| | |
|---|---|
| **Recomendação** | Analisar custos, hospedagem, precificação e modelo comercial. |
| **Ação técnica** | Estimativa AWS/Azure, modelo SaaS/licença, ROI. |
| **Situação hoje** | Fora do código — produzível em paralelo para a banca. |

### 13. Sincronização com Google Calendar — ⭐⭐⭐⭐⭐ Difícil

| | |
|---|---|
| **Recomendação** | Salvar compromissos automaticamente no calendário do usuário. |
| **Ação técnica** | Integração Google Calendar API + fluxo OAuth/credenciais. |
| **Situação hoje** | Sem integração externa de calendário. |
| **Nota** | Deixe para depois do SMTP; é o item de código mais custoso da lista de integrações. |

### 14. Implementação rígida de LGPD — ⭐⭐⭐⭐⭐ Difícil

| | |
|---|---|
| **Recomendação** | Proteger dados sensíveis (médicos/psicológicos) dos alunos. |
| **Ação técnica** | *Data Minimization*, mascaramento de prontuário, consentimento digital e criptografia de laudos. |
| **Situação hoje** | Consentimento digital, política versionada, mascaramento de prontuário, auditoria, portabilidade JSON, anonimização e criptografia de novos laudos. |
| **Nota** | Pode ser entregue em fatias (ex.: primeiro mascaramento + termo; depois criptografia). |

---

## Como ler a dificuldade

| Nível | Significado |
|-------|-------------|
| ⭐ Fácil | Poucas linhas; reaproveita o que já existe |
| ⭐⭐ Fácil–Média | Migration/UI simples ou documentação |
| ⭐⭐⭐ Média | Front + back + novo fluxo de negócio |
| ⭐⭐⭐⭐ Média–Difícil | Papéis, permissões ou infraestrutura nova |
| ⭐⭐⭐⭐⭐ Difícil | Integração externa ou requisito transversal |
| 📄 Documento | Entrega textual para a banca, sem código |

---

*Documento elaborado a partir das recomendações da pré-banca do IFMS — Câmpus Três Lagoas e revisado conforme o estado atual do repositório.*
