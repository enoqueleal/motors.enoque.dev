# motors.enoque.dev

Anúncio de venda do meu **Audi A3 1.8T 20v 2003**, com fotos, vídeo, laudo de vistoria e contato direto pelo WhatsApp.

👉 **https://motors.enoque.dev** (o endereço antigo, `d363bmmeiia1pv.cloudfront.net`, continua funcionando para os links já compartilhados)

## O que tem

- **Página única e leve**: HTML, CSS e JavaScript puros, sem dependências e sem build de front-end.
- **Fotos e vídeo** otimizados (WebP e JPG em dois tamanhos), galeria com foto ampliada e vídeo com capítulos.
- **Pronta para compartilhar**: prévia com foto no WhatsApp e nas redes, e geração de imagem para stories.
- **Google Analytics 4** próprio do anúncio (opcional).
- **Hospedada na minha conta AWS**: bucket S3 privado servido pelo CloudFront, com custo de centavos por mês.
- **Publicação automática**: cada push na `main` atualiza o anúncio pelo GitHub Actions, sem chaves da AWS guardadas no GitHub.

Faz parte do conjunto de pequenos projetos do [enoque.dev](https://enoque.dev).

## Ver no seu computador

```bash
cp config.env.example config.env   # valores de exemplo; o config.env fica fora do git
./build.sh                         # gera a pasta dist/
python3 -m http.server 8080 --directory dist
```

Abra http://localhost:8080.

## Guias

| Guia | Para quê |
|---|---|
| [Publicar e manter](docs/deploy.md) | estrutura, deploy pelo GitHub Actions, infraestrutura na AWS, bucket privado e rollback |
