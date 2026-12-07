# Publicar e manter

[← Voltar ao README](../README.md)

Guia técnico: estrutura do código, cadastro de carros, build local, deploy pelo GitHub Actions, infraestrutura na AWS e rollback.

## Endereços

| Endereço | O que é |
|---|---|
| `https://motors.enoque.dev/` | a home, com todos os carros |
| `https://motors.enoque.dev/carros/<slug>/` | o anúncio de cada carro (ex.: `/carros/audi-a3-1-8t-2003/`) |
| `https://d363bmmeiia1pv.cloudfront.net/` | endereço antigo: abre a home, sem redirecionamento (o `canonical` aponta para o domínio novo) |

## Estrutura

```
carros/<slug>/              um carro: carro.json, conteudo.html, img/ e video/ (opcional)
modelos/                    home, página do carro, página de erro, bloco do GA, rodapé e botão do WhatsApp
assets/                     motors.css (comum), veiculo.js (galeria, vídeo, compartilhar) e catalogo.js (filtros)
tools/gerar.py              valida os carros e gera a dist/: home, páginas dos carros, sitemap.xml, error.html
tools/checar-dist.py        confere a dist/ gerada (arquivos referenciados e canonicals), usado no CI
favicon.svg, robots.txt     copiados para a dist/
build.sh                    lê a configuração e chama o tools/gerar.py
publish.sh                  envia a dist/ ao S3 e invalida o cache do CloudFront
infra/site-estatico.yaml    stack: bucket, OAC, distribuição, função do índice das pastas e a role do GitHub (OIDC)
infra/atualizar-stack.sh    atualiza essa stack por change set, recusando substituições
.github/workflows/deploy.yml
```

Valores globais, trocados no fim do build em todos os arquivos: `__SITE_URL__` (`https://$APP_DOMAIN`),
`__WHATSAPP__`, `__CIDADE__` (cidade padrão), `__GA_ID__` (vazio tira o bloco do GA de todas as páginas) e
`__LASTMOD__` (data do build). O preço não aparece no site: todos os carros são "Valor sob consulta".

## Cadastrar um carro

Crie a pasta `carros/<slug>/` (só minúsculas, números e hífens, ex. `fiat-uno-2010`) com:

- **`img/`** e, se tiver, **`video/`**: as fotos (de preferência 800 e 1600 px, WebP e JPG) e o vídeo em MP4.
- **`conteudo.html`**: as seções do anúncio (topo, vídeo, fotos, ficha técnica, perguntas, contato…), como no
  `carros/audi-a3-1-8t-2003/conteudo.html`. Caminhos relativos à pasta do carro (`img/…`, `video/…`). Marcadores
  aceitos: `__LINK_WHATSAPP__` (link do WhatsApp com a mensagem do carro), `__CIDADE__` (cidade do carro),
  `__WHATSAPP__`, `__SITE_URL__` e `__URL_CARRO__`.
- **`carro.json`**: os dados do carro. Use o do Audi como modelo.

| Campo | Para quê |
|---|---|
| `status` | `a_venda` ou `vendido` |
| `publicado_em` | `AAAA-MM-DD`; ordena a home (mais recente primeiro; vendidos sempre no fim) |
| `marca`, `modelo`, `versao` | cartão e filtros |
| `ano_fabricacao`, `ano_modelo`, `km`, `portas` | números inteiros (`km` sem ponto: `87750`) |
| `cambio` | `manual` ou `automatico` |
| `combustivel`, `cor` | dados do carro |
| `cidade` | (opcional) cidade do carro; sem ela, vale a `CIDADE` da configuração |
| `titulo`, `titulo_pagina`, `descricao`, `resumo` | títulos, descrição para o Google e linha do cartão (`resumo` opcional) |
| `capa` | `webp`, `jpg` (800×600) e `alt`: foto do cartão na home |
| `og_titulo`, `og_descricao`, `og_image` (1200×630), `og_image_alt`, `twitter_descricao` | prévia no WhatsApp e nas redes (`twitter_descricao` opcional) |
| `mensagem_whatsapp` | texto que já vem escrito na conversa |
| `story` | `imagem`, `titulo` e `linha` da imagem gerada para stories |
| `imagens` | (opcional) fotos principais, para o Google e o sitemap |
| `dados_estruturados` | (opcional) campos extras do `Car` do schema.org |
| `video` | (opcional) `arquivo`, `capa`, `titulo`, `descricao`, `duracao_segundos`, `publicado_em` |

O build falha, citando o carro e o problema, se faltar um campo, um valor não for permitido, uma data ou um número
estiver mal escrito, ou uma foto referenciada não existir. Rode `./build.sh` antes do push para conferir.

**Carro vendido:** troque `status` para `vendido`. Ele continua no site, no fim da home, com o selo "Vendido"; a
página ganha a faixa "Este carro já foi vendido" e perde os botões de WhatsApp.

## Ver localmente

```bash
cp config.env.example config.env   # preencha (o config.env fica fora do git)
./build.sh                         # gera a dist/
python3 -m http.server 8080 --directory dist
```

Para links absolutos apontando para o servidor local, use `SITE_URL=http://localhost:8080` no `config.env`.
O `http.server` do Python não faz o que a função do CloudFront faz: abra as páginas dos carros com a barra final
(`/carros/<slug>/`).

## Deploy

Push na `main` (ou **Actions → Deploy → Run workflow**). O workflow:

1. **Checagens** (também em pull requests, sem AWS): sintaxe dos scripts, build com valores fictícios (que valida
   todos os carros), arquivos referenciados e canonicals da `dist/`, `cfn-lint` no template.
2. **Deploy** (só na `main`): assume a role da AWS por OIDC (nenhuma chave guardada no GitHub), atualiza a stack
   `landing-audi-a3-1-8t-a-venda-f96239` (sa-east-1) por change set — **se alguma mudança substituir um recurso,
   nada é executado** —, gera a `dist/`, publica no S3, invalida o cache e faz um teste de fumaça (home, a página de
   cada carro, o 301 sem a barra final, o 404, uma foto e o vídeo de cada carro).

### Configuração (Settings → Secrets and variables → Actions)

Tudo é **variable**, exceto o `WHATSAPP`, que é **secret**: o repositório é público, e os logs do Actions mostram
os valores das variables (os secrets aparecem como `***`).

| Variable | Valor |
|---|---|
| `AWS_ROLE_ARN` | saída `GitHubDeployRoleArn` da stack do anúncio |
| `APP_DOMAIN` | `motors.enoque.dev` |
| `APP_CERTIFICATE_ARN` | certificado ACM curinga `*.enoque.dev` (us-east-1) |
| `PUBLIC_READ` | `sim` ou `nao` (ver "Bucket privado"); sem padrão |
| `WHATSAPP` (secret) | número com DDI e DDD, só dígitos |
| `CIDADE` | cidade padrão dos carros, ex.: `São Paulo, SP` |
| `GA_ID` | (opcional) GA4 do portal, `G-0MQS7WYZVK` |

### Role do GitHub (uma stack só)

A role que o GitHub Actions assume (`GitHubDeployRole`) é um recurso da própria stack do anúncio. Ela pode atualizar
esta stack, o bucket, a distribuição, a OAC e a função do índice, publicar os arquivos e invalidar o cache — e **nenhuma permissão de
IAM**: o GitHub não consegue alterar a própria role nem criar outra. Usa o provedor OIDC que já existe na conta.

Por isso, a primeira aplicação (que cria a role) e qualquer mudança futura na role são feitas **localmente**, com
credenciais de administrador; no CI, um change set que mexa em IAM é recusado antes de executar:

```bash
LEITURA_PUBLICA=sim APP_DOMAIN=motors.enoque.dev APP_CERTIFICATE_ARN=arn:aws:acm:us-east-1:... \
  ./infra/atualizar-stack.sh
aws cloudformation describe-stacks --region sa-east-1 --stack-name landing-audi-a3-1-8t-a-venda-f96239 \
  --query "Stacks[0].Outputs[?OutputKey=='GitHubDeployRoleArn'].OutputValue" --output text   # → AWS_ROLE_ARN
```

O trust aceita só a branch `main` deste repositório, comparando o `sub` do token por igualdade exata
(`repo:enoqueleal/motors.enoque.dev:ref:refs/heads/main` ou a forma com IDs). O passo "Identidade OIDC" do workflow
mostra o `sub` recebido; se a AWS recusar a role, compare com a `GitHubDeployRole` em `infra/site-estatico.yaml`.

### DNS

No Cloudflare: CNAME `motors` → `d363bmmeiia1pv.cloudfront.net`, **DNS only** (o certificado é o do CloudFront).

### Conferir uma mudança de infraestrutura antes do push

```bash
LEITURA_PUBLICA=sim APP_DOMAIN=motors.enoque.dev APP_CERTIFICATE_ARN=arn:aws:acm:us-east-1:... \
  ./infra/atualizar-stack.sh --teste
```

Cria o change set, mostra as mudanças, confere que nada é substituído e o apaga sem executar.

## Índice das pastas (CloudFront Function)

Com o bucket privado, o CloudFront só entrega `index.html` na raiz. A função `IndiceDasPastas` (viewer-request,
`cloudfront-js-2.0`, na mesma stack) completa o resto:

| Pedido | Resultado |
|---|---|
| `/carros/<slug>/` | entrega `/carros/<slug>/index.html` |
| `/carros/<slug>` (sem barra) | 301 para `/carros/<slug>/`, mantendo a query string |
| qualquer outro caminho | passa sem mudança (inexistente vira 404 com a página de erro) |

Custa centavos (as primeiras 2 milhões de execuções do mês são grátis). A função é criada numa aplicação local,
porque também muda a permissão da role do GitHub; mudanças só no código dela passam pelo workflow normalmente.

## Bucket privado (OAC) em duas etapas

O CloudFront lê o bucket pelo Origin Access Control. A troca do bucket público para o privado é feita em duas etapas,
para nenhuma borda do CloudFront ficar sem acesso enquanto a distribuição propaga:

1. **Etapa A** — `PUBLIC_READ=sim`: o CloudFront já lê pelo OAC; o bucket ainda aceita leitura pública e mantém o site estático do S3.
2. **Etapa B** — depois de a etapa A passar no teste de fumaça: `PUBLIC_READ=nao` e **Run workflow**. Sai a leitura
   pública e o site estático; o bloqueio de acesso público fica todo ativo.

Apagar a variable `PUBLIC_READ` faz o workflow falhar sem mexer na stack (o bucket nunca reabre por engano).

## Rollback

- Etapa B → A: `PUBLIC_READ=sim` e **Run workflow**.
- Infraestrutura: reverter o commit do template e fazer push (o change set volta a configuração anterior).
- Conteúdo: reverter o commit e fazer push.

O bucket (`DeletionPolicy: Retain`) e a distribuição nunca são apagados pelo deploy.

## Regras do template

Não mude os nomes lógicos (`Bucket`, `PoliticaLeituraPublica`, `AcessoDaOrigem`, `IndiceDasPastas`, `Distribuicao`, `GitHubDeployRole`) nem o `NomeDoBucket`:
isso recriaria o recurso. O `atualizar-stack.sh` recusa esses change sets de qualquer forma.
