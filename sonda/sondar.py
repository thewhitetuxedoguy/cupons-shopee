"""Teste temporário: outras fontes possíveis da Sephora."""
import sys
sys.path.insert(0, "coletor")
import coletar
coletar.ativar("sephora")
for chave, url in {"cuponation": "https://www.cuponation.com.br/desconto-sephora",
                   "cupomonline": "https://www.cupomonline.com.br/cupom-desconto-sephora/"}.items():
    print("=" * 20, chave)
    try:
        html = coletar.baixar(url, tentativas=1)
    except Exception as e:
        print("falhou", e); continue
    of = coletar.ofertas_da_fonte(chave, html)
    print("tamanho", len(html), "ACHOU", len(of))
    for o in of:
        print("  ->", o["id"], o.get("off"), o.get("pct"), o.get("min"), o.get("k"), o.get("cat"), o.get("ends"))
