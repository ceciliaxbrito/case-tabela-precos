"""Extração determinística: pdfplumber nas páginas com texto, Tesseract nas escaneadas.
Regras por layout (matriz, lista, cartões, errata). Nenhum código de produto ou preço é fixado aqui."""
import re
from dataclasses import dataclass, field

import pdfplumber
import pytesseract
from pdf2image import convert_from_path

DPI = 300
CODE = re.compile(r"^[A-Z]{3}-\d+$")
MONEY = re.compile(r"^\d{1,3}(\.\d{3})*(,\d{2})?$")
MONEY_STRICT = re.compile(r"^\d{1,3}(\.\d{3})*,\d{2}$")
DATE = r"(\d{2}/\d{2}/\d{4})"
DASHES = {"—", "–", "-"}


@dataclass
class Item:
    codigo: str
    produto: str
    variacao: str
    medidas: str
    pagina: int
    metodo: str
    texto: str                      # como está impresso
    status: str = "ok"              # ok | indisponivel | sob_consulta | ilegivel
    grupo: str = ""                 # coluna de preço (Grade 1, Couro...), se houver
    preco_impresso: float | None = None
    preco_vigente: float | None = None
    preco_promocional: float | None = None
    validade: str = ""
    preco_futuro: float | None = None
    riscado: str = ""
    bbox: tuple = (0, 0, 0, 0)
    header_bbox: tuple | None = None
    alertas: list = field(default_factory=list)
    revisar: bool = False

    def flag(self, msg):
        if msg not in self.alertas:
            self.alertas.append(msg)
        self.revisar = True


def num(s):
    return float(s.replace(".", "").replace(",", "."))


def lines_of(words, tol=5.5):
    out = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if out and abs(w["top"] - out[-1][-1]["top"]) <= tol:
            out[-1].append(w)
        else:
            out.append([w])
    return [sorted(l, key=lambda w: w["x0"]) for l in out]


def text(ws):
    return " ".join(w["text"] for w in ws).strip()


def ocr_words(img):
    d = pytesseract.image_to_data(img, lang="por", config="--psm 6", output_type=pytesseract.Output.DICT)
    k = 72 / DPI
    return [dict(text=t.strip(), x0=d["left"][i] * k, x1=(d["left"][i] + d["width"][i]) * k,
                 top=d["top"][i] * k, bottom=(d["top"][i] + d["height"][i]) * k)
            for i, t in enumerate(d["text"]) if t.strip()]


def header_columns(line):
    """Colunas a partir da linha de cabeçalho que começa em 'Código'."""
    cols = {}
    for i, w in enumerate(line):
        t = w["text"]
        if t in ("Código", "Produto", "Configuração", "Medidas", "Acabamento", "Preço", "Couro"):
            cols[t] = (w["x0"], w["x1"])
        elif t == "Grade" and i + 1 < len(line):
            cols[f"Grade {line[i+1]['text']}"] = (w["x0"], line[i + 1]["x1"])
    return cols


def parse_tables(words, page, method, width, state, fabrics):
    """Matriz por grade ou lista código/acabamento/preço."""
    lines = lines_of(words)
    heads = [i for i, l in enumerate(lines) if {"Código", "Produto"} <= {w["text"] for w in l}]
    items = []
    for n, h in enumerate(heads):
        cols = header_columns(lines[h])
        end = heads[n + 1] if n + 1 < len(heads) else len(lines)
        matrix = [c for c in cols if c.startswith("Grade") or c == "Couro"]
        price_cols = matrix or ["Preço"]
        if not matrix and not {"Preço", "Acabamento"} <= set(cols):
            continue  # cabeçalho não reconhecido: a checagem de cobertura acusa a perda
        hb = (0, lines[h][0]["top"] - 4, width, max(w["bottom"] for w in lines[h]) + 4)
        first_price = min(cols[c][0] for c in price_cols) - 25
        next_after_product = cols.get("Configuração", cols.get("Medidas"))[0]
        meas_end = cols["Acabamento"][0] if "Acabamento" in cols else first_price
        cur = None
        for l in lines[h + 1:end]:
            code = next((w for w in l if CODE.match(w["text"]) and w["x0"] < cols["Produto"][0]), None)

            def between(a, b):
                return text([w for w in l if a - 6 <= w["x0"] < b - 6 and re.search(r"\w|Ø|×", w["text"])])

            if code:
                name = between(cols["Produto"][0], next_after_product)
                prefix = code["text"].split("-")[0]
                inherited_ok = True
                if name:
                    state["names"][prefix] = name
                else:
                    name = state["names"].get(prefix, "")
                    inherited_ok = bool(name)
                cur = dict(codigo=code["text"], produto=name, medidas=between(cols["Medidas"][0], meas_end),
                           config=between(cols["Configuração"][0], cols["Medidas"][0]) if "Configuração" in cols else "",
                           ok=inherited_ok, last_top=l[0]["top"])
            if not cur or (matrix and not code):
                continue
            cells = [w for w in l if w["x0"] >= first_price]
            if not any(MONEY.match(w["text"]) or w["text"] in DASHES or w["text"] == "sob" for w in cells):
                continue
            # linha sem código (continuação de lista): precisa de valor completo e estar logo abaixo
            if not code and not (any(MONEY_STRICT.match(w["text"]) for w in cells)
                                 and l[0]["top"] - cur["last_top"] < 40):
                continue
            cur["last_top"] = l[0]["top"]
            top, bottom = min(w["top"] for w in l) - 6, max(w["bottom"] for w in l) + 8
            found = {}
            for w in cells:
                if not (MONEY.match(w["text"]) or w["text"] in DASHES or w["text"] == "sob"):
                    continue
                cx = (w["x0"] + w["x1"]) / 2
                col = min(price_cols, key=lambda c: abs(cx - sum(cols[c]) / 2))
                found[col] = w["text"]
            acab = "" if matrix else text([w for w in l if cols["Acabamento"][0] - 6 <= w["x0"] < first_price
                                            and re.search(r"\w", w["text"])])
            for col in price_cols:
                raw = found.get(col, "")
                label = f"{col} ({fabrics[col]})" if col in fabrics else col
                var = " | ".join(x for x in (cur["config"], label if matrix else acab) if x)
                it = Item(cur["codigo"], cur["produto"], var, cur["medidas"], page, method, raw,
                          grupo=col if matrix else "", bbox=(0, top, width, bottom), header_bbox=hb)
                if raw in DASHES:
                    it.status = "indisponivel"
                elif raw == "sob":
                    it.status, it.texto = "sob_consulta", "sob consulta"
                elif MONEY.match(raw):
                    it.preco_impresso = num(raw)
                else:
                    it.status = "ilegivel"
                    it.flag("célula vazia ou ilegível")
                if not cur["ok"]:
                    it.flag("nome do produto não identificado")
                items.append(it)
    return items


def parse_cards(pg, words, page, method):
    """Cartões em colunas (rótulo ..... R$ valor) e quadro de correções."""
    items, errata = [], []
    strikes = [o for o in pg.lines + [r for r in pg.rects if r["height"] < 1.5] if o["width"] > 10]
    boxes = [r for r in pg.rects if r["height"] > 40]
    for r in sorted(boxes, key=lambda r: (r["x0"], r["top"])):
        ws = [w for w in words if r["x0"] <= w["x0"] < r["x1"] and r["top"] <= w["top"] < r["bottom"]]
        ls = lines_of(ws)
        if not ls:
            continue
        if "Correç" in text(ls[0]):
            for l in ls[1:]:
                t = text(l)
                if t.startswith(("•", "(cid:127)")):
                    errata.append(re.sub(r"^(•|\(cid:127\))\s*", "", t))
                elif errata:
                    errata[-1] += " " + t
            continue
        title, code, desc, card = text(ls[0]), None, "", []
        for l in ls[1:]:
            t = text(l)
            if CODE.match(l[0]["text"]):
                code = l[0]["text"]
                desc = t[len(code):].strip(" ·")
                continue
            if t.startswith("*"):
                m = re.search(r"até " + DATE, t)
                for it in card:
                    if it.variacao.endswith("*"):
                        it.variacao = it.variacao.rstrip("*")
                        it.validade = m.group(1) if m else ""
                        it.flag("preço promocional com validade" if m else "nota de rodapé sem data")
                continue
            if not code or not ("R$" in t or t.endswith("sob consulta")):
                continue
            label = []
            for w in l:
                if w["text"] == "R$" or w["text"] == "sob" or set(w["text"]) == {"."}:
                    break
                label.append(w["text"])
            prices = [w for w in l if MONEY.match(w["text"]) and w["x0"] > r["x0"] + r["width"] / 2]
            live, struck = [], []
            for w in prices:
                mid = (w["top"] + w["bottom"]) / 2
                hit = any(abs(s["top"] - mid) < 3 and s["x0"] < w["x1"] and s["x1"] > w["x0"] for s in strikes)
                (struck if hit else live).append(w)
            medidas = desc if "×" in desc else ""
            var = " | ".join(x for x in ("" if medidas else desc, text([dict(text=a) for a in label])) if x)
            raw = live[0]["text"] if live else ""
            it = Item(code, title, var, medidas, page, method, raw, bbox=(r["x0"], r["top"], r["x1"], r["bottom"]))
            if t.endswith("sob consulta"):
                it.status, it.texto = "sob_consulta", "sob consulta"
            elif raw:
                it.preco_impresso = num(raw)
            else:
                it.status = "ilegivel"
                it.flag("preço não identificado")
            if struck:
                it.riscado = struck[0]["text"]
                it.preco_promocional, it.preco_impresso = it.preco_impresso, num(it.riscado)
                it.flag("preço riscado com substituto")
            card.append(it)
        items += card
    return items, errata


def parse_conditions(words):
    conds, fabrics, mode = [], {}, None
    for l in lines_of(words):
        t = text(l)
        if t.startswith("Condições gerais"):
            mode = "cond"
        elif t.startswith("Grades de tecido"):
            mode = "grade"
        elif t.startswith("Nesta tabela"):
            mode = None
        elif mode == "cond" and (m := re.match(r"^(\d+)\.\s+(.*)", t)):
            conds.append((m.group(1), m.group(2)))
        elif mode == "grade" and (m := re.match(r"^(Grade \d|Couro)\s+(.*)", t)):
            fabrics[m.group(1)] = m.group(2)
    return conds, fabrics


def extract(pdf_path):
    images = convert_from_path(pdf_path, dpi=DPI)
    items, errata, conds, fabrics, meta = [], [], [], {}, {"paginas": []}
    state = {"names": {}}
    with pdfplumber.open(pdf_path) as pdf:
        for n, pg in enumerate(pdf.pages, 1):
            scanned = len(pg.chars) < 20
            method = "OCR" if scanned else "texto"
            words = ocr_words(images[n - 1]) if scanned else pg.extract_words()
            full = " ".join(w["text"] for w in words)
            if "vigencia" not in meta and (m := re.search(r"[Vv]igência a partir de " + DATE, full)):
                meta["vigencia"] = m.group(1)
            c, f = parse_conditions(words)
            conds += c
            fabrics.update(f)
            got = parse_tables(words, n, method, float(pg.width), state, fabrics)
            if not got:
                got, e = parse_cards(pg, words, n, method)
                errata += [(n, x) for x in e]
            items += got
            money = len(re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}", full))
            used = sum(bool(MONEY_STRICT.match(i.texto)) + bool(i.riscado) for i in got)
            in_errata = sum(len(re.findall(r"R\$ [\d.]+,\d{2}", x)) for p, x in errata if p == n)
            meta["paginas"].append(dict(pagina=n, metodo=method, itens=len(got), precos_na_pagina=money,
                                        precos_contabilizados=used + in_errata))
    meta["condicoes"], meta["grades"] = conds, fabrics
    return items, errata, meta, images
