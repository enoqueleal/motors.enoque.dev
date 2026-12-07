#!/usr/bin/env python3
"""Gera a dist/ do motors.enoque.dev a partir de carros/*/ e modelos/ (só a biblioteca padrão do Python).

    python3 tools/gerar.py dist

Configuração por variável de ambiente (o build.sh prepara): SITE_URL, WHATSAPP, CIDADE, GA_ID (opcional),
LASTMOD (AAAA-MM-DD). CARROS_EXTRA (opcional, só para testes): outra pasta com carros no mesmo formato.

Cada carro é uma pasta carros/<slug>/ com carro.json, conteudo.html, img/ e, opcionalmente, video/.
Qualquer problema nos dados faz o build falhar com uma mensagem que cita o carro.
"""
import html
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / "modelos"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAMBIOS = {"manual": "Manual", "automatico": "Automático"}
STATUS = ("a_venda", "vendido")
KM_FAIXAS = (30000, 50000, 80000, 100000, 150000, 200000)
# Marcadores aceitos no conteudo.html (os globais são trocados no fim, em todos os arquivos)
MARCADORES_CONTEUDO = {"__CIDADE__", "__LINK_WHATSAPP__", "__WHATSAPP__", "__SITE_URL__", "__URL_CARRO__"}
GLOBAIS = ("SITE_URL", "WHATSAPP", "CIDADE", "GA_ID", "LASTMOD")

OBRIGATORIOS = {
    "status": str, "publicado_em": str, "marca": str, "modelo": str, "versao": str,
    "ano_fabricacao": int, "ano_modelo": int, "km": int, "cambio": str, "combustivel": str,
    "cor": str, "portas": int, "titulo": str, "titulo_pagina": str, "descricao": str,
    "capa": dict, "og_titulo": str, "og_descricao": str, "og_image": str, "og_image_alt": str,
    "mensagem_whatsapp": str, "story": dict,
}
SUBCAMPOS = {
    "capa": ("webp", "jpg", "alt"),
    "story": ("imagem", "titulo", "linha"),
    "video": ("arquivo", "capa", "titulo", "descricao", "duracao_segundos", "publicado_em"),
}


class ErroDeDados(Exception):
    pass


def esc(t):
    return html.escape(str(t), quote=True)


def norm(t):
    t = unicodedata.normalize("NFD", t)
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").lower().split())


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", norm(t)).strip("-")


def milhar(n):
    return f"{n:,}".replace(",", ".")


def ld(obj):
    """JSON-LD seguro dentro de <script>."""
    txt = json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'  <script type="application/ld+json">\n{txt}\n  </script>'


def preencher(modelo, valores):
    def troca(m):
        k = m.group(1)
        if k not in valores:
            raise ErroDeDados(f"modelo sem valor para {{{{{k}}}}}")
        return str(valores[k])
    return re.sub(r"\{\{([a-z_]+)\}\}", troca, modelo)


# ---------- leitura e validação ----------

def referencias_do_conteudo(texto):
    refs = set()
    for m in re.finditer(r'\b(?:src|href|poster)="([^"]*)"', texto):
        refs.add(m.group(1))
    for m in re.finditer(r'\b(?:srcset|imagesrcset)="([^"]*)"', texto):
        for parte in m.group(1).split(","):
            if parte.strip():
                refs.add(parte.strip().split()[0])
    return {r for r in refs if r and not re.match(r"^(#|https?:|mailto:|tel:|data:|/|__)", r)}


def ler_carro(pasta):
    slug = pasta.name
    nome = f"carros/{slug}" if pasta.parent == RAIZ / "carros" else str(pasta)

    def erro(msg):
        raise ErroDeDados(f"{nome}: {msg}")

    if not SLUG.match(slug):
        erro("nome da pasta (slug) inválido: use só minúsculas, números e hífens")
    for arq in ("carro.json", "conteudo.html"):
        if not (pasta / arq).is_file():
            erro(f"falta o arquivo {arq}")
    try:
        c = json.loads((pasta / "carro.json").read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        erro(f"carro.json inválido: {e}")
    if not isinstance(c, dict):
        erro("carro.json precisa ser um objeto")

    for campo, tipo in OBRIGATORIOS.items():
        v = c.get(campo)
        if v is None or v == "" or v == {}:
            erro(f"falta o campo {campo} no carro.json")
        if tipo is int and (not isinstance(v, int) or isinstance(v, bool) or v < 0):
            erro(f"o campo {campo} precisa ser um número inteiro (recebido: {v!r})")
        if tipo is not int and not isinstance(v, tipo):
            erro(f"o campo {campo} tem tipo errado (esperado {tipo.__name__})")
    for campo, subs in SUBCAMPOS.items():
        if campo not in c:
            continue
        if not isinstance(c[campo], dict):
            erro(f"o campo {campo} precisa ser um objeto")
        for s in subs:
            if c[campo].get(s) in (None, ""):
                erro(f"falta o campo {campo}.{s} no carro.json")
    if c["status"] not in STATUS:
        erro(f"status precisa ser a_venda ou vendido (recebido: {c['status']!r})")
    if c["cambio"] not in CAMBIOS:
        erro(f"cambio precisa ser manual ou automatico (recebido: {c['cambio']!r})")
    datas = [("publicado_em", c["publicado_em"])]
    if "video" in c:
        datas.append(("video.publicado_em", c["video"]["publicado_em"]))
        if not isinstance(c["video"]["duracao_segundos"], int) or c["video"]["duracao_segundos"] <= 0:
            erro("o campo video.duracao_segundos precisa ser um número inteiro")
    for campo, v in datas:
        if not isinstance(v, str) or not DATA.match(v):
            erro(f"o campo {campo} precisa ser uma data AAAA-MM-DD (recebido: {v!r})")
    for campo in ("imagens",):
        if campo in c and not (isinstance(c[campo], list) and all(isinstance(x, str) for x in c[campo])):
            erro(f"o campo {campo} precisa ser uma lista de caminhos")
    if "dados_estruturados" in c and not isinstance(c["dados_estruturados"], dict):
        erro("o campo dados_estruturados precisa ser um objeto")

    conteudo = (pasta / "conteudo.html").read_text(encoding="utf-8")
    desconhecidos = sorted(set(re.findall(r"__[A-Z_]+__", conteudo)) - MARCADORES_CONTEUDO)
    if desconhecidos:
        erro(f"marcador desconhecido no conteudo.html: {', '.join(desconhecidos)}")

    arquivos = {c["capa"]["webp"], c["capa"]["jpg"], c["og_image"], c["story"]["imagem"], *c.get("imagens", [])}
    if "video" in c:
        arquivos |= {c["video"]["arquivo"], c["video"]["capa"]}
    arquivos |= referencias_do_conteudo(conteudo)
    for ref in sorted(arquivos):
        caminho = urllib.parse.unquote(ref.split("#")[0].split("?")[0])
        if not re.match(r"^(img|video)/[^/]+$", caminho) or ".." in caminho:
            erro(f"{ref} precisa ficar em img/ ou video/ da pasta do carro")
        if not (pasta / caminho).is_file():
            erro(f"{ref} é referenciado, mas o arquivo não existe")

    c["slug"], c["pasta"], c["conteudo"] = slug, pasta, conteudo
    return c


def ler_carros():
    pastas = [p for p in sorted((RAIZ / "carros").iterdir()) if p.is_dir()]
    extra = os.environ.get("CARROS_EXTRA", "").strip()
    if extra:
        pastas += [p for p in sorted(Path(extra).iterdir()) if p.is_dir()]
    carros, vistos = [], set()
    for p in pastas:
        c = ler_carro(p)
        if c["slug"] in vistos:
            raise ErroDeDados(f"slug repetido: {c['slug']}")
        vistos.add(c["slug"])
        carros.append(c)
    if not carros:
        raise ErroDeDados("nenhum carro em carros/")
    # À venda primeiro; dentro de cada grupo, do publicado mais recente para o mais antigo
    carros.sort(key=lambda c: c["publicado_em"], reverse=True)
    carros.sort(key=lambda c: c["status"] != "a_venda")
    return carros


# ---------- páginas ----------

def link_whatsapp(c):
    return "https://wa.me/__WHATSAPP__?text=" + urllib.parse.quote(c["mensagem_whatsapp"], safe="!")


def pagina_do_carro(c, cfg, comum):
    site, url = cfg["SITE_URL"], f"{cfg['SITE_URL']}/carros/{c['slug']}/"
    cidade = c.get("cidade") or cfg["CIDADE"]
    vendido = c["status"] == "vendido"
    absoluto = lambda rel: url + rel

    conteudo = c["conteudo"]
    if vendido:  # sem nenhum botão de WhatsApp do dono
        conteudo = re.sub(r'[ \t]*<a\b[^>]*href="__LINK_WHATSAPP__"[^>]*>.*?</a>\n?', "", conteudo, flags=re.S)
    conteudo = (conteudo.replace("__LINK_WHATSAPP__", link_whatsapp(c))
                .replace("__URL_CARRO__", url).replace("__CIDADE__", esc(cidade)))
    conteudo = "\n".join(("    " + l) if l.strip() else "" for l in conteudo.rstrip("\n").split("\n"))

    carro_ld = {"@context": "https://schema.org", "@type": "Car", "name": c["titulo"], "description": c["descricao"],
                "url": url, "image": [absoluto(c["og_image"])] + [absoluto(i) for i in c.get("imagens", [])]}
    carro_ld.update(c.get("dados_estruturados", {}))
    carro_ld.setdefault("brand", {"@type": "Brand", "name": c["marca"]})
    carro_ld.setdefault("model", c["modelo"])
    carro_ld.setdefault("vehicleModelDate", str(c["ano_modelo"]))
    carro_ld.setdefault("mileageFromOdometer", {"@type": "QuantitativeValue", "value": c["km"], "unitCode": "KMT"})
    if vendido:
        carro_ld["offers"] = {"@type": "Offer", "url": url, "availability": "https://schema.org/SoldOut"}
    blocos = [ld(carro_ld)]
    if "video" in c:
        v, s = c["video"], c["video"]["duracao_segundos"]
        blocos.append(ld({"@context": "https://schema.org", "@type": "VideoObject", "name": v["titulo"],
                          "description": v["descricao"], "thumbnailUrl": absoluto(v["capa"]),
                          "uploadDate": v["publicado_em"], "duration": f"PT{s // 60}M{s % 60}S",
                          "contentUrl": absoluto(v["arquivo"]), "embedUrl": url + "#video"}))

    faixa = '  <p class="vendido-faixa" role="status">Este carro já foi vendido</p>\n' if vendido else ""
    botao = "" if vendido else comum["botao"].replace("__LINK_WHATSAPP__", link_whatsapp(c))
    return preencher(comum["veiculo"], {
        "titulo_pagina": esc(f"{c['titulo_pagina']} | {cidade}"), "descricao": esc(c["descricao"]),
        "url": url, "ga": comum["ga"], "og_image": absoluto(c["og_image"]), "og_titulo": esc(c["og_titulo"]),
        "og_descricao": esc(c["og_descricao"]), "twitter_descricao": esc(c.get("twitter_descricao") or c["og_descricao"]),
        "og_image_alt": esc(c["og_image_alt"]),
        "json_ld": "\n".join(blocos), "classe": "vendido" if vendido else "a-venda", "slug": c["slug"],
        "titulo": esc(c["titulo"]), "cidade": esc(cidade), "story_imagem": esc(c["story"]["imagem"]),
        "story_titulo": esc(c["story"]["titulo"]), "story_linha": esc(c["story"]["linha"]),
        "faixa_vendido": faixa, "conteudo": conteudo, "rodape": comum["rodape"], "botao_flutuante": botao,
    })


def cartao(c, cfg, primeiro):
    base = f"/carros/{c['slug']}/"
    cidade = c.get("cidade") or cfg["CIDADE"]
    vendido = c["status"] == "vendido"
    texto = norm(" ".join((c["titulo"], c["marca"], c["modelo"], c["versao"])))
    carga = 'fetchpriority="high"' if primeiro else 'loading="lazy"'
    sub = c["versao"] + (f" · {c['resumo']}" if c.get("resumo") else "")
    valor = '<span class="selo-vendido">Vendido</span>' if vendido else "Valor sob consulta"
    return f"""      <li class="cartao{' vendido' if vendido else ''}" data-carro="{c['slug']}" data-marca="{slugify(c['marca'])}" data-modelo="{slugify(c['modelo'])}" data-ano="{c['ano_modelo']}" data-km="{c['km']}" data-cambio="{c['cambio']}" data-texto="{esc(texto)}">
        <a href="{base}">
          <picture><source type="image/webp" srcset="{base}{esc(c['capa']['webp'])}"><img src="{base}{esc(c['capa']['jpg'])}" alt="{esc(c['capa']['alt'])}" width="800" height="600" decoding="async" {carga}></picture>
          <div class="info">
            <h2>{esc(c['marca'])} {esc(c['modelo'])}</h2>
            <p class="versao">{esc(sub)}</p>
            <ul class="dados"><li>{c['ano_fabricacao']}/{c['ano_modelo']}</li><li>{milhar(c['km'])} km</li><li>{CAMBIOS[c['cambio']]}</li></ul>
            <p class="local">{esc(cidade)}</p>
            <p class="valor">{valor}</p>
          </div>
        </a>
      </li>"""


def home(carros, cfg, comum):
    destaque = next((c for c in carros if c["status"] == "a_venda"), None) or max(carros, key=lambda c: c["publicado_em"])
    marcas = sorted({(slugify(c["marca"]), c["marca"]) for c in carros}, key=lambda m: norm(m[1]))
    modelos = sorted({(slugify(c["marca"]), slugify(c["modelo"]), c["modelo"]) for c in carros}, key=lambda m: norm(m[2]))
    anos = range(min(c["ano_modelo"] for c in carros), max(c["ano_modelo"] for c in carros) + 1)
    lista = {"@context": "https://schema.org", "@type": "ItemList", "name": "Carros à venda",
             "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{cfg['SITE_URL']}/carros/{c['slug']}/",
                                  "name": c["titulo"]} for i, c in enumerate(carros, 1)]}
    n = len(carros)
    return preencher(comum["home"], {
        "ga": comum["ga"], "og_image": f"{cfg['SITE_URL']}/carros/{destaque['slug']}/{destaque['og_image']}",
        "og_image_alt": esc(destaque["og_image_alt"]), "json_ld": ld(lista), "rodape": comum["rodape"],
        "opcoes_marca": "".join(f'<option value="{v}">{esc(t)}</option>' for v, t in marcas),
        "opcoes_modelo": "".join(f'<option value="{v}" data-marca="{m}">{esc(t)}</option>' for m, v, t in modelos),
        "opcoes_ano": "".join(f'<option value="{a}">{a}</option>' for a in anos),
        "opcoes_km": "".join(f'<option value="{k}">{milhar(k)} km</option>' for k in KM_FAIXAS),
        "contagem": "1 carro" if n == 1 else f"{n} carros",
        "ver_carros": "Ver 1 carro" if n == 1 else f"Ver {n} carros",
        "cartoes": "\n".join(cartao(c, cfg, i == 0) for i, c in enumerate(carros)),
    })


def sitemap(carros, cfg):
    site, linhas = cfg["SITE_URL"], []
    linhas.append(f"  <url>\n    <loc>{site}/</loc>\n    <lastmod>__LASTMOD__</lastmod>\n  </url>")
    for c in carros:
        url = f"{site}/carros/{c['slug']}/"
        partes = [f"    <loc>{url}</loc>", "    <lastmod>__LASTMOD__</lastmod>"]
        for img in dict.fromkeys([c["og_image"], *c.get("imagens", [])]):
            partes.append(f"    <image:image><image:loc>{url}{esc(img)}</image:loc></image:image>")
        if "video" in c:
            v = c["video"]
            partes.append("    <video:video>\n"
                          f"      <video:thumbnail_loc>{url}{esc(v['capa'])}</video:thumbnail_loc>\n"
                          f"      <video:title>{esc(v['titulo'])}</video:title>\n"
                          f"      <video:description>{esc(v['descricao'])}</video:description>\n"
                          f"      <video:content_loc>{url}{esc(v['arquivo'])}</video:content_loc>\n"
                          f"      <video:duration>{v['duracao_segundos']}</video:duration>\n"
                          "    </video:video>")
        linhas.append("  <url>\n" + "\n".join(partes) + "\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" '
            'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + "\n".join(linhas) + "\n</urlset>\n")


# ---------- configuração e saída ----------

def configuracao():
    env = {k: os.environ.get(k, "").strip() for k in GLOBAIS}
    regras = {
        "SITE_URL": (r"^https?://[A-Za-z0-9.-]+(:\d+)?$", "uma URL sem barra no fim, ex. https://motors.enoque.dev"),
        "WHATSAPP": (r"^\d{10,15}$", "só dígitos, com DDI e DDD"),
        "CIDADE": (r"^.{2,80}$", "o nome da cidade"),
        "GA_ID": (r"^$|^G-[A-Z0-9]+$", "vazio ou um ID do GA4 (G-XXXX)"),
        "LASTMOD": (r"^\d{4}-\d{2}-\d{2}$", "a data AAAA-MM-DD"),
    }
    for k, (padrao, explica) in regras.items():
        if not re.match(padrao, env[k]):
            raise ErroDeDados(f"{k} inválido: precisa ser {explica}")
    return env


def finalizar(texto, cfg):
    if not cfg["GA_ID"]:
        texto = re.sub(r"[ \t]*<!--GA-->.*?<!--/GA-->\n?", "", texto, flags=re.S)
    for k in GLOBAIS:
        valor = cfg[k] if k != "CIDADE" else esc(cfg[k])
        texto = texto.replace(f"__{k}__", valor)
    return texto


def main():
    if len(sys.argv) != 2:
        sys.exit("uso: python3 tools/gerar.py <pasta de saída>")
    dist = Path(sys.argv[1]).resolve()
    try:
        cfg = configuracao()
        carros = ler_carros()
        comum = {n: (MODELOS / f"{a}.html").read_text(encoding="utf-8").rstrip("\n") for n, a in
                 (("veiculo", "veiculo"), ("home", "home"), ("ga", "ga"), ("rodape", "rodape"),
                  ("botao", "botao-whatsapp"), ("erro", "error"))}
        saidas = {"index.html": home(carros, cfg, comum), "error.html": comum["erro"],
                  "sitemap.xml": sitemap(carros, cfg),
                  "robots.txt": (RAIZ / "robots.txt").read_text(encoding="utf-8")}
        for c in carros:
            saidas[f"carros/{c['slug']}/index.html"] = pagina_do_carro(c, cfg, comum)
    except ErroDeDados as e:
        sys.exit(f"Erro nos dados: {e}")

    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir(parents=True)
    shutil.copytree(RAIZ / "assets", dist / "assets")
    shutil.copy2(RAIZ / "favicon.svg", dist / "favicon.svg")
    for c in carros:
        for sub in ("img", "video"):
            if (c["pasta"] / sub).is_dir():
                shutil.copytree(c["pasta"] / sub, dist / "carros" / c["slug"] / sub)
    for rel, texto in saidas.items():
        destino = dist / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(finalizar(texto, cfg) + ("" if texto.endswith("\n") else "\n"), encoding="utf-8")

    sobra = []
    for p in dist.rglob("*"):
        if p.suffix in (".html", ".xml", ".txt", ".css", ".js"):
            for m in sorted(set(re.findall(r"__[A-Z_]+__", p.read_text(encoding="utf-8")))):
                sobra.append(f"{p.relative_to(dist)}: {m}")
    if sobra:
        sys.exit("Marcadores sem valor:\n  " + "\n  ".join(sobra))
    print(f"{len(carros)} carro(s): " + ", ".join(c["slug"] for c in carros))


if __name__ == "__main__":
    main()
