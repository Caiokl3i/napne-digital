import { useMemo, useState } from "react";
import {
  HelpCircle,
  ChevronDown,
  BookOpen,
  Users,
  Activity,
  CalendarDays,
  Shield,
  Lock,
  Search,
  Mail,
} from "lucide-react";

type AppMode = "coordenador" | "acompanhante" | "super_admin";

type HelpTopic = {
  id: string;
  title: string;
  audience?: "todos" | "coordenador" | "acompanhante" | "super_admin";
  icon: typeof BookOpen;
  steps: string[];
};

type FaqItem = {
  id: string;
  question: string;
  answer: string;
  audience?: "todos" | "coordenador" | "acompanhante" | "super_admin";
};

const TOPICS: HelpTopic[] = [
  {
    id: "login",
    title: "Como entrar no sistema",
    audience: "todos",
    icon: Lock,
    steps: [
      "Acesse a tela de login e informe SIAPE (7 dígitos), e-mail institucional ou CPF (11 dígitos), além da senha.",
      "Se for o primeiro acesso, o sistema bloqueará a navegação e pedirá uma nova senha forte (mínimo 8 caracteres, com letras e números).",
      "Após redefinir a senha, você entra normalmente na Visão Geral (ou no painel de Coordenação, se for Super-Administrador).",
    ],
  },
  {
    id: "alunos",
    title: "Cadastrar e consultar alunos",
    icon: Users,
    steps: [
      "No menu, abra Alunos.",
      "Use os filtros de status e nível de ensino (Médio, Superior, PROEJA, Pós) para encontrar registros.",
      "Clique em Adicionar Aluno e preencha os passos: dados pessoais, nível/curso/NEE e informações do responsável.",
      "Para abrir o prontuário, clique no aluno na listagem.",
      "Coordenadores podem editar ou desativar alunos; acompanhantes veem apenas os vinculados a eles.",
    ],
  },
  {
    id: "prontuario",
    title: "Usar o prontuário eletrônico",
    icon: BookOpen,
    steps: [
      "Em Alunos, selecione o estudante desejado.",
      "Consulte dados pessoais, responsável, NEE, curso e nível de ensino.",
      "Acompanhe a linha do tempo de atendimentos e a documentação anexada.",
      "Use Registrar Atendimento no prontuário ou no menu Atendimentos.",
      "Anexe PDFs (anamnese, PEI e demais documentos) quando necessário.",
    ],
  },
  {
    id: "atendimentos",
    title: "Registrar atendimentos e ATA",
    icon: Activity,
    steps: [
      "Abra Atendimentos no menu lateral.",
      "Clique para registrar um novo atendimento e selecione o aluno.",
      "Informe data e descrição; o registro entra no prontuário do estudante.",
      "Após salvar, o modal fecha e um aviso de sucesso confirma a operação.",
      "Edite a ATA na listagem e use Exportar PDF para baixar o documento com selo de autenticação digital (hash).",
      "O registro dispara notificação por e-mail aos envolvidos (modo console ou SMTP conforme .env).",
    ],
  },
  {
    id: "reunioes",
    title: "Agendar reuniões",
    icon: CalendarDays,
    steps: [
      "Abra Reuniões para ver o calendário mensal e a agenda da semana.",
      "Clique em Nova Reunião (ou em um dia do calendário).",
      "Escolha aluno, data, horário, tipo e acompanhante responsável.",
      "Opcional: defina recorrência (diária, semanal, quinzenal ou mensal) e a quantidade de ocorrências.",
      "Salve: o formulário fecha automaticamente e as reuniões aparecem no calendário.",
      "Ao agendar, o sistema gera notificações por e-mail (responsável, coordenação e responsável legal, se houver e-mail). Com SMTP_CONSOLE, o conteúdo aparece no terminal do backend.",
      "Clique em uma reunião existente para ver os detalhes.",
    ],
  },
  {
    id: "lgpd",
    title: "LGPD e proteção de dados",
    audience: "todos",
    icon: Shield,
    steps: [
      "No primeiro acesso (após redefinir a senha, se aplicável), aceite a Política de Privacidade vigente.",
      "Ao cadastrar um aluno, registre a finalidade do tratamento e o consentimento do responsável legal.",
      "O prontuário abre com CPF, telefone, CID e observações mascarados; o coordenador pode revelar (com auditoria).",
      "Laudos/PDF novos são armazenados criptografados em repouso; downloads também são auditados.",
      "O coordenador pode exportar o dossiê JSON (portabilidade) ou anonimizar o aluno sob demanda institucional.",
    ],
  },
  {
    id: "corpo-docente",
    title: "Gerenciar o corpo docente",
    audience: "coordenador",
    icon: Shield,
    steps: [
      "Somente o coordenador acessa Corpo Docente.",
      "Cadastre acompanhantes com nome, e-mail e SIAPE e/ou CPF. Senha temporária pode ser informada ou gerada pelo sistema.",
      "Anote a senha temporária exibida após o cadastro e entregue ao servidor.",
      "No primeiro login, o novo usuário será obrigado a trocar a senha.",
      "Desative acompanhantes quando deixarem de atuar no NAPNE.",
      "A substituição do Coordenador do NAPNE é feita pelo Super-Administrador (Suporte/TI), não por este menu.",
    ],
  },
  {
    id: "email-smtp",
    title: "Notificações por e-mail",
    icon: Mail,
    steps: [
      "Ao registrar um atendimento ou agendar uma reunião, o backend monta um aviso com os detalhes do compromisso.",
      "Destinatários típicos: quem registrou, o responsável do evento, coordenador(es) ativo(s) e o responsável legal do aluno (se tiver e-mail).",
      "Em desenvolvimento, com SMTP_CONSOLE=true, o e-mail é impresso no console da API (sem precisar de servidor real).",
      "Para produção, defina SMTP_ENABLED=true e as variáveis SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD e SMTP_FROM no .env.",
      "Falha de envio não cancela o agendamento — o registro pedagógico é preservado.",
    ],
  },
  {
    id: "super-admin",
    title: "Trocar o Coordenador do NAPNE",
    audience: "super_admin",
    icon: Shield,
    steps: [
      "Entre com a conta de Super-Administrador (provisionada pela equipe de TI).",
      "Em Coordenação NAPNE, veja o coordenador ativo e o histórico de inativos.",
      "Preencha os dados do novo coordenador (nome, e-mail, SIAPE) e confirme a transferência.",
      "O coordenador anterior é desativado e o novo recebe senha temporária (troca no 1º acesso).",
      "O Super-Administrador não opera o dia a dia pedagógico (alunos, atendimentos, reuniões).",
    ],
  },
  {
    id: "visao-geral",
    title: "Visão geral e alertas",
    audience: "coordenador",
    icon: HelpCircle,
    steps: [
      "A Visão Geral mostra alunos ativos, próximos atendimentos e reuniões.",
      "Atividade Recente lista no máximo 10 itens; use Ver histórico completo para auditar tudo.",
      "Alertas críticos ignoram alunos inativos (formados, desligados etc.).",
      "Acompanhe a agenda da semana no painel lateral direito.",
    ],
  },
];

const FAQS: FaqItem[] = [
  {
    id: "faq-siape",
    question: "Posso entrar sem SIAPE?",
    audience: "todos",
    answer:
      "Sim. O login aceita SIAPE, e-mail institucional ou CPF. Acompanhantes externos podem ser cadastrados só com CPF e e-mail. Em caso de esquecimento de senha, solicite ao coordenador uma nova senha temporária.",
  },
  {
    id: "faq-nao-vejo-aluno",
    question: "Por que não vejo todos os alunos?",
    answer:
      "Acompanhantes visualizam apenas alunos vinculados a eles. Coordenadores veem a lista completa. Confira também o filtro de status (Ativos/Inativos/Todos).",
    audience: "acompanhante",
  },
  {
    id: "faq-turma",
    question: "Não consigo agendar reunião. Por quê?",
    answer:
      "O aluno precisa ter turma cadastrada no ciclo letivo. Ao cadastrar um aluno, o sistema tenta criar a turma automaticamente; se falhar, abra o prontuário e verifique o vínculo de turma.",
    audience: "coordenador",
  },
  {
    id: "faq-niveis",
    question: "Quais níveis de ensino posso cadastrar?",
    answer:
      "Ensino Médio Integrado e Subsequente, Superior (Tecnologia, Engenharia e Licenciatura), PROEJA e Pós-Graduação (Especialização e Mestrado). O curso disponível muda conforme o nível escolhido.",
    audience: "coordenador",
  },
  {
    id: "faq-inativo",
    question: "O que acontece ao desativar um aluno?",
    answer:
      "Ele sai das listagens ativas e deixa de gerar alertas críticos na Visão Geral. O histórico permanece no sistema para consulta conforme as permissões.",
    audience: "coordenador",
  },
  {
    id: "faq-perfis",
    question: "Qual a diferença entre os perfis?",
    audience: "todos",
    answer:
      "O Super-Administrador (Suporte/TI) cadastra ou substitui o Coordenador do NAPNE. O Coordenador gerencia acompanhantes e a operação pedagógica completa. O Acompanhante registra atendimentos e vê apenas alunos sob sua responsabilidade.",
  },
  {
    id: "faq-super-admin",
    question: "Como se cria a conta de Super-Administrador?",
    answer:
      "É provisionada por script na infraestrutura (não pelo menu pedagógico). Em desenvolvimento: `python -m scripts.create_super_admin` na pasta backend (SIAPE 9999999).",
    audience: "super_admin",
  },
];

function matchesAudience(
  audience: "todos" | "coordenador" | "acompanhante" | "super_admin" | undefined,
  mode: AppMode
) {
  if (audience === "todos") return true;
  if (!audience) return mode === "coordenador" || mode === "acompanhante";
  return audience === mode;
}

export default function HelpScreen({ mode }: { mode: AppMode }) {
  const [query, setQuery] = useState("");
  const [openTopicId, setOpenTopicId] = useState<string | null>("login");
  const [openFaqId, setOpenFaqId] = useState<string | null>(null);

  const topics = useMemo(() => {
    const term = query.trim().toLowerCase();
    return TOPICS.filter((topic) => matchesAudience(topic.audience, mode)).filter((topic) => {
      if (!term) return true;
      return (
        topic.title.toLowerCase().includes(term) ||
        topic.steps.some((step) => step.toLowerCase().includes(term))
      );
    });
  }, [mode, query]);

  const faqs = useMemo(() => {
    const term = query.trim().toLowerCase();
    return FAQS.filter((faq) => matchesAudience(faq.audience, mode)).filter((faq) => {
      if (!term) return true;
      return (
        faq.question.toLowerCase().includes(term) ||
        faq.answer.toLowerCase().includes(term)
      );
    });
  }, [mode, query]);

  return (
    <div className="p-6 space-y-6 max-w-4xl">
      <div>
        <h2
          className="text-lg font-bold text-foreground"
          style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}
        >
          Ajuda e manual rápido
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Passo a passo das funções principais e respostas às dúvidas mais comuns do NAPNE Digital.
        </p>
      </div>

      <div className="relative">
        <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Buscar tópico ou pergunta..."
          className="w-full pl-9 pr-4 py-2.5 rounded-lg border border-border bg-card text-sm focus:outline-none focus:ring-2 focus:ring-ring"
        />
      </div>

      <section className="space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          Guia passo a passo
        </h3>
        {topics.map((topic) => {
          const Icon = topic.icon;
          const open = openTopicId === topic.id;
          return (
            <div key={topic.id} className="bg-card rounded-lg border border-border overflow-hidden">
              <button
                type="button"
                onClick={() => setOpenTopicId(open ? null : topic.id)}
                className="w-full px-4 py-3.5 flex items-center gap-3 text-left hover:bg-secondary/30 transition-colors"
              >
                <span className="w-8 h-8 rounded-full bg-secondary flex items-center justify-center flex-shrink-0">
                  <Icon size={15} className="text-foreground" />
                </span>
                <span className="flex-1 text-sm font-semibold text-foreground">{topic.title}</span>
                <ChevronDown
                  size={16}
                  className={`text-muted-foreground transition-transform ${open ? "rotate-180" : ""}`}
                />
              </button>
              {open && (
                <ol className="px-5 pb-4 space-y-2 border-t border-border pt-3">
                  {topic.steps.map((step, index) => (
                    <li key={step} className="flex gap-3 text-sm text-muted-foreground">
                      <span
                        className="font-mono text-[10px] font-bold w-5 h-5 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 text-white"
                        style={{ background: "var(--accent)" }}
                      >
                        {index + 1}
                      </span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          );
        })}
        {topics.length === 0 && (
          <p className="text-sm text-muted-foreground px-1">Nenhum tópico encontrado para a busca.</p>
        )}
      </section>

      <section className="space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          Perguntas frequentes
        </h3>
        {faqs.map((faq) => {
          const open = openFaqId === faq.id;
          return (
            <div key={faq.id} className="bg-card rounded-lg border border-border overflow-hidden">
              <button
                type="button"
                onClick={() => setOpenFaqId(open ? null : faq.id)}
                className="w-full px-4 py-3.5 flex items-center gap-3 text-left hover:bg-secondary/30 transition-colors"
              >
                <span className="flex-1 text-sm font-semibold text-foreground">{faq.question}</span>
                <ChevronDown
                  size={16}
                  className={`text-muted-foreground transition-transform ${open ? "rotate-180" : ""}`}
                />
              </button>
              {open && (
                <p className="px-4 pb-4 text-sm text-muted-foreground border-t border-border pt-3">
                  {faq.answer}
                </p>
              )}
            </div>
          );
        })}
        {faqs.length === 0 && (
          <p className="text-sm text-muted-foreground px-1">Nenhuma pergunta encontrada para a busca.</p>
        )}
      </section>

      <p className="text-xs text-muted-foreground border-t border-border pt-4">
        Em caso de dúvida operacional no câmpus, contate a coordenação do NAPNE. Este guia acompanha a
        versão atual do sistema usada na demonstração e na implantação inicial.
      </p>
    </div>
  );
}
