#!/usr/bin/env python3
"""Confere a dist/ gerada: todo arquivo referenciado pelas páginas existe, e os canonicals estão certos.

    python3 tools/checar-dist.py dist https://motors.enoque.dev
"""
import re
import sys
import urllib.parse
from pathlib import Path


def main():
    dist, site = Path(sys.argv[1]), sys.argv[2].rstrip("/")
    erros = []
    paginas = sorted(dist.rglob("*.html"))
    for pagina in paginas:
        rel = pagina.relative_to(dist).as_posix()
        texto = pagina.read_text(encoding="utf-8")
        base = "/" + rel.rsplit("/", 1)[0] + "/" if "/" in rel else "/"
        refs = set(re.findall(r'\b(?:src|href|poster)="([^"]*)"', texto))
        for m in re.findall(r'\b(?:srcset|imagesrcset)="([^"]*)"', texto):
            refs |= {p.strip().split()[0] for p in m.split(",") if p.strip()}
        for m in re.findall(r'\bdata-story-imagem="([^"]*)"', texto):
            refs.add(m)
        for ref in refs:
            if not ref or re.match(r"^(#|https?:|mailto:|tel:|data:)", ref):
                continue
            caminho = urllib.parse.unquote(urllib.parse.urljoin(base, ref).split("#")[0].split("?")[0])
            alvo = dist / caminho.lstrip("/")
            if caminho.endswith("/"):
                alvo = alvo / "index.html"
            if not alvo.is_file():
                erros.append(f"{rel}: {ref} não existe na dist/")
        # Canonical: home na raiz, carro na própria pasta; a página de erro não tem
        if rel != "error.html":
            esperado = f"{site}/" if rel == "index.html" else f"{site}/{rel[:-len('index.html')]}"
            if f'<link rel="canonical" href="{esperado}">' not in texto:
                erros.append(f"{rel}: canonical diferente de {esperado}")
    for e in erros:
        print(f"::error::{e}")
    print(f"{len(paginas)} páginas conferidas, {len(erros)} problema(s)")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
