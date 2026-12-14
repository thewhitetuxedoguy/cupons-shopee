"""Teste temporário: olhar a estrutura das páginas candidatas."""
import re, sys
sys.path.insert(0, "coletor")
import coletar
URLS = {
    "promobit": "https://www.promobit.com.br/cupons/loja/shopee/",
    "buscape": "https://www.buscape.com.br/cupom-de-desconto/shopee-16067",
    "zoom": "https://www.zoom.com.br/cupom-de-desconto/shopee",
    "catraca": "https://catracalivre.com.br/economize/cupom-de-desconto-shopee/",
    "tecmundo": "https://www.tecmundo.com.br/produto/404531-cupom-shopee.htm",
}
def ctx(html, i, a=700, b=500):
    return re.sub(r"\s+", " ", html[max(0, i-a):i+b])
for nome, url in URLS.items():
    print("=" * 20, nome)
    html = coletar.baixar(url, tentativas=1)
    attrs = sorted(set(re.findall(r'\b(data-[\w-]*(?:code|coupon|cupom|voucher)[\w-]*)=', html, re.I)))
    keys = sorted(set(re.findall(r'"(\w*(?:[Cc]ode|[Cc]oupon|[Cc]upom|[Vv]oucher)\w*)"\s*:', html)))
    print("atributos", attrs[:20]); print("chaves", keys[:40])
    print("scripts json", re.findall(r'<script[^>]+(?:id="__NEXT_DATA__"|type="application/(?:ld\+)?json")[^>]*>', html)[:5])
    alvo = {"promobit": "15B4CK75UP", "zoom": "DESCUBRAJJ"}.get(nome)
    if alvo:
        i = html.find(alvo); print("contexto", ctx(html, i, 1500, 1200))
    else:
        for m in list(re.finditer(r"Shopee", html))[40:42]:
            print("trecho", ctx(html, m.start(), 300, 300))
        i = html.find("OFF")
        if i >= 0: print("OFF:", ctx(html, i, 400, 400))
