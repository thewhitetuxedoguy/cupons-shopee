"""Teste temporário: o que o coletor acharia nas páginas de cupons da Sephora."""
import sys
sys.path.insert(0, "coletor")
import coletar
coletar.LOJAS["sephora"] = {
    "nome": "Sephora", "pagina": "x.html", "dados": "x.json",
    "fontes": {
        "cuponomia": ["Cuponomia", "https://www.cuponomia.com.br/desconto/sephora"],
        "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-sephora"],
        "meliuz": ["Méliuz", "https://www.meliuz.com.br/desconto/cupom-sephora"],
        "meliuz2": ["Méliuz 2", "https://www.meliuz.com.br/desconto/sephora"],
        "promobit": ["Promobit", "https://www.promobit.com.br/cupons/loja/sephora/"],
    },
    "categorias": [], "outras": r"casas\s+bahia|\btemu\b|amazon|magalu|shopee|shein|mercado\s+livre|aliexpress|americanas|boticário|natura|época|beleza\s+na\s+web",
    "regras": "", "codigos_mistos": True, "faixas": True,
}
coletar.ativar("sephora")
coletar.DEPURAR = True
for chave, (nome, url) in coletar.FONTES.items():
    print("=" * 20, chave, url)
    try:
        html = coletar.baixar(url, tentativas=1)
    except Exception as e:
        print("falhou", e); continue
    print("tamanho", len(html))
    of = coletar.ofertas_da_fonte(chave, html)
    print("ACHOU", len(of))
    for o in of:
        print("  ->", o["id"], o.get("off"), o.get("pct"), o.get("min"), o.get("cap"), o.get("k"), o.get("ends"))
