"""Gabarito transcrito pelo assistente de IA olhando as imagens renderizadas das páginas
(valores COMO IMPRESSOS). Falta conferência humana independente."""
G = ["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Couro"]
MATRIZ = """
JAT-01 9870 10540 11620 12380 15900
JAT-02 12950 1389 15210 16240 20850
JAT-03 17480 18750 20530 21920 28140
CAM-01 4290 4580 5040 — 7490
ING-01 3690 3940 4340 4630 5950
ING-02 3150 3360 3700 3950 5080
ARO-01 6120 6540 7200 7690 9880
IPE-01 5980 6390 7040 7510 consulta
IPE-02 4870 5200 5730 6110 7860
IPE-03 6640 7090 7810 8340 10720
IPE-04 2380 2540 2800 2990 3840
PER-01 8640 9230 10170 10860 13960
PER-02 10980 11730 12920 13800 17730
SEI-01 1240 1320 1460 1560 2010
SEI-02 1690 1800 1990 2120 2730
JUC-01 5290 5640 6180 — 7350
"""
# demais: código, fim do nome da variação, valor impresso vigente
LISTA = [("BAS-180", "Freijó", 6850), ("BAS-180", "Nogueira", 7320), ("BAS-180", "Laca off-white", 6240),
         ("BAS-220", "Freijó", 8190), ("BAS-220", "Nogueira", 8760), ("BAS-220", "Laca off-white", 7450),
         ("SAL-01", "Freijó, tecido Grade 1", 1890), ("SAL-01", "Freijó, tecido Grade 2", 2040),
         ("SAL-01", "Freijó, couro", 2380), ("SAL-01", "Nogueira, tecido Grade 1", 1990),
         ("SAL-01", "Nogueira, tecido Grade 2", 2140), ("SAL-01", "Nogueira, couro", 2480),
         ("QUA-45", "Mármore branco", 2480), ("QUA-45", "Mármore Marquina", 2690), ("QUA-45", "Travertino", 2350),
         ("ALE-65", "Freijó", 1390), ("ALE-65", "Preto fosco", 1480), ("ALE-75", "Freijó", 1720),
         ("ALE-75", "Preto fosco", 1560), ("ARD-160", "Freijó", 5980), ("ARD-160", "Nogueira", 6420),
         ("ARD-160", "Laca colorida", "consulta"), ("CAL-01", "Freijó", 3780), ("CAL-01", "Travertino", 4250)]


def esperado():
    out = {}
    for row in MATRIZ.split("\n"):
        if row:
            code, *vals = row.split()
            for g, v in zip(G, vals):
                out[(code, g)] = v if v in ("—", "consulta") else float(v)
    out.update({(c, v): (p if p == "consulta" else float(p)) for c, v, p in LISTA})
    return out
