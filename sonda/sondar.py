"""Teste temporário: baixa páginas candidatas a fonte e mostra o que o coletor acharia nelas."""
import json, re, sys
sys.path.insert(0, "coletor")
import coletar
coletar.ativar("shopee")
URLS = {
    "promobit": "https://www.promobit.com.br/cupons/loja/shopee/",
    "picodi": "https://www.picodi.com/br/shopee",
    "buscape": "https://www.buscape.com.br/cupom-de-desconto/shopee-16067",
    "zoom": "https://www.zoom.com.br/cupom-de-desconto/shopee",
    "catraca": "https://catracalivre.com.br/economize/cupom-de-desconto-shopee/",
    "tecmundo": "https://www.tecmundo.com.br/produto/404531-cupom-shopee.htm",
    "discoup": "https://www.discoup.com/br/ofertas-cupom-de-desconto-shopee.html",
    "meliuz2": "https://www.meliuz.com.br/desconto/shopee",
}
CONHECIDOS = ["MEGA100", "GANHE20", "99N4SH0", "OFERTAS10", "QUERO10", "APROVEITA50", "OFF30", "3U4M0C0MPR4R", "70D3D3SC0NT0"]
RX_JSON = re.compile(r'"(?:code|couponCode|coupon_code|voucherCode|promoCode|codigo|cupom)"\s*:\s*"([A-Za-z0-9]{4,25})"')
for nome, url in URLS.items():
    print("=" * 20, nome)
    try:
        html = coletar.baixar(url, tentativas=1)
    except Exception as e:
        print("falhou", e); continue
    print("tamanho", len(html))
    try:
        of = coletar.ofertas_da_fonte(nome, html)
        print("coletor achou", len(of), ":", [(o["code"], o.get("off"), o.get("pct"), o.get("min"), o.get("k")) for o in of][:60])
    except Exception as e:
        print("erro no coletor", e)
    js = sorted(set(RX_JSON.findall(html)))
    print("códigos em JSON", len(js), js[:60])
    for c in CONHECIDOS:
        i = html.find(c)
        if i >= 0:
            print("conhecido", c, "|", re.sub(r"\s+", " ", html[max(0, i-160):i+80]))
    m = re.search(r"(atualizad[oa][^<]{0,60}\d{1,2}/\d{1,2}/\d{2,4}[^<]{0,20})", html, re.I)
    if m: print("data:", m.group(1))
