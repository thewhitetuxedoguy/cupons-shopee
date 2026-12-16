#!/usr/bin/env python3
"""Coleta cupons da Shopee e da Shein (Brasil) em sites públicos de cupons e gera as páginas em docs/.

Só usa a biblioteca padrão do Python. Regras de segurança dos dados:
- se uma fonte falha, as outras seguem e a página avisa qual faltou;
- ofertas antigas de uma fonte que falhou continuam, marcadas como "aguardando nova consulta";
- se nenhuma fonte puder ser lida, nada é alterado e o processo termina com erro.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELO = os.path.join(RAIZ, "modelo", "pagina.html")
BRUTO = os.environ.get("SALVAR_BRUTO")
DEPURAR = os.environ.get("DEPURAR") == "1"  # pasta para guardar o HTML lido (depuração)

AGENTE = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
GUARDAR_DIAS = 5      # quanto tempo uma oferta de fonte que falhou continua na página
ARQUIVO_DIAS = 3      # quanto tempo uma oferta que sumiu fica em "Fora das sugestões"

PALAVRAS_NAO_CODIGO = {
    "SHOPEE", "CUPOM", "CUPONS", "FRETE", "GRATIS", "GRÁTIS", "OFF", "PIX", "BRASIL",
    "COPIAR", "VERCUPOM", "DESCONTO", "OFERTA", "OFERTAS", "NOVO", "HOJE", "EXCLUSIVO",
    "VERIFICADO", "CASHBACK", "BLACKFRIDAY", "NATAL", "CODIGO", "CÓDIGO", "ATIVAR",
    "RESGATAR", "SHOPEEPAY", "SPAY", "SPARCELADO", "LIVE", "LIVES", "FULL", "VIP",
    "IPHONE", "SAMSUNG", "XIAOMI", "MOTOROLA", "APPLE", "HTTPS", "HTTP", "WWW",
    "CUPONOMIA", "PELANDO", "MELIUZ", "MÉLIUZ", "CUPONATION", "THIAGORODRIGO",
    "SHEIN", "SHEGLAM", "RIACHUELO", "ROMWE",
    "MERCADO", "LIVRE", "MERCADOLIVRE", "MELI", "MELIPLUS",
    "ALIEXPRESS", "CHOICE",
    "AMAZON", "AMAZONPRIME", "KINDLE", "ALEXA",
}
SECAO_EXPIRADA = re.compile(r"^(cupons?|ofertas?|c[óo]digos?|promo[çc][õo]es)\s+(expirad|encerrad|vencid|esgotad)", re.I)
EXPIRADO = re.compile(r"expirad|esgotad|encerrad|vencid|indispon[ií]vel", re.I)


CATEGORIAS_SHOPEE = [
    ("Automotivo", r"automotiv|auto\s*(e|&)\s*moto|carros?\b|motos?\b|pneus?"),
    ("Moda", r"\bmoda\b|roupas?|calçados?"),
    ("Esporte e lazer", r"esporte"),
    ("Tecnologia", r"tecnologia|eletrônic|celular|smartphone|informática|games?\b"),
    ("Beleza", r"beleza|maquiagem|perfum"),
    ("Casa", r"\bcasa\b|decora|móve(l|is)|construção"),
    ("Supermercado", r"supermercado|mercado\b|bebidas?"),
    ("Pets", r"\bpets?\b"),
    ("Bebê", r"\bbebês?\b"),
    ("Lojas oficiais", r"lojas?\s+oficia"),
    ("Itens Full", r"\bfull\b"),
]
CATEGORIAS_SHEIN = [
    ("Infantil", r"infantil|kids\b|crian[çc]a"),
    ("Moda praia", r"moda\s+praia|biqu[íi]ni|mai[ôo]s?\b|swim"),
    ("Plus size", r"plus\s*size|\bcurve\b"),
    ("Casa", r"\bcasa\b|decora"),
    ("Beleza", r"beleza|maquiagem|sheglam"),
]

CATEGORIAS_ML = [
    # cupons que só valem numa lista de vendedores ("lista #66", "produtos selecionados de vendedores")
    ("Lista de vendedores", r"lista\s*#\s*\d+|vendedor(?:es)?\s+selecionad|sele[çc][ãa]o\s+d[oe]s?\s+vendedor|cupom\s+de\s+vendedor|\bem\s+vendedores\b|selecionados\s+de\s+vendedores"),
    ("Moda", r"\bmoda\b|roupas?|calçados?"),
    ("Beleza", r"beleza|maquiagem|perfum"),
    ("Saúde", r"sa[úu]de|bem[\s-]estar|suplement"),
    ("Tecnologia", r"tecnologia|eletr[ôo]nic|celular|smartphone|inform[áa]tica|games?\b"),
    ("Casa", r"\bcasa\b|decora|m[óo]ve(l|is)|\bconstru"),
    ("Bebês e brinquedos", r"beb[êe]s?\b|brinquedo"),
    ("Esporte", r"esporte"),
    ("Veículos", r"ve[íi]culo|automotiv|\bcarros?\b|\bmotos?\b|pneus?"),
    ("Supermercado", r"supermercado|bebidas?"),
    ("Pets", r"\bpets?\b"),
    ("Assinantes e cartões", r"exclusivo\s+para\s+(?:membros|assinantes)|assinantes|\bcart[ãõ]o(?:es)?\s+(?!de\s+cr[ée]dito\s+ou)"),
    # marca, coleção ou lista sem categoria conhecida: não vale para o site todo
    ("Itens selecionados", r"(?:produtos|itens)\s+(?:[\w&'-]+\s+){0,3}(?:participantes|selecionad|eleg[íi]ve)|\bda\s+marca\b|cole[çc][ãa]o\s+[A-Z]|"
                           r"(?:%|OFF|off)\s+em\s+(?!compras|pedidos|todo|toda|qualquer|itens\s+de|produtos\s+de)[A-ZÀ-Ú][\w&'-]*(?:\s+[A-ZÀ-Ú][\w&'-]*)*\s+no\s+(?:Mercado\s+Livre|Meli)"),
]

CATEGORIAS_SEPHORA = [
    ("Primeira compra", r"primeira\s+compra|primeiro\s+pedido|novos?\s+clientes?|1\s+uso\s+por\s+CPF"),
    ("Só no app", r"s[óo]\s+no\s+app|somente\s+(?:no\s+)?(?:app|aplicativo)|\bno\s+(?:novo\s+)?app\b|compras?\s+(?:pelo|no)\s+app"),
    ("Itens selecionados", r"(?:produtos|itens|marcas)\s+(?:\w+\s+){0,3}selecionad|lista\s+selecionada|da\s+marca|\blaneige\b|l['’]or[ée]al|marcas\s+de\s+luxo"),
]

CATEGORIAS_ALI = [
    ("Novos usuários", r"novos?\s+(?:usu[áa]rios?|clientes?)|primeira\s+compra|primeiro\s+pedido"),
    ("Choice", r"\bchoice\b"),
]

CATEGORIAS_AMAZON = [
    # condições da conta ou do pedido vêm antes das categorias de produto
    ("Primeira compra", r"primeira\s+compra|primeiro\s+pedido|novos?\s+clientes?|1[ªa]\s+compra|primeiro\s+pagamento"),
    ("Assinantes Prime", r"\bprime\b"),
    ("Só no app", r"s[óo]\s+no\s+app|somente\s+(?:no\s+)?(?:app|aplicativo)|exclusivo\s+(?:no|do|para\s+o)\s+app|\bpelo\s+app\b|\bno\s+app\b|aplicativo\s+da\s+amazon"),
    ("Forma de pagamento", r"cart[ãa]o\s+(?:de\s+cr[ée]dito\s+)?amazon|\bnupay\b|cart[ãa]o\s+elo|\belo\b|linha\s+de\s+cr[ée]dito|pagamento\s+(?:via|com|no)\s+pix|\bpix\b"),
    ("Mercado", r"amazon\s+now|supermercado|\bmercado\b(?!\s+livre)|alimentos?|bebidas?|snacks?|frutas?|verduras?|mondelez|smirnoff"),
    ("Livros", r"\blivros?\b|\bkindle\b|e-?books?|\bhqs?\b|mang[áa]s?\b"),
    ("Brinquedos e jogos", r"brinquedos?|\bjogos?\b|colecion[áa]ve|\bgames?\b|videogame|playstation|\bxbox\b|nintendo"),
    ("Esporte", r"esporte|esportiv|nata[çc][ãa]o|\bnadar\b|raquete|bicicleta|\bbikes?\b|fitness|academia|camping"),
    ("Moda e acessórios", r"\bmoda\b|roupas?|lingerie|cal[çc]ados?|t[êe]nis\b(?!\s+de\s+mesa)|bolsas?|carteiras?|rel[óo]gios?|malas?\b|joias?|[óo]culos"),
    ("Beleza", r"beleza|maquiagem|perfum|cosm[ée]tic|cabelo|skin\s*care|dermocosm"),
    ("Eletrônicos", r"eletr[ôo]nic|eletrodom[ée]stic|eletroport[áa]te|\btech\b|tecnologia|c[âa]meras?|fotografia|\bfoto\b|inform[áa]tica|computador|notebook|celular|smartphone|iphone|\becho\b|alexa|fones?\b|\btvs?\b"),
    ("Casa e cozinha", r"\bcasa\b|cozinha|decora[çc]|natalin|presente[áa]ve|cama\b|banho\b|limpeza|organiza[çc]|ventila|panelas?|utens[íi]lios|constru[çc]|ferramentas?|reforma|jardim|m[óo]ve(?:l|is)"),
    ("Automotivo", r"automotiv|\bcarros?\b|\bmotos?\b|pneus?|pe[çc]as\s+automotivas"),
    ("Bebês e pets", r"\bbeb[êe]s?\b|fraldas?|\bbaby\b|\bpets?\b|ra[çc][ãa]o\b"),
    ("Papelaria e música", r"papelaria|escolar|volta\s+[àa]s\s+aulas|instrumentos?|musica(?:is|l)|discos?\s+de\s+vinil|\bvinil\b"),
    # marca, produto ou lista: não vale para o site todo
    ("Itens selecionados", r"selecionad|participantes|eleg[íi]ve|\bda\s+marca\b|\bmarvel\b|samsung|nivea|l['’]or[ée]al|k[ée]rastase|\bcombo\b|compre\s+\d+|\bem\s+(?:um|1)\s+(?:item|produto)|lan[çc]amento"),
]

# Cada loja tem a própria página, os próprios dados e as próprias fontes.
LOJAS = {
    "shopee": {
        "nome": "Shopee",
        "pagina": "index.html",
        "dados": "dados.json",
        "fontes": {
            "cuponomia": ["Cuponomia", "https://www.cuponomia.com.br/desconto/shopee"],
            "pelando": ["Pelando", "https://www.pelando.com.br/cupons-de-descontos/shopee"],
            "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-shopee/"],
            "meliuz": ["Méliuz", "https://www.meliuz.com.br/desconto/cupom-shopee"],
            "promobit": ["Promobit", "https://www.promobit.com.br/cupons/loja/shopee/"],
        },
        "categorias": CATEGORIAS_SHOPEE,
        "outras": r"casas\s+bahia|\btemu\b|aliexpress|amazon|magalu|magazine\s+luiza|mercado\s+livre|shein|americanas",
        "regras": 'Confira o <a href="https://help.shopee.com.br/portal/4/article/166089" target="_blank" rel="noopener noreferrer">regulamento da Shopee</a>.',
        "codigos_mistos": False,
        "faixas": False,
    },
    "shein": {
        "nome": "Shein",
        "pagina": "shein.html",
        "dados": "dados-shein.json",
        "fontes": {
            "cuponomia": ["Cuponomia", "https://www.cuponomia.com.br/desconto/shein"],
            "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-shein"],
            "meliuz": ["Méliuz", "https://www.meliuz.com.br/desconto/cupom-shein"],
        },
        "categorias": CATEGORIAS_SHEIN,
        "outras": r"casas\s+bahia|\btemu\b|aliexpress|amazon|magalu|magazine\s+luiza|mercado\s+livre|shopee|americanas|riachuelo|renner",
        "regras": "As regras de cada cupom aparecem no carrinho da Shein.",
        "codigos_mistos": True,   # a Shein aceita códigos como CuponomiaONLY2026
        "faixas": True,           # "15% sem mínimo ou 20% acima de R$ 300" vira duas ofertas
    },
    "mercadolivre": {
        "nome": "Mercado Livre",
        "pagina": "mercadolivre.html",
        "dados": "dados-mercadolivre.json",
        "fontes": {
            "cuponomia": ["Cuponomia", "https://www.cuponomia.com.br/desconto/mercado-livre"],
            "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-mercado-livre/"],
            "meliuz": ["Méliuz", "https://www.meliuz.com.br/desconto/cupom-desconto-mercado-livre"],
        },
        "categorias": CATEGORIAS_ML,
        "outras": r"casas\s+bahia|\btemu\b|aliexpress|amazon|magalu|magazine\s+luiza|shopee|shein|americanas",
        "regras": "As regras de cada cupom aparecem no carrinho do Mercado Livre.",
        "codigos_mistos": False,
        "faixas": False,
        "marca": r"mercado\s*livre",   # como o nome da loja aparece no texto
    },
    "aliexpress": {
        "nome": "AliExpress",
        "pagina": "aliexpress.html",
        "dados": "dados-aliexpress.json",
        "fontes": {
            "cuponomia": ["Cuponomia", "https://www.cuponomia.com.br/desconto/aliexpress"],
            "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-aliexpress/"],
            "meliuz": ["Méliuz", "https://www.meliuz.com.br/desconto/cupom-aliexpress"],
        },
        "categorias": CATEGORIAS_ALI,
        "outras": r"casas\s+bahia|\btemu\b|amazon|magalu|magazine\s+luiza|mercado\s+livre|shopee|shein|americanas",
        "regras": "As regras de cada cupom aparecem no carrinho do AliExpress.",
        "codigos_mistos": False,
        "faixas": True,           # "R$ 12 acima de R$ 95, R$ 25 acima de R$ 200..." vira uma oferta por nível
        "codigo_curto": True,     # o AliExpress usa códigos de 4 letras, como TDP1
    },
}
LOJAS["sephora"] = {
    "nome": "Sephora",
    "pagina": "sephora.html",
    "dados": "dados-sephora.json",
    "fontes": {
        "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-sephora"],
        "meliuz": ["Méliuz", "https://www.meliuz.com.br/desconto/cupom-sephora"],
        "promobit": ["Promobit", "https://www.promobit.com.br/cupons/loja/sephora/"],
    },
    "categorias": CATEGORIAS_SEPHORA,
    "outras": r"casas\s+bahia|\btemu\b|amazon|magalu|magazine\s+luiza|mercado\s+livre|shopee|shein|aliexpress|americanas|botic[áa]rio|natura\b|[ée]poca\s+cosm|beleza\s+na\s+web",
    "regras": "As regras de cada cupom aparecem no carrinho da Sephora.",
    "codigos_mistos": False,
    "faixas": True,               # "R$ 50 em pedidos de R$ 299 ou mais e R$ 100 a partir de R$ 399"
    "primeira_categoria": True,   # "primeira compra no app" fica em Primeira compra, não no site todo
    "sem_brinde": True,           # cupom de brinde ou amostra não é desconto
}
LOJAS["amazon"] = {
    "nome": "Amazon",
    "pagina": "amazon.html",
    "dados": "dados-amazon.json",
    "fontes": {
        "thiago": ["Thiago Rodrigo", "https://thiagorodrigo.com.br/cupom-desconto-amazon"],
        "cuponomia": ["Cuponomia", "https://www.cuponomia.com.br/desconto/amazon"],
        # Méliuz ficou de fora: na Amazon só mostra palavras como PEGUEAQUI e CUPOMNOLINK, não códigos.
        # Promobit ficou de fora: na Amazon os cupons vêm sem código (o desconto entra pelo link).
    },
    "categorias": CATEGORIAS_AMAZON,
    "outras": r"casas\s+bahia|\btemu\b|aliexpress|magalu|magazine\s+luiza|mercado\s+livre|\bmeli\b|shopee|shein|americanas|sephora",
    "regras": "As regras de cada cupom aparecem no carrinho da Amazon, depois de aplicar o código.",
    "codigos_mistos": False,
    "faixas": False,
    "titulo_curto": True,   # "15% em Marvel e Geek" e "Cupom de R$ 20 na Primeira Compra" (Thiago Rodrigo)
}
LOJA = FONTES = CATEGORIAS = OUTRAS_LOJAS = SAIDA = DADOS = None


def ativar(chave):
    """Escolhe a loja que as funções abaixo vão usar."""
    global LOJA, FONTES, CATEGORIAS, OUTRAS_LOJAS, SAIDA, DADOS
    LOJA = dict(LOJAS[chave], chave=chave)
    FONTES = LOJA["fontes"]
    CATEGORIAS = LOJA["categorias"]
    OUTRAS_LOJAS = re.compile(LOJA["outras"], re.I)
    SAIDA = os.path.join(RAIZ, "docs", LOJA["pagina"])
    DADOS = os.path.join(RAIZ, "docs", LOJA["dados"])


def hoje_brasil():
    return dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def baixar(url, tentativas=3):
    ultimo = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": AGENTE,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "pt-BR,pt;q=0.9",
            })
            with urllib.request.urlopen(req, timeout=40) as r:
                dados = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    import gzip
                    dados = gzip.decompress(dados)
                return dados.decode(r.headers.get_content_charset() or "utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"não foi possível ler: {ultimo}")


# ---------- árvore HTML simples ----------
class No:
    __slots__ = ("tag", "attrs", "filhos", "pai")

    def __init__(self, tag, attrs, pai):
        self.tag, self.attrs, self.filhos, self.pai = tag, attrs, [], pai

    def texto(self):
        partes = []
        for f in self.filhos:
            partes.append(f if isinstance(f, str) else f.texto())
        return " ".join(p for p in partes if p)


VAZIAS = {"br", "img", "input", "meta", "link", "hr", "source", "wbr", "area", "col", "embed", "param", "track"}
IGNORAR = {"script", "style", "noscript", "svg", "template", "head"}
ATRIBUTOS_CODIGO = ("data-code", "data-coupon", "data-coupon-code", "data-clipboard-text", "data-cupom", "value")


class Arvore(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = No("raiz", {}, None)
        self.atual = self.raiz
        self.pular = 0
        self.json = []

    def handle_starttag(self, tag, attrs):
        if tag in IGNORAR:
            if tag == "script":
                tipo = dict(attrs).get("type", "")
                self._script = "json" in tipo or dict(attrs).get("id") == "__NEXT_DATA__"
            self.pular += 1
            return
        if self.pular:
            return
        no = No(tag, dict(attrs), self.atual)
        self.atual.filhos.append(no)
        for a in ATRIBUTOS_CODIGO:
            v = no.attrs.get(a)
            if v and a != "value":
                no.filhos.append(" " + v + " ")
        if tag not in VAZIAS:
            self.atual = no

    def handle_startendtag(self, tag, attrs):
        if not self.pular and tag not in IGNORAR:
            no = No(tag, dict(attrs), self.atual)
            self.atual.filhos.append(no)

    def handle_endtag(self, tag):
        if tag in IGNORAR:
            self.pular = max(0, self.pular - 1)
            return
        if self.pular or tag in VAZIAS:
            return
        n = self.atual
        while n is not self.raiz and n.tag != tag:
            n = n.pai
        if n is not self.raiz:
            self.atual = n.pai

    def handle_data(self, data):
        if self.pular:
            if getattr(self, "_script", False):
                self.json.append(data)
            return
        t = data.strip()
        if t:
            self.atual.filhos.append(t)


def limpa(t):
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def valor(s):
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


NUM = r"(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)"


def analisar_bloco(texto):
    """Extrai benefício, mínimo, teto, categoria e prazo de um trecho de texto."""
    t = limpa(texto)
    # tira o cashback do próprio site de cupons ("+ 1% cashback", "até 5% de cashback")
    t2 = re.sub(r"(\+|até)\s*\d+(?:,\d+)?\s*%\s*(de\s*)?cashback", " ", t, flags=re.I)
    o = {}
    # "limitado a R$ 20 de desconto" é o teto, não o benefício
    sem_teto = re.sub(r"(?:limitad[oa]\s+(?:a|de)|limite\s+(?:de\s+)?|teto\s+(?:de\s+)?|m[áa]ximo\s+(?:de\s+)?)\s*R\$\s*" + NUM, " ", t2, flags=re.I)
    m = (re.search(r"R\$\s*" + NUM + r"\s*(?:OFF|de\s+desconto|de\s+descontos?|de\s+economia|de\s+abatimento|a\s+menos)", sem_teto, re.I)
         or re.search(r"(?:economi[az]\w*|desconto(?:\s+\w+)?)\s+(?:de\s+)?R\$\s*" + NUM, sem_teto, re.I))
    p = re.search(r"(\d{1,2})\s*%\s*(?:OFF|de\s+desconto|de\s+economia|a\s+menos)", t2, re.I)
    c = re.search(r"(\d{1,3})\s*%\s*(?:de\s+)?(?:cashback|de\s+volta|em\s+moedas|moedas)", t2, re.I)
    if not m and not p and LOJA and LOJA.get("titulo_curto"):
        m = re.search(r"\bcupom\s+(?:\w+\s+){0,2}de\s+R\$\s*" + NUM + r"(?!\s*(?:ou\s+mais|em\s+compras))", sem_teto, re.I)
        if not m:
            p = re.search(r"(?<![Aa]t[ée]\s)(?<![\d,])(\d{1,2})\s*%\s+em\s+", t2)
    if m:
        o["off"] = valor(m.group(1))
    elif p:
        o["pct"] = int(p.group(1))
    elif c and re.search(r"moedas|cashback", t2, re.I):
        o["rate"] = int(c.group(1))
        o["k"] = "cash"
    else:
        return None
    mi = re.search(r"(acima\s+de|gastar\s+(?:pelo\s+menos|no\s+m[ií]nimo)|a\s+partir\s+de|compras?\s+(?:m[ií]nima\s+)?de|m[ií]nimo(?:\s+de)?|pedidos?\s+(?:acima\s+)?de|em\s+compras\s+(?:acima\s+)?de)\s*R\$\s*" + NUM, t2, re.I)
    if mi:
        o["min"] = valor(mi.group(2))
        palavra = mi.group(1).lower()
        o["boundary"] = "exclusive" if "acima" in palavra else "inclusive" if ("partir" in palavra or "gastar" in palavra) else "unspecified"
        if re.match(r"\s*(?:reais\s*)?ou\s+mais", t2[mi.end():], re.I):
            o["boundary"] = "inclusive"
    elif re.search(r"(?:compre|compras?\s+de|levar|levando)\s*(?:R\$\s*)?" + NUM + r"\s*(?:reais\s*)?ou\s+mais", t2, re.I):
        mm = re.search(r"(?:compre|compras?\s+de|levar|levando)\s*(?:R\$\s*)?" + NUM + r"\s*(?:reais\s*)?ou\s+mais", t2, re.I)
        o["min"], o["boundary"] = valor(mm.group(1)), "inclusive"
    elif re.search(r"sem\s+(valor\s+)?m[ií]nimo", t2, re.I):
        o["min"], o["boundary"] = 0, "inclusive"
    te = re.search(r"(?:limitad[oa]\s+(?:a|de)|at[ée]|m[áa]ximo\s+(?:de\s+)?|teto\s+(?:de\s+)?|limite\s+(?:de\s+)?|m[áa]x\.?)\s*R\$\s*" + NUM, t2, re.I)
    if te:
        v = valor(te.group(1))
        if "pct" in o:
            o["cap"] = v
        elif o.get("k") == "cash":
            o["cash"] = v
    if "pct" in o and "cap" not in o and re.search(r"sem\s+limite\s+m[áa]ximo|sem\s+teto", t2, re.I):
        o["uncapped"] = True
    if o.get("k") == "cash" and "cash" not in o:
        mo = re.search(r"(\d{1,2}(?:\.\d{3})?)\s*moedas", t2, re.I)
        if mo:
            o["cash"] = valor(mo.group(1)) / 100
    if o.get("k") != "cash":
        achadas = [nome for nome, rx in CATEGORIAS if re.search(rx, t2, re.I)]
        if LOJA and LOJA["faixas"] and len(achadas) > 1 and not LOJA.get("primeira_categoria"):
            achadas = []  # "Moda, Beleza, Casa e mais" é o site todo, não uma categoria
        if achadas:
            o["k"], o["cat"] = "cat", achadas[0]
        else:
            o["k"] = "site"
    camp = re.search(r"(?<![\d.,])(1[0-2]|[1-9])\.\1(?![\d,])|\bem\s+(\d{1,2})/(\d{1,2})\s*:", t2)
    if camp:
        hj = hoje_brasil()
        dd, mm = (int(camp.group(1)),) * 2 if camp.group(1) else (int(camp.group(2)), int(camp.group(3)))
        try:
            d = dt.date(hj.year, mm, dd)
            if d > hj + dt.timedelta(days=200):
                d = d.replace(year=hj.year - 1)
            nome = f"{dd}.{mm}" if camp.group(1) else f"de {dd:02d}/{mm:02d}"
            o["ends"] = (d + dt.timedelta(days=1)).isoformat()
            o["endsNote"] = f"Cupom da campanha {nome}, com prazo estimado até {(d + dt.timedelta(days=1)).strftime('%d/%m')}."
        except ValueError:
            pass
    pr = re.search(r"(?:v[áa]lid[oa]\s+at[ée]|expira\s+em|at[ée]\s+o?\s*dia)\s*(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", t2, re.I)
    if pr:
        hj = hoje_brasil()
        ano = int(pr.group(3)) if pr.group(3) else hj.year
        if ano < 100:
            ano += 2000
        try:
            d = dt.date(ano, int(pr.group(2)), int(pr.group(1)))
            if not pr.group(3) and d < hj - dt.timedelta(days=60):
                d = d.replace(year=ano + 1)
            o["ends"] = d.isoformat()
        except ValueError:
            pass
    else:
        dias = re.search(r"expira\s+em\s+(\d{1,3})\s+dias?", t2, re.I)
        if dias:
            o["ends"] = (hoje_brasil() + dt.timedelta(days=int(dias.group(1)))).isoformat()
    return o


RX_CODIGO = re.compile(r"(?<![A-Za-z0-9])([A-Z0-9]{5,20})(?![A-Za-z0-9])")
RX_MISTO = re.compile(r"(?<![A-Za-z0-9$])([A-Za-z0-9]{6,20})(?![A-Za-z0-9])")


def candidatos(texto):
    achados = []
    for m in RX_CODIGO.finditer(texto):
        c = m.group(1)
        if c in PALAVRAS_NAO_CODIGO or c.isdigit() or not re.search(r"[A-Z]", c):
            continue
        if re.fullmatch(r"\d+(OFF|X)", c):  # "70OFF" solto costuma ser título, não código
            continue
        if c.isalpha() and len(c) < 8 and not (LOJA["chave"] == "shein" and c.startswith("SHEIN") and len(c) >= 7):
            continue  # palavra curta em maiúsculas (SUPER, LATAM) não é código; SHEINGI é
        achados.append(c)
    if LOJA.get("codigo_curto"):
        for m in re.finditer(r"(?<![A-Za-z0-9$])([A-Z]{2,3}\d{1,2})(?![A-Za-z0-9])", texto):
            if len(m.group(1)) == 4 and m.group(1) not in achados:
                achados.append(m.group(1))
    if LOJA["codigos_mistos"]:
        for m in RX_MISTO.finditer(texto):
            c = m.group(1)
            if c.isupper() or c.islower() or c in achados:
                continue
            # misto só vale com número e maiúscula (CuponomiaONLY2026, Maija20OFF, Cuponomia152026)
            maius = len(re.findall(r"[A-Z]", c))
            if not re.search(r"\d", c) or maius < 1 or (maius < 2 and len(c) < 10) or not re.search(r"[a-z]{2}", c):
                continue
            if re.fullmatch(r"\d+[a-zA-Z]{1,3}\d*", c):  # 23h59, 12x, 500ml
                continue
            achados.append(c)
    return achados


def blocos(raiz):
    """Para cada código, devolve o menor bloco que o contém e que descreve um benefício."""
    saida = []
    secao_expirada = [False]

    def anda(no):
        """Devolve o conjunto de códigos já aceitos dentro deste nó."""
        if isinstance(no, str):
            return set()
        if no.tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            cab = limpa(no.texto())
            if len(cab) < 120:
                if EXPIRADO.search(cab):
                    secao_expirada[0] = True
                elif no.tag in ("h1", "h2"):  # títulos de cartão (h3...) não encerram a seção de expirados
                    secao_expirada[0] = False
                if DEPURAR:
                    print("   [cabeçalho]", no.tag, cab[:100], "->", secao_expirada[0])
        aceitos = set()
        for f in no.filhos:
            if isinstance(f, str) and len(f) < 80 and SECAO_EXPIRADA.search(f.strip()):
                secao_expirada[0] = True
                if DEPURAR:
                    print("   [seção expirada]", f.strip()[:80])
            aceitos |= anda(f)
        if no.tag in ("raiz", "html", "body", "main"):
            return aceitos
        txt = limpa(no.texto())
        if not (15 <= len(txt) <= 900):
            return aceitos
        cods = set(candidatos(txt))
        if len(cods) != 1:
            return aceitos
        cod = next(iter(cods))
        if cod in aceitos:
            return aceitos
        inf = analisar_bloco(txt)
        if inf:
            saida.append((cod, inf, txt, secao_expirada[0]))
            aceitos.add(cod)
        return aceitos

    anda(raiz)
    return saida


RX_CUPOM_JSON = re.compile(r'\{\s*"couponId"\s*:\s*\d+[^{}]*\}')


def blocos_json(pagina):
    """Sites que mandam os cupons em JSON dentro da página (Promobit): um item por cupom com código."""
    saida, vistos = [], set()
    hoje = hoje_brasil().isoformat()
    for trecho in RX_CUPOM_JSON.findall(pagina):
        try:
            c = json.loads(trecho)
        except ValueError:
            continue
        cod = (c.get("couponCode") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9]{4,25}", cod) or cod in vistos:
            continue
        if (c.get("couponStatusName") or "APPROVED") != "APPROVED":
            continue
        loja = " ".join(str(c.get(k) or "") for k in ("storeName", "storeSlug", "storeDomain"))
        if not re.search(LOJA.get("marca", LOJA["chave"]), loja, re.I):
            continue
        txt = limpa(". ".join(str(c.get(k) or "") for k in ("couponTitle", "couponInstructions")))
        fim = (c.get("couponUntil") or "")[:10]
        if fim and fim < hoje:
            continue
        inf = analisar_bloco(txt)
        if not inf:
            continue
        if fim and "ends" not in inf:
            inf["ends"] = fim
        vistos.add(cod)
        saida.append((cod.upper(), inf, txt, False))
    return saida


def ofertas_da_fonte(chave, pagina):
    if '"couponCode"' in pagina:
        itens = blocos_json(pagina)
    else:
        arv = Arvore()
        arv.feed(pagina)
        itens = blocos(arv.raiz)
    achadas, conflito = {}, set()
    for cod, inf, txt, exp_secao in itens:
        if DEPURAR:
            print("   [bloco]", cod, "expirado" if (exp_secao or EXPIRADO.search(txt)) else "", "|", txt[:260])
        if exp_secao or EXPIRADO.search(txt):
            continue
        if LOJA.get("sem_brinde") and re.search(r"brindes?|amostras?|miniaturas?|n[ée]cessaire", txt, re.I):
            continue
        if OUTRAS_LOJAS.search(txt) and not re.search(LOJA.get("marca", LOJA["chave"]), txt, re.I):
            continue
        for o in (faixas(txt, inf) if LOJA["faixas"] else [dict(inf)]):
            o["code"] = cod
            ident = cod
            if LOJA["faixas"] and o.get("pct") is not None:
                ident += "~%d" % o["pct"]
            elif LOJA["faixas"] and "níveis" in (o.get("note") or ""):
                ident += "~R%d" % o["off"]
            o["id"] = ident
            if ident in conflito:
                continue
            anterior = achadas.get(ident)
            if anterior is not None and (anterior.get("off"), anterior.get("pct"), anterior.get("rate")) != (o.get("off"), o.get("pct"), o.get("rate")):
                conflito.add(ident)
                del achadas[ident]
                continue
            if anterior is None or len([v for v in o.values() if v is not None]) > len([v for v in anterior.values() if v is not None]):
                achadas[ident] = o
    return list(achadas.values())


RX_PCT = re.compile(r"(\d{1,2})\s*%(?!\s*(?:de\s+)?cashback)", re.I)
RX_SEM_MIN = re.compile(r"sem\s+(?:valor\s+)?m[ií]nimo", re.I)
RX_MIN = re.compile(r"(acima\s+de|a\s+partir\s+de)\s*R\$\s*" + NUM, re.I)
RX_REAIS_FAIXA = re.compile(r"R\$\s*" + NUM + r"\s*(?:OFF\s*)?(?:de\s+(?:desconto|economia|abatimento)\s*)?(?:(?:em|nas?)\s+(?:compras|itens|pedidos)\s+)?(acima\s+de|a\s+partir\s+de|(?<=pedidos\s)de|(?<=compras\s)de)\s*R\$\s*" + NUM, re.I)


def faixas(txt, inf):
    """Um código com níveis ("15% OFF sem mínimo; 20% OFF acima de R$ 300") vira uma oferta por nível.

    O texto é partido em trechos ("... sem mínimo" | "ou 20% acima de R$ 300") e, em cada trecho,
    a condição (sem mínimo ou acima de R$ X) fica com o percentual mais próximo.
    """
    t = re.sub(r"(\+|até)\s*\d+(?:,\d+)?\s*%\s*(de\s*)?cashback|\(era\s*\d+%\)", " ", limpa(txt), flags=re.I)
    base = dict(inf)
    if base.get("pct") is not None and base["pct"] >= 50:
        return []  # "até 90% OFF" é promoção de produtos, não desconto do cupom
    # níveis em reais: "R$ 9 acima de R$ 99, R$ 18 acima de R$ 169 ou R$ 30 a partir de R$ 249"
    reais = [(valor(m.group(1)), valor(m.group(3)), "exclusive" if "acima" in m.group(2).lower() else "inclusive")
             for m in RX_REAIS_FAIXA.finditer(t)]
    if len({r[0] for r in reais}) >= 2:
        saida = []
        for off, mn, fronteira in sorted(set(reais)):
            o = {k: v for k, v in base.items() if k not in ("pct", "cap", "uncapped", "off", "min", "boundary")}
            o.update(off=off, min=mn, boundary=fronteira)
            saida.append(o)
        resumo = ", ".join(f"R$ {o['off']:.0f} acima de R$ {o['min']:.0f}" for o in saida)
        for o in saida:
            o["note"] = "O mesmo código tem níveis: " + resumo + "."
        return saida
    if base.get("pct") is None:
        return [base]
    pares = {}
    for trecho in re.split(r"[.;!?](?:\s+|$)|\s+(?:e|ou)\s+(?=(?:de\s+)?\d{1,2}\s*%)", t):
        pcts = [(m.start(), int(m.group(1))) for m in RX_PCT.finditer(trecho)]
        if not pcts:
            continue
        ancoras = [(m.start(), 0.0, "inclusive") for m in RX_SEM_MIN.finditer(trecho)]
        ancoras += [(m.start(), valor(m.group(2)), "inclusive" if "partir" in m.group(1).lower() else "exclusive")
                    for m in RX_MIN.finditer(trecho)]
        for pos, mn, fronteira in ancoras:
            pct = min(pcts, key=lambda x: abs(x[0] - pos))[1]
            if pct < 50 and pct not in pares:
                pares[pct] = (mn, fronteira)
    if not pares:
        return [base]
    saida = []
    for pct, (mn, fronteira) in sorted(pares.items()):
        o = dict(base)
        o.update(pct=pct, min=mn, boundary=fronteira)
        o.pop("note", None)
        saida.append(o)
    if len(saida) >= 2:
        resumo = " ou ".join(
            f"{o['pct']}% " + ("sem mínimo" if not o["min"] else ("a partir de" if o["boundary"] == "inclusive" else "acima de") + f" R$ {o['min']:.0f}")
            for o in saida)
        for o in saida:
            o["note"] = "O mesmo código dá " + resumo + "."
    return saida


def juntar(por_fonte, dia):
    """Une o mesmo código visto em várias fontes."""
    juntas = {}
    for fonte, ofertas in por_fonte.items():
        for o in ofertas:
            cod = o.get("id") or o["code"]
            j = juntas.get(cod)
            if j is None:
                j = dict(o)
                j.update({"id": cod, "src": [fonte], "checked": dia, "ends": o.get("ends")})
                j.setdefault("min", None)
                j.setdefault("boundary", "unknown" if j["min"] is None else "unspecified")
                juntas[cod] = j
                continue
            if fonte not in j["src"]:
                j["src"].append(fonte)
            tipo = lambda x: "off" if x.get("off") is not None else "pct" if x.get("pct") is not None else "rate"
            mesmos = ("cat", "ends", "endsNote") + (("cap", "uncapped") if tipo(j) == "pct" else ("cash",) if tipo(j) == "rate" else ())
            if tipo(o) != tipo(j) or o.get(tipo(j)) != j.get(tipo(j)):
                j["note"] = "As fontes descrevem o benefício de jeitos diferentes. Confira no app."
            for campo in mesmos:
                if j.get(campo) is None and o.get(campo) is not None and tipo(o) == tipo(j):
                    j[campo] = o[campo]
            if o.get("k") == "cat" and j.get("k") == "site":
                j["k"], j["cat"] = "cat", o.get("cat")  # uma fonte diz que é restrito: vale a mais cuidadosa
            if o.get("min") is not None:
                if j.get("min") is None:
                    j["min"], j["boundary"] = o["min"], o.get("boundary", "unspecified")
                elif o["min"] != j["min"] or o.get("boundary") != j.get("boundary"):
                    j["min"] = max(j["min"], o["min"])
                    j["boundary"] = "disputed"
                    j["note"] = "As fontes divergem sobre o valor mínimo. Confira no app."
    for j in juntas.values():
        if j.get("pct") is not None and j.get("cap") is None:
            j.setdefault("note", "Teto do desconto não informado pelas fontes.")
        if j.get("k") == "cash":
            j.setdefault("note", "Moedas entram como saldo para a próxima compra. O valor em reais é aproximado.")
    return juntas


def combinar(novas, anteriores, lidas, dia):
    hoje = dt.date.fromisoformat(dia)
    saida = dict(novas)
    for o in anteriores:
        cod = o.get("id") or o.get("code")
        if not cod or cod in saida:
            continue
        o = dict(o, src=[f for f in o.get("src", []) if f in FONTES])
        if o.get("also") not in FONTES:
            o.pop("also", None)
        if not o["src"]:
            continue
        visto = dt.date.fromisoformat(o.get("checked", dia))
        idade = (hoje - visto).days
        fontes_falhas = [s for s in o.get("src", []) if s not in lidas]
        if fontes_falhas and idade <= GUARDAR_DIAS and o.get("listed") is not False:
            saida[cod] = o  # mantém, com a data antiga: a página mostra como "aguardando nova consulta"
        elif not fontes_falhas and idade <= ARQUIVO_DIAS:
            a = dict(o)
            a["listed"] = False
            a["archiveReason"] = "Saiu das páginas consultadas"
            saida[cod] = a
    return list(saida.values())


def ordenar(ofertas):
    def chave(o):
        ganho = o.get("off") or (o.get("pct") or 0) or (o.get("rate") or 0)
        return ({"site": 0, "cat": 1, "cash": 2}.get(o.get("k"), 3), -len(o.get("src", [])), -ganho, o.get("id", ""))
    return sorted(ofertas, key=chave)


def abas(atual):
    """Links entre as páginas das lojas que já existem."""
    itens = []
    for chave, loja in LOJAS.items():
        if chave != atual and not os.path.exists(os.path.join(RAIZ, "docs", loja["pagina"])):
            continue
        marca = ' aria-current="page"' if chave == atual else ""
        itens.append(f'<a href="{loja["pagina"]}"{marca}>{loja["nome"]}</a>')
    return "".join(itens) if len(itens) > 1 else ""


def gerar_pagina(catalogo, loja=None):
    loja = loja or LOJA
    modelo = open(MODELO, encoding="utf-8").read()
    js = json.dumps(catalogo, ensure_ascii=False, indent=1).replace("</", "<\\/")
    if "/*CATALOGO*/" not in modelo:
        raise RuntimeError("modelo sem o marcador /*CATALOGO*/")
    return (modelo.replace("__ABAS__", abas(loja["chave"]))
            .replace("__REGRAS__", loja["regras"])
            .replace("__NA_LOJA__", ("no " if loja["chave"] in ("mercadolivre", "aliexpress") else "na ") + loja["nome"])
            .replace("__LOJA__", loja["nome"])
            .replace("/*CATALOGO*/", js))


def coletar_loja():
    """Lê as fontes da loja ativa e devolve o catálogo novo, ou None se nenhuma fonte pôde ser lida."""
    dia = hoje_brasil().isoformat()
    anterior = {}
    if os.path.exists(DADOS):
        anterior = json.load(open(DADOS, encoding="utf-8"))
    por_fonte, status = {}, {}
    for chave, (nome, url) in FONTES.items():
        try:
            pagina = baixar(url)
            if BRUTO:
                os.makedirs(BRUTO, exist_ok=True)
                open(os.path.join(BRUTO, f"{LOJA['chave']}-{chave}.html"), "w", encoding="utf-8").write(pagina)
            ofertas = ofertas_da_fonte(chave, pagina)
            if not ofertas:
                raise RuntimeError("página lida, mas nenhum cupom reconhecido")
            por_fonte[chave] = ofertas
            status[chave] = f"ok: {len(ofertas)} cupons"
        except Exception as e:  # noqa: BLE001
            status[chave] = f"falhou: {e}"
        print(f"{LOJA['nome']} / {nome}: {status[chave]}", flush=True)
    lidas = list(por_fonte)
    if not lidas:
        print(f"{LOJA['nome']}: nenhuma fonte pôde ser lida. A página anterior foi mantida.", file=sys.stderr)
        return None
    novas = juntar(por_fonte, dia)
    # Se algum site mostra o código sozinho (TDP9: R$ 560 acima de R$ 4.500), a lista de níveis
    # que outro site pôs no mesmo código costuma ser a série inteira (TDP1 a TDP9), não o código.
    simples = {o["code"] for chave, o in novas.items() if chave == o["code"]}
    novas = {chave: o for chave, o in novas.items() if "~R" not in chave or o["code"] not in simples}
    ofertas = ordenar(combinar(novas, anterior.get("offers", []), lidas, dia))
    return {
        "date": dia,
        "sources": FONTES,
        "offers": ofertas,
        "review": None,
        "pages": lidas,
        "status": status,
    }


def salvar(catalogo, loja, saida, dados):
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    with open(dados, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=1)
    with open(saida, "w", encoding="utf-8") as f:
        f.write(gerar_pagina(catalogo, loja))


def main(lojas=None):
    novos = {}
    for chave in lojas or LOJAS:
        ativar(chave)
        cat = coletar_loja()
        if cat is not None:
            novos[chave] = (cat, LOJA, SAIDA, DADOS)
            salvar(cat, LOJA, SAIDA, DADOS)  # grava já, para as abas saberem que a página existe
    if not novos:
        print("Nenhuma loja pôde ser atualizada.", file=sys.stderr)
        sys.exit(1)
    # refaz as páginas para que todas tenham as abas de todas as lojas
    for chave, (cat, loja, saida, dados) in novos.items():
        salvar(cat, loja, saida, dados)
        ativos = sum(1 for o in cat["offers"] if o.get("listed") is not False)
        print(f"{loja['nome']}: página gerada com {ativos} cupons de {len(cat['pages'])} fontes.")
    for chave, loja in LOJAS.items():
        caminho = os.path.join(RAIZ, "docs", loja["pagina"])
        if chave not in novos and os.path.exists(caminho) and os.path.exists(os.path.join(RAIZ, "docs", loja["dados"])):
            cat = json.load(open(os.path.join(RAIZ, "docs", loja["dados"]), encoding="utf-8"))
            salvar(cat, dict(loja, chave=chave), caminho, os.path.join(RAIZ, "docs", loja["dados"]))


ativar("shopee")

if __name__ == "__main__":
    main()
