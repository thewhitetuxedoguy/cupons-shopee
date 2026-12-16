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
coletar.ativar("shopee")
coletar.SAIDA = os.path.join(tmp, "docs", "index.html")
coletar.DADOS = os.path.join(tmp, "docs", "dados.json")
cat = coletar.coletar_loja()
coletar.salvar(cat, coletar.LOJA, coletar.SAIDA, coletar.DADOS)
d = json.load(open(coletar.DADOS, encoding="utf-8"))
por = {o["id"]: o for o in d["offers"]}
print(json.dumps({k: por[k] for k in ["CUPONOMIA1212PB", "40OFFD4SH0", "CUPOM80", "L0REIMPROT4", "C0M3C0U01212"] if k in por}, ensure_ascii=False, indent=1))
ativo = lambda o: o.get("listed") is not False and o.get("checked") == d["date"]
assert not ("cuponomia" in por.get("BRASIL20", {}).get("src", []) and ativo(por["BRASIL20"])), "expirado entrou"
assert not ("pelando" in por.get("NATALBR50", {}).get("src", []) and ativo(por["NATALBR50"])), "expirado entrou"
assert por["CUPONOMIA1212PB"]["pct"] == 30 and por["CUPONOMIA1212PB"]["cap"] == 45
assert por["L0REIMPROT4"]["k"] == "cash"
assert por["CUPOM80"]["cat"] == "Automotivo"
assert sorted(por["40OFFD4SH0"]["src"]) == ["cuponomia", "pelando"]
assert d["pages"] == ["cuponomia", "pelando", "promobit"]
assert por["15B4CK75UP"]["off"] == 15 and por["15B4CK75UP"]["min"] == 75 and por["15B4CK75UP"]["k"] == "site"
assert por["20B4CK99UP"]["min"] == 99 and por["20B4CK99UP"]["src"] == ["promobit"]
for velho in ("VELHOPB30", "AMZPB10", "PENDPB20"):
    assert velho not in por, velho
print("arquivo:", coletar.SAIDA, "pages:", d["pages"])

# ---- Shein: códigos mistos, SHEIN curto, dois níveis no mesmo código, outra loja ----
coletar.ativar("shein")
coletar.SAIDA = os.path.join(tmp, "docs", "shein.html")
coletar.DADOS = os.path.join(tmp, "docs", "dados-shein.json")
FAKE = {
    "cuponomia": open(os.path.join(AQUI, "paginas", "shein-cuponomia.html"), encoding="utf-8").read(),
}
def falso2(url, tentativas=3):
    for chave, (_, u) in coletar.FONTES.items():
        if u == url and chave in FAKE:
            return FAKE[chave]
    raise RuntimeError("fora do ar (teste)")
coletar.baixar = falso2
cat = coletar.coletar_loja()
coletar.salvar(cat, coletar.LOJA, coletar.SAIDA, coletar.DADOS)
por = {o["id"]: o for o in cat["offers"]}
print(sorted(por))
assert por["SHEINEG~15"]["min"] == 0 and por["SHEINEG~20"]["min"] == 300 and por["SHEINEG~20"]["cap"] == 200, por.get("SHEINEG~20")
assert por["SHEINEG~20"]["code"] == "SHEINEG"
assert "CuponomiaONLY2026~15" in por
assert por["Cuponomia152026"]["off"] == 15 and por["Cuponomia152026"]["min"] == 100
assert por["FIRST1"]["off"] == 12
assert "THIAGORODRIGO" not in por and "RIACHU12" not in por
assert "26SHEIN77" not in por, "expirado entrou"
assert "Shein" in open(coletar.SAIDA, encoding="utf-8").read()

# ---- Mercado Livre: teto em "limitado a R$ 20 de desconto", "a menos", outra loja ----
coletar.ativar("mercadolivre")
coletar.SAIDA = os.path.join(tmp, "docs", "mercadolivre.html")
coletar.DADOS = os.path.join(tmp, "docs", "dados-mercadolivre.json")
FAKE = {"cuponomia": open(os.path.join(AQUI, "paginas", "ml-cuponomia.html"), encoding="utf-8").read(),
        "thiago": open(os.path.join(AQUI, "paginas", "ml-thiago.html"), encoding="utf-8").read()}
cat = coletar.coletar_loja()
coletar.salvar(cat, coletar.LOJA, coletar.SAIDA, coletar.DADOS)
por = {o["id"]: o for o in cat["offers"]}
print(sorted(por))
assert por["MELHORESOFERTAS"]["pct"] == 12 and por["MELHORESOFERTAS"]["cap"] == 80 and por["MELHORESOFERTAS"]["k"] == "site"
assert por["MODA1212"]["cap"] == 15 and por["MODA1212"]["cat"] == "Moda"
assert por["OFERTINHASML"]["pct"] == 20 and por["OFERTINHASML"]["cap"] == 20 and "off" not in por["OFERTINHASML"]
assert por["MELI21"]["off"] == 20 and por["MELI21"]["min"] == 119 and por["MELI21"]["boundary"] == "inclusive"
assert "SHOPEE10ML" not in por and "VELHOML30" not in por
assert por["MELIGARNIER"]["k"] == "cat", "cupom de marca virou uso geral"
assert por["DARROW20"]["k"] == "cat", "uma fonte diz que é de marca, a outra não: fica o mais cuidadoso"
assert "Mercado Livre" in open(coletar.SAIDA, encoding="utf-8").read()

# ---- AliExpress: código de 4 letras, "de economia", níveis em reais ----
coletar.ativar("aliexpress")
coletar.SAIDA = os.path.join(tmp, "docs", "aliexpress.html")
coletar.DADOS = os.path.join(tmp, "docs", "dados-aliexpress.json")
FAKE = {"cuponomia": open(os.path.join(AQUI, "paginas", "ali-cuponomia.html"), encoding="utf-8").read()}
cat = coletar.coletar_loja()
coletar.salvar(cat, coletar.LOJA, coletar.SAIDA, coletar.DADOS)
por = {o["id"]: o for o in cat["offers"]}
print(sorted(por))
assert por["TDP1"]["off"] == 12 and por["TDP1"]["min"] == 95
assert por["TDP3"]["off"] == 45 and por["TDP5"]["min"] == 1420
assert [por["WOBR03~R%d" % v]["min"] for v in (15, 35, 65)] == [110, 280, 545]
assert "SHEIN20X" not in por and "OLD9" not in por
assert not [i for i in por if i.startswith("TDP3~")], "série de níveis num código que já aparece sozinho"
assert por["TDP3"]["off"] == 45 and por["TDP3"]["min"] == 350
assert por["BRAE9"]["min"] == 4400 and por["BRAE9"]["off"] == 500
assert "AliExpress" in open(coletar.SAIDA, encoding="utf-8").read()
print("ok")

# ---- Sephora: níveis em "pedidos de R$ X ou mais", primeira compra e app, brindes fora ----
coletar.ativar("sephora")
t = "Compre produtos da marca e garanta desconto de R$ 50 em pedidos de R$ 299 ou mais e R$ 100 a partir de R$ 399 na Sephora. Cupom LANEIGE50"
niv = coletar.faixas(t, coletar.analisar_bloco(t))
assert [(o["off"], o["min"]) for o in niv] == [(50, 299), (100, 399)] and niv[0]["cat"] == "Itens selecionados", niv
o = coletar.analisar_bloco("Cupom Sephora no app com 10% OFF APPSEPHORA10. Ganhe 10% de desconto na primeira compra do novo App.")
assert o["cat"] == "Primeira compra", o
pag = "<html><body><div><p>Garanta 5% de desconto com cupom Sephora MEUBRINDE</p><p>Miniatura de luxo de brinde em compras a partir de R$349.</p></div><div><p>R$40 OFF com cupom Sephora MELIUZ40</p><p>R$40 OFF nas compras do site acima de R$429.</p></div></body></html>"
ids = [o["id"] for o in coletar.ofertas_da_fonte("meliuz", pag)]
assert ids == ["MELIUZ40"], ids
print("sephora ok")

# ---- Amazon: títulos curtos do Thiago Rodrigo, Prime, primeira compra, categorias ----
coletar.ativar("amazon")
pag = ("<html><body>"
       "<div><h3>Cupom de R$ 20 na Primeira Compra na Amazon</h3><p>Compre R$ 60 ou mais em seu primeiro pedido com a Amazon e tenha vinte reais a menos.</p><span>Cupom CHEGUEI20</span></div>"
       "<div><h3>Cupom Amazon de Natal dá R$ 20 OFF para Membros Prime</h3><p>Garanta a economia em compras a partir de R$ 60. Somente para membros Amazon Prime.</p><span>Cupom NATALPRIME20</span></div>"
       "<div><h3>20% OFF</h3><p>Economize 20% aplicando cupom Amazon 20% de desconto em Raquetes de Tênis.</p><span>TENIS20</span></div>"
       "<div><h3>Até 60% em Achados Aleatórios da Amazon</h3><p>Promoção Relâmpago Ver Cupom na Amazon</p></div>"
       "<div><h3>R$ 1.000 de volta na Amazon</h3><p>iPhone com R$ 1.000 de volta. Cupom DEVOLTA1000</p></div>"
       "<div><h3>10% OFF</h3><p>10% de desconto no Mercado Livre com cupom MELIDEZ10</p></div>"
       "</body></html>")
por = {o["id"]: o for o in coletar.ofertas_da_fonte("thiago", pag)}
print(sorted(por))
assert por["CHEGUEI20"]["off"] == 20 and por["CHEGUEI20"]["min"] == 60 and por["CHEGUEI20"]["cat"] == "Primeira compra", por["CHEGUEI20"]
assert por["NATALPRIME20"]["cat"] == "Assinantes Prime" and por["NATALPRIME20"]["min"] == 60
assert por["TENIS20"]["cat"] == "Esporte"
assert "DEVOLTA1000" not in por and "MELIDEZ10" not in por
assert "Amazon" in coletar.gerar_pagina({"date": "2026-12-16", "sources": coletar.FONTES, "offers": [], "review": None, "pages": [], "status": {}})
print("amazon ok")
