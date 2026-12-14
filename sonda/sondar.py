"""Teste temporário: baixa páginas candidatas a fonte e guarda o HTML para análise."""
import os, sys, urllib.request
sys.path.insert(0, "coletor")
import coletar
URLS = {
    "promobit": "https://www.promobit.com.br/cupons/loja/shopee/",
    "picodi": "https://www.picodi.com/br/shopee",
    "buscape": "https://www.buscape.com.br/cupom-de-desconto/shopee-16067",
    "zoom": "https://www.zoom.com.br/cupom-de-desconto/shopee",
    "cartacapital": "https://www.cartacapital.com.br/cupons/cashback/shopee",
    "catraca": "https://catracalivre.com.br/economize/cupom-de-desconto-shopee/",
    "tecmundo": "https://www.tecmundo.com.br/produto/404531-cupom-shopee.htm",
    "discoup": "https://www.discoup.com/br/ofertas-cupom-de-desconto-shopee.html",
    "meliuz2": "https://www.meliuz.com.br/desconto/shopee",
    "shopee": "https://shopee.com.br/",
}
os.makedirs("sonda/saida", exist_ok=True)
for nome, url in URLS.items():
    try:
        html = coletar.baixar(url, tentativas=1)
        open(f"sonda/saida/{nome}.html", "w", encoding="utf-8").write(html)
        print(f"{nome}: ok {len(html)} chars")
    except Exception as e:
        print(f"{nome}: falhou {e}")
