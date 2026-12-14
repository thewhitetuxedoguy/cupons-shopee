# Cupons Shopee

Página com cupons da Shopee Brasil que se atualiza sozinha todo dia, por volta das 7h30 (horário de Brasília).

## Como funciona

1. Todo dia, uma rotina do GitHub Actions (`.github/workflows/atualizar.yml`) roda o coletor `coletor/coletar.py`.
2. O coletor lê as páginas públicas de cupons da Shopee no Cuponomia, Pelando, Thiago Rodrigo, Méliuz e Cuponation.
3. Ele junta os códigos, tira os que aparecem como expirados e escreve `docs/index.html` (a página) e `docs/dados.json` (os dados).
4. O GitHub Pages publica a pasta `docs` num link fixo.

Não depende de ChatGPT, Claude nem de baixar arquivos: o próprio GitHub faz tudo.

## Quando uma fonte falha

- Se um site não abrir, os outros seguem. A página avisa quais fontes faltaram.
- Os cupons que vinham desse site continuam por até 5 dias, marcados como "aguardando nova consulta".
- Se nenhum site abrir, a página anterior fica como está e a rotina aparece com erro na aba **Actions**. O GitHub manda um e-mail avisando.

## Ligar o GitHub Pages (uma vez só)

O GitHub Pages grátis só funciona em repositório público.

1. No repositório, abra **Settings** > **General** e, em **Danger Zone**, use **Change visibility** para deixá-lo público (se ainda estiver privado).
2. Abra **Settings** > **Pages**.
3. Em **Build and deployment**, escolha **Deploy from a branch**, a branch **main** e a pasta **/docs**. Clique em **Save**.
4. Em um ou dois minutos o link aparece no topo dessa tela, no formato `https://SEU-USUARIO.github.io/cupons-shopee/`.

## Rodar na hora

Na aba **Actions**, abra **Atualizar cupons** e clique em **Run workflow**.

## Mudar o horário

No arquivo `.github/workflows/atualizar.yml`, a linha `cron: "30 10 * * *"` está em UTC. Brasília é UTC-3, então 10h30 UTC = 7h30 em Brasília. O GitHub pode atrasar a rotina alguns minutos em horários de muito uso.

## Testar no computador

```
python3 testes/teste.py
```

O teste usa páginas de exemplo da pasta `testes/paginas` e simula três sites fora do ar.

## Aviso

Os códigos vêm de sites de cupons, não da Shopee. Muitos cupons só aparecem dentro do app e dependem da conta. Confirme o desconto antes de pagar.
