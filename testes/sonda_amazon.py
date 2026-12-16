import os, sys, json, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "coletor"))
import coletar
coletar.ativar("amazon")
for chave, (nome, url) in coletar.FONTES.items():
    print("=" * 30, nome, url)
    try:
        pag = coletar.baixar(url)
    except Exception as e:
        print("FALHOU", e); continue
    print("tamanho", len(pag), "couponCode:", pag.count('"couponCode"'))
    if chave == "promobit":
        for t in coletar.RX_CUPOM_JSON.findall(pag)[:25]:
            print("   [json]", t)
    if chave == "thiago":
        txt = coletar.limpa(re.sub(r"<[^>]+>", " ", pag))
        for cod in ["15MARVEL", "DEVOLTA1000", "20PAGINA", "CHEGUEI20", "QUARTANOW", "QUINTANOW", "25MODAPRIME"]:
            i = txt.find(cod)
            print("   [ctx]", cod, i, txt[max(0, i - 450):i + 60] if i >= 0 else "")
    ofs = coletar.ofertas_da_fonte(chave, pag)
    print("OFERTAS", len(ofs))
    for o in ofs:
        print("   ", json.dumps(o, ensure_ascii=False))
