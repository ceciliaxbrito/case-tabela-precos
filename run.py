import sys
from src.extrair import extract
from src.validar import apply_errata, validate
from src.llm import second_pass
from src.planilha import write


def process(pdf):
    items, errata, meta, images = extract(pdf)
    meta["errata_pendente"] = apply_errata(items, errata)
    validate(items)
    meta["llm"] = second_pass(items, images)
    meta["errata"] = errata
    return items, meta, images


if __name__ == "__main__":
    pdf = sys.argv[1] if len(sys.argv) > 1 else "entrada/tabela_exemplo.pdf"
    out = sys.argv[2] if len(sys.argv) > 2 else "saida/precos.xlsx"
    items, meta, images = process(pdf)
    write(out, items, meta, images)
    print(f"{len(items)} linhas | {sum(i.revisar for i in items)} para revisão | LLM: {meta['llm']}")
    for p in meta["paginas"]:
        print(p)
    for i in items:
        if i.revisar:
            print(i.pagina, i.codigo, i.variacao, i.texto, i.alertas)
    if meta["errata_pendente"]:
        print("ERRATA NÃO APLICADA:", meta["errata_pendente"])
