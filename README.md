# Tabela de preços em PDF → planilha (case Novo Ambiente)

## Rodar
Sistema: `poppler-utils`, `tesseract-ocr`, `tesseract-ocr-por`.

    pip install -r requirements.txt && python run.py

Saída: `saida/precos.xlsx` (abas Precos, Revisao, Condicoes, Resumo). Testes: `python -m pytest -q`.
Outro arquivo: `python run.py caminho/tabela.pdf saida/outra.xlsx`.

Segunda leitura por LLM: definir `ANTHROPIC_API_KEY` (e, se quiser, `LLM_MODEL`). **Nunca foi executada com a API real.**

## Como revisar
Na aba Revisao, digite o valor olhando o recorte (o valor extraído não aparece nessa aba).
`preco_liberado`, na aba Precos, só é preenchido depois disso. Só essa coluna vai para o ERP.
`preco_vigente` é uma proposta das regras, não um preço aprovado.
Linhas em revisão sem preço ("—") não precisam de valor: anote a decisão.

## Fluxo
```mermaid
flowchart LR
  A[PDF recebido] --> B{Tem texto?}
  B -- sim --> C[Regras: pdfplumber]
  B -- não --> D[OCR: Tesseract]
  A -.-> L[IA: LLM multimodal, opcional]
  C --> V[Validações]
  D --> V
  L -.-> V
  V -- sem alerta --> H[Aprovação humana do lote]
  V -- exceção --> R[Revisão humana às cegas] --> H
  H --> E[Carga versionada no ERP - fora do protótipo]
```

## Limitações
- Regras ajustadas e testadas em **um único PDF**. Outro layout provavelmente exigirá ajuste.
- Os leitores de layout são específicos (matriz, lista, cartões). É onde o LLM deve ajudar.
- Gabarito transcrito por assistente de IA; falta conferência humana independente.
- A cobertura conta apenas valores com centavos; valor sem centavos perdido não seria contado.
- Sem comparação com a edição anterior (não temos a nº 26).
- Não há carga no ERP, controle de acesso nem trilha de auditoria do revisor.
