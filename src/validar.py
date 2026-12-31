"""Regras de negócio. Nunca alteram o preço impresso; só aplicam o que o próprio documento manda
(errata, promoção) e sinalizam o resto para revisão."""
import re
from collections import defaultdict
from statistics import median

from .extrair import DATE, MONEY_STRICT, num


def apply_errata(items, errata):
    pending = []
    for page, note in errata:
        code = re.search(r"[A-Z]{3}-\d+", note)
        low = note.lower()
        targets = []
        if code:
            for it in items:
                if it.codigo != code.group(0):
                    continue
                key = it.grupo or it.variacao.split(" | ")[-1]
                if key and re.search(r"\b" + re.escape(key.lower()) + r"\b", low):
                    targets.append(it)
        price = re.search(r"R\$ ([\d.]+,\d{2})", note)
        date = re.search(DATE, note)
        if not targets:
            pending.append((page, note))
            continue
        for it in targets:
            if price and date and "depois de" in low:
                it.preco_futuro = num(price.group(1))
                it.validade = it.validade or date.group(1)
                it.flag(f"errata: após {date.group(1)} passa a {price.group(1)}")
            elif price:
                it.preco_vigente = num(price.group(1))
                it.metodo = "errata"
                it.flag(f"errata da página {page} substitui o valor impresso")
            elif date and "sai de linha" in low:
                it.validade = date.group(1)
                it.flag(f"sai de linha em {date.group(1)}")
            else:
                it.flag("correção não interpretada: " + note)
    return pending


def validate(items):
    for it in items:
        if it.preco_vigente is None:
            it.preco_vigente = it.preco_promocional or it.preco_impresso
        if it.preco_impresso is not None and it.texto and not MONEY_STRICT.match(it.texto):
            it.flag("formato fora do padrão (sem centavos)")
        if it.metodo == "OCR" or (it.metodo == "errata" and it.header_bbox is None):
            it.flag("página escaneada: conferir")

    groups = defaultdict(list)
    for it in items:
        if it.preco_impresso is not None:
            groups[(it.pagina, it.codigo)].append(it)
    for g in groups.values():
        if len(g) >= 3:
            for it in g:
                others = median(o.preco_impresso for o in g if o is not it)
                if not 0.5 * others <= it.preco_impresso <= 2 * others:
                    it.flag("valor muito diferente dos demais do mesmo código")
        # hipótese a confirmar com Compras: grade maior não custa menos
        grades = sorted((i for i in g if i.grupo.startswith("Grade")), key=lambda i: i.grupo)
        for a, b in zip(grades, grades[1:]):
            if b.preco_impresso < a.preco_impresso:
                b.flag("ordem entre grades quebrada")

    seen = set()
    for it in items:
        k = (it.codigo, it.variacao)
        if k in seen:
            it.flag("linha duplicada")
        seen.add(k)
