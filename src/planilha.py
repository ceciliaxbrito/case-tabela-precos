import io
import re
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image

from .extrair import DPI

HEAD = PatternFill("solid", fgColor="1F4E4A")
INPUT = PatternFill("solid", fgColor="FFF2CC")
MONEY = '#,##0.00'
COLS = ["codigo", "produto", "variacao", "medidas", "preco_vigente", "preco_impresso", "preco_promocional",
        "validade", "status", "pagina", "metodo", "texto_evidencia", "alertas", "requer_revisao",
        "preco_liberado"]
FONT = Font(name="Arial", size=10)


def sheet(ws, header, widths):
    ws.append(header)
    for c, w in zip(ws[1], widths):
        c.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    ws.freeze_panes = "A2"


def style(ws):
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = FONT
            c.alignment = Alignment(vertical="top", wrap_text=True)


def crop(images, it):
    k = DPI / 72
    img = images[it.pagina - 1]
    box = lambda b: img.crop(tuple(int(max(v, 0) * k) for v in b))
    part = box(it.bbox)
    if it.header_bbox:
        head = box(it.header_bbox)
        joined = Image.new(
            "RGB", (part.width, head.height + part.height), "white")
        joined.paste(head, (0, 0))
        joined.paste(part, (0, head.height))
        part = joined
    w = 620
    part = part.resize((w, int(part.height * w / part.width)))
    buf = io.BytesIO()
    part.save(buf, "PNG")
    buf.seek(0)
    return XLImage(buf), part.height


def write(path, items, meta, images):
    wb = Workbook()
    p = wb.active
    p.title = "Precos"
    sheet(p, COLS, [10, 24, 40, 18, 14, 14, 14, 12, 13, 8, 9, 14, 48, 10, 15])
    r_ws = wb.create_sheet("Revisao")
    sheet(r_ws, ["codigo", "produto", "variacao", "pagina", "motivo", "recorte_da_pagina",
                 "valor_digitado", "revisor", "data", "decisao"], [10, 22, 34, 8, 34, 90, 15, 16, 12, 14])
    dv = DataValidation(type="decimal", operator="greaterThan", formula1="0", showErrorMessage=True,
                        error="Digite um número maior que zero")
    r_ws.add_data_validation(dv)
    rr = 1
    for n, it in enumerate(items, 2):
        if it.revisar:
            rr += 1
            # revisão cega: o valor extraído não aparece nesta aba
            motivo = "; ".join(re.sub(r"(passa a) [\d.,]+", r"\1 outro valor", a) for a in it.alertas)
            r_ws.append([it.codigo, it.produto, it.variacao, it.pagina, motivo])
            img, h = crop(images, it)
            r_ws.add_image(img, f"F{rr}")
            r_ws.row_dimensions[rr].height = max(h * 0.75 + 6, 48)
            for col in "GHIJ":
                r_ws[f"{col}{rr}"].fill = INPUT
            dv.add(f"G{rr}")
            released = f'=IF(ISNUMBER(Revisao!G{rr}),Revisao!G{rr},"")'
        else:
            released = f'=IF(ISNUMBER(E{n}),E{n},"")'
        p.append([it.codigo, it.produto, it.variacao, it.medidas, it.preco_vigente, it.preco_impresso,
                  it.preco_promocional, it.validade, it.status, it.pagina, it.metodo,
                  it.texto + (f" (riscado {it.riscado})" if it.riscado else ""),
                  "; ".join(it.alertas), "sim" if it.revisar else "não", released])
        for col in "EFGO":
            p[f"{col}{n}"].number_format = MONEY
    p.auto_filter.ref = f"A1:O{len(items)+1}"

    c = wb.create_sheet("Condicoes")
    sheet(c, ["item", "texto"], [22, 110])
    c.append(["Vigência", meta.get("vigencia", "")])
    for num_, t in meta["condicoes"]:
        c.append([f"Condição {num_}", t])
    for g, t in meta["grades"].items():
        c.append([g, t])
    for page, t in meta["errata"]:
        c.append([f"Errata (pág. {page})", t])
    c.append(["Aviso", "IPI, desconto e COM não são aplicados aos preços. Decisão de Fiscal/Comercial."])

    s = wb.create_sheet("Resumo")
    sheet(s, ["indicador", "valor"], [46, 70])
    last = len(items) + 1
    rows = [("Linhas produto × variação", f"=COUNTA(Precos!A2:A{last})"),
            ("Com preço", f"=COUNT(Precos!E2:E{last})"),
            ("Indisponíveis", f'=COUNTIF(Precos!I2:I{last},"indisponivel")'),
            ("Sob consulta", f'=COUNTIF(Precos!I2:I{last},"sob_consulta")'),
            ("Enviadas à revisão", f'=COUNTIF(Precos!N2:N{last},"sim")'),
            ("% enviado à revisão", "=B6/B2"),
            ("Preços liberados para carga", f"=COUNT(Precos!O2:O{last})"),
            ("Segunda leitura por LLM", meta["llm"]),
            ("Errata não aplicada", str(meta["errata_pendente"] or "nenhuma"))]
    for pg in meta["paginas"]:
        ok = pg["precos_na_pagina"] == pg["precos_contabilizados"]
        rows.append((f"Cobertura pág. {pg['pagina']} ({pg['metodo']})",
                     f"{'OK' if ok else 'FALHOU'}: {pg['precos_contabilizados']} de {pg['precos_na_pagina']} "
                     "valores no formato R$ contabilizados"))
    for r in rows:
        s.append(list(r))
    s["B7"].number_format = "0.0%"
    for ws in (p, r_ws, c, s):
        style(ws)
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToHeight = 0
    wb.save(path)
