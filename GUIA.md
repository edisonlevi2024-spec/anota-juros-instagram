# Guia de conteúdo — Instagram @anotajuros

Este guia orienta a criação diária automática. Siga à risca.

## O que é o Anota Juros
- Sistema (app web) de **gestão de empréstimos** para quem **já trabalha emprestando dinheiro**.
- Organiza clientes, empréstimos, juros, vencimentos, atrasos, pagamentos, parcelas, relatórios e **cobranças prontas pelo WhatsApp**. Funciona no celular e no computador.
- **Não fazemos empréstimos.** Toda peça e toda legenda deixam isso claro (rodapé da arte + linha na legenda).
- Site/cadastro: link na bio (https://edison-loans-hq.lovable.app).

## Oferta vigente (regra do sistema, confirmada em 28/12/2026)
- Teste grátis por 7 dias, sem cartão.
- Quem assina durante o teste paga R$ 9,90 no 1º mês. Depois, R$ 19,90 por mês.
- Texto padrão da legenda: "Teste grátis por 7 dias. Assinando durante o teste, o 1º mês sai por R$ 9,90. Depois, R$ 19,90 por mês."
- Na arte, no máximo "Teste grátis por 7 dias". A oferta não precisa estar em toda arte de feed.
Se o dono avisar que mudou, atualize aqui antes de usar.

## Público
Pessoas que emprestam dinheiro (pequenos credores, quem empresta para conhecidos/clientes) e hoje controlam no caderno, planilha ou de cabeça. Dores: esquecer vencimento, juros calculados errado, cobrança constrangedora, perder o controle de quem deve quanto.

## Regras obrigatórias
- Português correto, sem erros. Revise cada legenda e cada texto da arte.
- Nunca inventar depoimentos, números de clientes, resultados ou funcionalidades.
- Nunca prometer ganhos, aprovação de crédito ou "dinheiro fácil".
- Não usar termos como "agiota". Tom profissional, direto e respeitoso.
- Demonstrações do sistema: usar dados fictícios e indicar "dados de exemplo".
- Não repetir títulos, artes ou ganchos dos últimos 30 dias (consultar registro/publicados.jsonl e fila/).
- Nunca alterar, apagar ou republicar posts antigos.

## Identidade visual oficial: PRETO E DOURADO (aprovada pelo dono em 29/12/2026)
- Sempre com modelos/identidade.css (cores, fontes Sora e Inter, cartão, rodapé). Não usar verde, exceto o que já vem no logo.
- Fundo preto como padrão. Fundo dourado (`<body class="dourado">`) no máximo 1 a cada 3 posts, para o perfil alternar.
- Uma ideia por arte: título grande e curto (até 9 palavras), um visual que prova a ideia (calendário, tabela, lista, conversa, número grande) e o rodapé.
- Exemplos aprovados: fontes/2026-12-29/ (0900-feed, 1200-story, 1700-feed). Copie a estrutura e troque o visual; não repita o mesmo visual em 7 dias.
- Números de demonstração sempre com "dados de exemplo" ou "exemplo", e com a conta conferida por cálculo.
- Rodapé em toda arte: "Não fazemos empréstimos. Somos um sistema de gestão."
- Feed 1080×1350. Story 1080×1920, com tudo o que importa entre y=250 e y=1690.
- Capas de Reels e de destaques seguem as mesmas cores e fontes.

## Grade diária (horário de Brasília, decisão do dono em 29/12/2026)
| Horário | Tipo | Arquivos na fila |
|---|---|---|
| 09:00 | Feed | fila/AAAA-MM-DD/0900-feed.jpg + .json |
| 12:00 | Story | fila/AAAA-MM-DD/1200-story.jpg + .json |
| 17:00 | Feed | fila/AAAA-MM-DD/1700-feed.jpg + .json |

O publicador tem limite de 2 posts e 1 story por dia e recusa título ou imagem repetidos.
Arquivo PAUSAR na raiz do repositório para tudo; apagar o arquivo volta.

## Temas para variar (rodízio)
Dores do caderno/planilha; funcionalidade específica (cobrança no WhatsApp, atrasos, juros mensal/semanal/diário, parcelado, Tabela Price, relatórios, recibos, Pix); passo a passo de uso; dúvidas frequentes (é seguro? funciona no celular? preciso instalar?); promoção vigente; dica de organização para quem empresta; bastidores/novidades do sistema (só o que for real).
Stories: lista para conferir, pergunta de um toque, "você sabia?", passo a passo curto, prova visual de tela com dados de exemplo.
Distribuição da semana: cerca de metade ensina algo útil mesmo para quem não assina (é o que faz salvar e compartilhar), um terço mostra o sistema resolvendo uma dor, e o resto é oferta. No máximo 2 posts de oferta por semana.
As artes de novembro e dezembro em fila/ (0800 e 1900) não foram publicadas: os temas podem ser reaproveitados, refeitos na identidade nova.

## Legendas do feed
Gancho na 1ª linha; 3–6 linhas de valor; chamada clara ("Toque no link da bio"); linha "⚠️ Não fazemos empréstimos..."; 8–12 hashtags relevantes em português (#anotajuros sempre).

## Aprendizado
Antes de criar, leia dados/metricas.json: repita formatos/temas com mais alcance, salvamentos e interações; reduza os de pior desempenho. Registre o raciocínio em dados/aprendizado.md (curto, datado).
