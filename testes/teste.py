"""Teste local: lê páginas de exemplo em testes/paginas e simula uma fonte fora do ar."""
import os, sys, json, shutil, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "coletor"))
import coletar

tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, "docs"))
shutil.copy(coletar.DADOS, os.path.join(tmp, "docs", "dados.json"))
coletar.SAIDA = os.path.join(tmp, "docs", "index.html")
coletar.DADOS = os.path.join(tmp, "docs", "dados.json")

def falso(url, tentativas=3):
    for chave, (_, u) in coletar.FONTES.items():
        if u == url:
            f = os.path.join(AQUI, "paginas", chave + ".html")
            if os.path.exists(f):
                return open(f, encoding="utf-8").read()
            raise RuntimeError("fora do ar (teste)")
coletar.baixar = falso
coletar.main()
d = json.load(open(coletar.DADOS, encoding="utf-8"))
por = {o["id"]: o for o in d["offers"]}
print(json.dumps({k: por[k] for k in ["CUPONOMIA1212PB", "40OFFD4SH0", "CUPOM80", "L0REIMPROT4", "C0M3C0U01212"] if k in por}, ensure_ascii=False, indent=1))
assert "cuponomia" not in por.get("BRASIL20", {}).get("src", []), "expirado entrou"
assert "pelando" not in por.get("NATALBR50", {}).get("src", []), "expirado entrou"
assert por["CUPONOMIA1212PB"]["pct"] == 30 and por["CUPONOMIA1212PB"]["cap"] == 45
assert por["L0REIMPROT4"]["k"] == "cash"
assert por["CUPOM80"]["cat"] == "Automotivo"
assert sorted(por["40OFFD4SH0"]["src"]) == ["cuponomia", "pelando"]
assert d["pages"] == ["cuponomia", "pelando"]
print("arquivo:", coletar.SAIDA, "pages:", d["pages"])
print("ok")
