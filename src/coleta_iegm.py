"""Baixa as notas por município dos Dados abertos do painel IEGM Brasil.

Uso: python3 src/coleta_iegm.py [EXERCICIO] [TRIBUNAL ...]
Padrão: exercício 2025, tribunais TCEMT TCEMS TCMGO TCETO.

Para cada tribunal baixa
  https://iegm.irbcontas.org.br/dados_abertos/<ano>/geral/geral_iegm_<ano>_<TRIB>_municipio.zip
(o arquivo "Geral dos municípios" da seção Dados abertos) e grava
src/data/iegm/IEGM_<TRIB>_<ano>.csv no mesmo formato da exportação do painel
que a página importa (nota e faixa juntas, ex.: "0.51C+").
"""
import csv, io, pathlib, sys, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "data" / "iegm"
BASE = "https://iegm.irbcontas.org.br/dados_abertos/{ano}/geral/geral_iegm_{ano}_{trib}_municipio.zip"
# coluna do painel -> (coluna de nota, coluna de faixa) nos dados abertos
COLS = [("i-Amb", "amb"), ("i-Cidade", "cidade"), ("i-Educ", "educ"), ("i-Fiscal", "fiscal"),
        ("i-GovTI", "gov_ti"), ("i-Saúde", "saude"), ("i-Plan", "plan"), ("IEGM", "egm_municipio")]
HEADER = ["Município", "Tribuntal", "Exercício"] + [c for c, _ in COLS]


def num(s):
    """'0,479000' -> '0.479'; '0,00' -> '0'."""
    s = s.strip().replace(",", ".")
    if not s:
        return ""
    return f"{float(s):.4f}".rstrip("0").rstrip(".")


def baixa(ano, trib):
    url = BASE.format(ano=ano, trib=trib)
    req = urllib.request.Request(url, headers={"User-Agent": "icsmp-coleta/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        nome = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        raw = z.read(nome)
    for enc in ("utf-16", "utf-8-sig", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"codificação desconhecida em {url}")


def converte(texto, ano, trib):
    rows = list(csv.DictReader(io.StringIO(texto), delimiter=";"))
    out = []
    for r in rows:
        r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
        linha = [r["municipio"], r.get("tribunal") or trib, r.get("ano_ref") or ano]
        for _, k in COLS:
            n = num(r.get(f"pct_i{k}", ""))
            linha.append(n + r.get(f"ind_i{k}", "") if n else "")
        out.append(linha)
    out.sort(key=lambda l: l[0])
    return out


def main():
    args = sys.argv[1:]
    ano = args[0] if args else "2025"
    tribs = args[1:] or ["TCEMT", "TCEMS", "TCMGO", "TCETO"]
    OUT.mkdir(parents=True, exist_ok=True)
    for trib in tribs:
        linhas = converte(baixa(ano, trib), ano, trib)
        dest = OUT / f"IEGM_{trib}_{ano}.csv"
        with dest.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows([HEADER] + linhas)
        print(f"{dest.relative_to(ROOT)}: {len(linhas)} municípios")


if __name__ == "__main__":
    main()
