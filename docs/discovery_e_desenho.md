# Discovery e desenho da solução

Marcações: [FATO] está em fonte citada ou no PDF; [PROPOSTA] é inferência minha; [LACUNA] precisa ser levantado.

## 1. Discovery
[PROPOSTA] Ordem: (1) juntar PDFs e registros de 6 a 12 meses; (2) observar uma tabela do início ao fim; (3) entrevistar; (4) validar o fluxo atual em uma reunião curta.

| Quem | Perguntas |
|---|---|
| Quem digita e confere | Passo a passo? Quais fornecedores dão mais trabalho? Há planilha paralela? Como confere? O que faz quando há dúvida? |
| Compras/Comercial | Quantas tabelas e preços por mês? Qual prazo aceitável? Quem aprova errata e promoção? Grade maior sempre custa mais? |
| Vendas/Precificação | Já houve venda com preço errado? Quanto custou? Onde o preço é consultado? |
| TI/ERP | Há importação em lote? Há histórico de alterações? Qual a chave do produto? Preço aceita data de validade? |
| Fiscal/Financeiro | O preço é cadastrado com ou sem IPI? Como tratar desconto à vista e tecido do cliente? |
| Maiores fornecedores | Têm Excel, CSV ou portal? Como avisam correções? |

| Métrica de linha de base | Como coletar |
|---|---|
| Tempo de toque por tabela e por preço | Cronometrar 3 a 5 tabelas de formatos diferentes |
| Tempo do recebimento até o preço ativo | Data do e-mail x log do ERP |
| Erro por célula | Amostra redigitada de forma independente e comparada com o ERP |
| Retrabalho | Correções feitas depois da carga |
| Custo do erro | Pedidos faturados com preço errado |
| Volume e variedade | Fornecedores, layouts, % escaneado, frequência de errata |

[LACUNA] Não há evidências suficientes nas fontes para informar a taxa de erro, o volume ou o custo atuais da empresa.

## 2. Desenho
| Etapa | Quem faz |
|---|---|
| Recebimento (fornecedor, edição, vigência) | Regra |
| Leitura de texto; OCR na página escaneada | Regra / OCR |
| Segunda leitura independente da página | IA (LLM multimodal) |
| Normalização em produto × variação | Regra |
| Validações: errata, promoção, formato, ordem entre grades, desvio, cobertura | Regra |
| Exceções: digitar o valor vendo só o recorte | Humano |
| Amostra dos itens sem alerta | Humano |
| Aprovação do lote e carga versionada no ERP | Humano + regra |

[PROPOSTA] Métrica principal: erros que passam sem revisão. Acompanhar também acurácia por célula, cobertura, % em revisão e tempo até o preço ativo.
[PROPOSTA] Confiança declarada pelo modelo não libera preço.
[LACUNA] Os erros de dois leitores automáticos podem não ser independentes. Medir no piloto.

## 3. Piloto
[PROPOSTA] 2 ou 3 fornecedores, por 2 ciclos mensais, em paralelo ao processo atual.
Avançar somente se: (a) nenhum erro crítico passar sem alerta na amostra auditada; (b) erro por célula menor que o da linha de base; (c) tempo de toque menor que o atual. Metas numéricas serão fixadas depois da linha de base.

## Evidências externas
- [FATO] Com 195 universitários, a conferência visual deixou 2958% mais erros que a dupla digitação e não foi significativamente melhor que digitar uma vez: [Barchard e Pace, 2011, resumo](https://online210.psych.wisc.edu/wp-content/uploads/PSY-210_Unit_Materials/PSY-210_Unit05_Materials/Barchard_abstract_CHB_2011.pdf).
- [FATO] Com 412 universitários, a dupla digitação foi a mais precisa de quatro métodos, mas não zerou os erros: [Barchard et al., 2020](https://oasis.library.unlv.edu/psychology_fac_articles/311).
- [FATO] Exigir que o revisor digite a correção reduziu as correções de sugestões de IA; os autores descrevem efeitos pequenos: [Beck et al., 2026](https://hdsr.mitpress.mit.edu/pub/nrcn4h7d/release/2). [PROPOSTA] Por isso a revisão é às cegas: todos digitam, sem sugestão para aceitar. Isso não foi testado nesse estudo.
- [FATO] Saída estruturada não dispensa validar regras de negócio: [OpenAI](https://developers.openai.com/api/docs/guides/structured-outputs). A Anthropic informa que a resposta pode raramente não seguir o schema: [documentação](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).
- [FATO] O Claude lê cada página do PDF como imagem, junto com o texto extraído: [documentação](https://platform.claude.com/docs/en/build-with-claude/pdf-support).

Os estudos de digitação não tratam de tabelas de preço: servem de argumento de método, não de estimativa para a empresa.
