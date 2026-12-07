# motors.enoque.dev

Pequeno portal dos carros que eu vendo: uma home com todos os carros e filtros básicos, e uma página de anúncio
para cada carro, com fotos, vídeo, laudo e contato direto pelo WhatsApp. Hoje está à venda o meu **Audi A3 1.8T 20v 2003**.

👉 **https://motors.enoque.dev** (o endereço antigo, `d363bmmeiia1pv.cloudfront.net`, continua abrindo a home)

## O que tem

- **Home com filtros**: busca, marca, modelo, ano, quilometragem e câmbio, que ficam no link para compartilhar uma busca.
- **Um anúncio por carro** em `/carros/<carro>/`. Carro vendido continua no site, com o selo "Vendido".
- **Cadastro pelo repositório**: um carro novo é só uma pasta em `carros/`; o build confere os dados e as fotos.
- **Leve**: HTML, CSS e JavaScript puros, sem dependências de front-end; as páginas são geradas por um script Python.
- **Fotos e vídeo** otimizados (WebP e JPG em dois tamanhos), galeria com foto ampliada e vídeo com capítulos.
- **Pronta para compartilhar**: prévia com foto no WhatsApp e nas redes, e geração de imagem para stories.
- **Google Analytics 4** próprio do portal (opcional).
- **Hospedada na minha conta AWS**: bucket S3 privado servido pelo CloudFront, com custo de centavos por mês.
- **Publicação automática**: cada push na `main` atualiza o site pelo GitHub Actions, sem chaves da AWS guardadas no GitHub.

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
| [Publicar e manter](docs/deploy.md) | estrutura, como cadastrar um carro, deploy pelo GitHub Actions, infraestrutura na AWS e rollback |
