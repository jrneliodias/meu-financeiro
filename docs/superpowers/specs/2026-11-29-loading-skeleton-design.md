# Retorno visual de carregamento (loading skeleton)

## Intenção
Em qualquer ação que busque ou grave dados, o usuário vê na hora que está carregando, e fica sabendo se deu erro ou se demorou demais. Hoje a tela antiga fica parada e parece travada.

## Abordagens
- **A. Skeleton na transição (escolhida):** um script compartilhado reage a cliques de navegação e envios de formulário. Pouco código, cobre todas as telas, evita envio duplicado. Não aparece no primeiro acesso por URL digitada.
- **B. Casca vazia + dados via JavaScript:** cobre o primeiro acesso, mas reescreve views, templates, gráficos e testes.

## O que muda

### 1. Transição entre telas (`static/js/loading.js`, também no login)
- Clique em link interno ou envio de formulário: o conteúdo (`main`; no login, o cartão) é coberto por um skeleton. O menu continua visível.
- Um único formato de skeleton para todas as telas (título, cartões, linhas), com `role="status"` e texto "Carregando…". Sem animação se `prefers-reduced-motion`.
- Formulário: o botão clicado mostra spinner e um segundo envio é bloqueado.
- Não dispara em: outra aba (Ctrl/⌘/Shift, botão do meio, `target`), âncoras `#`, links externos, downloads de CSV, envio cancelado (confirmação recusada ou validação em JS), `<dialog method="dialog">`.
- `onchange="this.form.submit()"` e o `form.submit()` do diálogo de recorrência passam a usar `requestSubmit()`, senão o envio não é percebido.
- Voltar do navegador (cache de página) remove o skeleton.
- Link dentro de um `<dialog>` modal (pop-up do sino): o modal fica acima do skeleton, então o próprio link mostra o spinner.

### 2. Demora e falta de rede
- Sem conexão no clique: mensagem de erro, sem skeleton, e a navegação é cancelada.
- Após 10 s: "Está demorando mais que o normal."
  - Abrir uma tela (GET): botões "Tentar de novo" e "Cancelar".
  - Gravação (POST): só "Fechar", com o aviso para conferir a lista antes de reenviar, para não duplicar lançamentos.
- Erro do servidor continua sendo a página de erro do navegador/Django.

### 3. Carregamentos dentro da página
| Onde | Carregando | Erro |
|---|---|---|
| Gráfico diário | skeleton no lugar do spinner atual | mensagem já existe; ganha "Tentar de novo" |
| Sino de pagamentos | skeleton de linhas | já existe |
| Busca de categoria | linhas skeleton na lista | "Não foi possível buscar" (hoje fecha calada) |
| Criar categoria | opção desabilitada com spinner | já existe |
| Excluir (`data-post-url`, itens recentes, lista de despesas) | botão desabilitado com spinner | alerta também quando a rede falha (hoje nada acontece) |
| Gráficos do Resumo (biblioteca externa) | skeleton até desenhar | "Gráfico indisponível" |
| Marcar pago, download do CSV processado | já têm estado de salvando/preparando | já existe |

## Fora do escopo
Skeleton por tela, htmx ou outra dependência, mudanças em views ou models, service worker.

## Restrições
Sem dependência nova. Textos visíveis vêm do template (`data-*` com `{% trans %}`), como no resto do app.

## Testes
Playwright em `registers/tests/ui/test_loading.py`, segurando a resposta com `page.route`: skeleton aparece em navegação e envio; não aparece em download nem em envio cancelado; some ao voltar; envio duplo bloqueado; aviso de demora (relógio controlado); erro nos carregamentos internos. Suíte completa com `DATABASE_URL= python manage.py test`.
