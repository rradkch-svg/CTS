# Automação 100% na Nuvem e 100% Gratuita (`YouTube Shorts` + `TikTok` + `Instagram Reels`)

Este repositório publica automaticamente via **GitHub Actions** ([`.github/workflows/auto-publish.yml`](.github/workflows/auto-publish.yml)) + **agendamento nativo rolante no Buffer (`customScheduled`)** + fila idempotente ([`publish_queue.json`](publish_queue.json)).

## Arquitetura Confiável (Por que não depende mais do relógio do cron do GitHub)

O agendador `schedule` do GitHub Actions em repositórios públicos pode atrasar de **5 h a 14 h** ou até pular disparos em dias de pico. Para garantir publicação pontual às **14:17 BRT (`17:17:00Z`)** e **19:17 BRT (`22:17:00Z`)** todos os dias:

1. **GitHub Actions atua apenas como reabastecedor idempotente a cada 6 horas** (`23 1,7,13,19 * * *`), mantendo um **horizonte rolante de 6 slots futuros (3 dias × 2 vídeos/dia)** já pré-agendados dentro do agendador de produção do **Buffer** (`mode: "customScheduled"` + `dueAt` exato em ISO-8601 UTC).
2. **Teto diário duplo (`max_per_day = 2`):** o planejador (`src/cts_factory/publish/schedule.py`) contabiliza posts `published`, `scheduled`, `partial` e `submitted` tanto na **data UTC** quanto na **data local (`America/Sao_Paulo`)**, além de consultar os posts já agendados no Buffer (com limite de segurança de 8 posts/canal, abaixo do teto de 10 do plano Free).
3. **Proteção contra falhas parciais (`status: "partial"` + `--retry-partial`):** se 1 plataforma falhar (ex.: YouTube rejeitou, TikTok + Instagram passaram), o episódio é salvo como **`partial`** com `succeeded_platforms` e `failed_platforms`, o workflow **falha visivelmente (alerta)** enquanto ainda persiste `publish_queue.json`, e o modo **`retry_partial`** reenvia **apenas** para as plataformas faltantes sem nunca duplicar as que já publicaram.
4. **Persistência segura contra corrida de `git push`:** o workflow salva o estado atualizado, faz `git fetch` + `reset --hard` no topo atual da branch, executa `--merge-queue` (preservando novos episódios adicionados por PRs concorrentes sem regredir nenhum status) e tenta até 3 vezes.
5. **Observabilidade no Step Summary:** cada execução publica um resumo em Markdown no **GitHub Actions Step Summary** com tabela de slots, alertas de fila baixa (`⚠️ <= 4 pendentes` / `🚨 0 pendentes`), canais pausados no Buffer e diagnósticos de falhas parciais.

---

## Opção #1 (RECOMENDADA — 100% GRÁTIS nas 3 redes que monetizam!): `PUBLISH_PROVIDER = buffer`

O plano **Free do [Buffer](https://buffer.com/)** inclui **3 canais grátis para sempre** (**YouTube Shorts + TikTok >61s + Instagram Reels**), **API GraphQL oficial grátis** (3.000 requisições/mês, até **10 posts agendados por canal simultaneamente** — reabastecidos continuamente pelo horizonte rolante de 6 slots!), sem Google Cloud e sem vídeo travado em Privado no YouTube.

### Como configurar em 2 minutos (só 2 Secrets no GitHub!):
1. Crie uma conta grátis em **[buffer.com](https://buffer.com/)** e conecte seus **3 canais**: **YouTube**, **TikTok** e **Instagram**.
2. Acesse **[publish.buffer.com/settings/api](https://publish.buffer.com/settings/api)** e clique em **Create API Key** (copie a chave).
3. No GitHub (**Settings → Secrets and variables → Actions**), adicione apenas:
   - `PUBLISH_PROVIDER` = **`buffer`**
   - `PUBLISH_API_KEY` = *(cole sua API key do Buffer)*
   - *(Opcionais)* `BUFFER_API_URL`, `BUFFER_SHARE_MODE`, `BUFFER_ENABLE_FIRST_COMMENT` (`1` somente em plano pago do Buffer).
4. Teste em 5 segundos: **Actions → Auto-Publish Shorts → Run workflow → `mode = check_account`** — confirma os 3 canais (`youtube`, `tiktok`, `instagram`), alerta se alguma fila estiver pausada (`isQueuePaused`) e exibe a profundidade atual da fila agendada no Buffer sem postar nada.
5. Simule o horizonte rolante: **`mode = refill_schedule`** com **`dry_run = true`** — confira no **Step Summary** exatamente quais episódios serão agendados e para quais datas/horários exatos (`14:17 BRT` e `19:17 BRT`), sem alterar `publish_queue.json`.
6. Ative o reabastecimento imediato: **`mode = refill_schedule`** com **`dry_run = false`** — pré-agenda os próximos 6 slots (3 dias) no Buffer. A partir daí, o cron a cada 6 horas mantém o horizonte sempre cheio automaticamente!

---

## Opção #2 (Sem Google Cloud p/ Instagram Reels): `PUBLISH_PROVIDER = webhook` + Make.com

- Siga [`automation/MAKE_COM_SETUP.md`](automation/MAKE_COM_SETUP.md) e importe [`automation/make_com_blueprint.json`](automation/make_com_blueprint.json).
- Configure `PUBLISH_PROVIDER = webhook` e `PUBLISH_WEBHOOK_URL = <URL do Make>`.
- Em `--refill-schedule`, provedores sem agendamento nativo (`webhook`, `postiz`, `ayrshare`, `direct`) usam automaticamente o modo **catch-up de slot devido** (no máximo 1 slot vencido por execução, respeitando `max_per_day = 2`).
- Nota: no Make Free, o limite de arquivo binário é 5 MB (funciona grátis no Instagram Reels via URL; YouTube pelo Make exige Make Core).

---

## Opção #3 (API Oficial Direta): `PUBLISH_PROVIDER = direct`

### A. YouTube Shorts — 100% Grátis (~6 vídeos/dia, ~180/mês, funciona até em repo privado!)
Envia o `.mp4` em binário direto para a **YouTube Data API v3** (10.000 unidades/dia grátis do Google), já com:
- Título otimizado (com sanitização automática de `<`/`>`), `categoryId=28` (*Science & Technology*), `tags[]`, idioma `en-US`, `selfDeclaredMadeForKids=false`, `containsSyntheticMedia=false`
- Capa customizada (`cover.jpg`), primeiro comentário automático (`pinned_comment`), agendamento nativo (`scheduled_date`) e playlist opcional (`YOUTUBE_PLAYLIST_ID`).

#### Como obter os 3 Secrets do YouTube em 3 minutos (100% pelo navegador, sem instalar nada!):
1. Acesse **[Google Cloud Console](https://console.cloud.google.com/)** → crie um projeto grátis (ex.: `FailSafeLab`) → em **APIs e Serviços → Biblioteca**, ative **YouTube Data API v3**.
2. Configure e publique o app OAuth (para o `refresh_token` **nunca expirar em 7 dias**):
   - No menu lateral do Google Cloud Console, abra **Google Auth Platform → Público-alvo** *(ou **APIs e Serviços → Tela de permissão OAuth**)* → clique em **Começar / Primeiros passos**, escolha **Externo**, preencha o nome do app e seu e-mail, e salve.
   - Ainda na aba **Público-alvo (Audience)**, em **Status de publicação** (onde aparece **Testando / Testing**), clique no botão **"PUBLICAR APLICATIVO" (Publish app)** → **Confirmar**.
   - **Não precisa enviar para verificação do Google** para usar na sua própria conta! Quando você autorizar no passo 4, o Google vai mostrar o aviso *"O Google não verificou este app"* → basta clicar em **Avançado → Acessar [seu app] (não seguro) → Continuar**.
   - *(Obs. da política do YouTube: projetos novos que ainda não fizeram a [auditoria gratuita da YouTube API](https://support.google.com/youtube/contact/yt_api_form) têm vídeos enviados bloqueados como **Privado** até você aprovar a auditoria ou mudar para Público em 1 clique no YouTube Studio — mas o vídeo já sobe 100% pronto com título, capa, tags e descrição.)*
3. Em **Google Auth Platform → Clientes** *(ou **APIs e Serviços → Credenciais → Criar credenciais → ID do cliente OAuth**)* → tipo **Aplicativo da Web**:
   - Em **URIs de redirecionamento autorizados**, adicione:
     `https://developers.google.com/oauthplayground`
   - Copie o **ID do cliente** (`YOUTUBE_CLIENT_ID`) e a **Chave secreta** (`YOUTUBE_CLIENT_SECRET`).
4. Abra **[Google OAuth Playground](https://developers.google.com/oauthplayground/)**:
   - Clique na **engrenagem (⚙️)** no canto superior direito → marque **"Use your own OAuth credentials"** → cole seu `Client ID` e `Client Secret`.
   - No painel esquerdo (**Step 1**), selecione ou cole estes 3 escopos:
     - `https://www.googleapis.com/auth/youtube.upload`
     - `https://www.googleapis.com/auth/youtube.force-ssl`
     - `https://www.googleapis.com/auth/youtube.readonly`
   - Clique em **Authorize APIs** e faça login na conta do seu canal do YouTube.
   - No **Step 2**, clique em **Exchange authorization code for tokens** e copie o **`refresh_token`**.
   *(Se preferir rodar localmente em Python, também incluímos `python3 scripts/get_youtube_refresh_token.py`.)*
5. No GitHub (**Settings → Secrets and variables → Actions**), configure:
   - `PUBLISH_PROVIDER` = **`direct`**
   - `YOUTUBE_CLIENT_ID` = *(seu Client ID)*
   - `YOUTUBE_CLIENT_SECRET` = *(seu Client Secret)*
   - `YOUTUBE_REFRESH_TOKEN` = *(seu Refresh Token)*
   - `YOUTUBE_PLAYLIST_ID` *(opcional)* = ID da playlist do canal (ex.: `PLxxxxxxxxxxxx`)

---

### B. Instagram Reels — 100% Grátis (Meta Graph API oficial)
Envia Reels diretamente com `cover.jpg`, legenda completa + hashtags, `share_to_feed=true`, `audio_name` e primeiro comentário automático.

> **Nota importante sobre a API oficial da Meta:** diferente do YouTube (que aceita upload binário direto), a Meta baixa o vídeo por URL HTTPS. Portanto, para Instagram direto funcionar, o repositório `CTS` precisa estar **público** OU você configura `PUBLISH_MEDIA_BASE_URL` apontando para um bucket gratuito (ex.: Cloudflare R2 — 10 GB grátis). Se você só configurar o YouTube agora, o conector `direct` **já publica normalmente no YouTube** e apenas pula o Instagram até você adicionar os 2 Secrets abaixo!

#### Como obter os 2 Secrets do Instagram em 3 minutos:
1. Sua conta do Instagram deve ser **Profissional (Criador ou Comercial)** vinculada a uma **Página do Facebook**.
2. Acesse **[Meta for Developers](https://developers.facebook.com/apps/)** → **Criar App** (tipo *Empresa / Business*) → adicione o produto **Instagram Graph API**.
3. Abra o **[Graph API Explorer](https://developers.facebook.com/tools/explorer/)**:
   - Selecione seu App, clique em **Generate Access Token** com as permissões `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`, `pages_show_list`.
   - Estenda para **Long-Lived Token (60 dias)** no **[Access Token Debugger](https://developers.facebook.com/tools/debug/accesstoken/)** (*Extend Access Token*).
   - Para pegar seu `IG_USER_ID`, consulte no Explorer: `me/accounts?fields=instagram_business_account` e copie o `id` dentro de `instagram_business_account`.
4. No GitHub (**Settings → Secrets and variables → Actions**), adicione:
   - `IG_USER_ID` = *(ID numérico da conta Instagram Business/Creator)*
   - `IG_ACCESS_TOKEN` = *(seu Long-Lived Access Token)*

---

## Modos Manuais no GitHub Actions (`Run workflow`)

| `mode` | O que faz |
|---|---|
| `refill_schedule` *(padrão)* | Reabastece o horizonte rolante de 6 slots (`14:17` & `19:17 BRT`, 2/dia UTC+BRT) no Buffer `customScheduled` (ou catch-up de 1 slot em provedores sem agendamento nativo). |
| `publish_now` | Publica imediatamente (`count` episódios, ou `--episode` / `--scheduled_date` específicos). |
| `retry_partial` | Reenvia **somente** as plataformas que falharam em episódios parciais (incluindo registros legados como `ep06` e `ep08`), sem nunca duplicar plataformas já publicadas. |
| `check_account` | Diagnóstico somente leitura: lista organizações/canais conectados, fila agendada e alerta se algum canal estiver pausado. |
| `sync_only` | Descobre novos episódios aprovados no QA em `episodios/` e atualiza `publish_queue.json`. |

> Por segurança, disparos manuais vêm com **`dry_run = true`** marcado por padrão (não chama APIs externas nem altera `publish_queue.json`). O cron automático (`schedule`) executa sempre com `mode = refill_schedule` e `dry_run = false`.

---

## Outros Conectores Suportados (opcionais)

- **`upload_post`**: Upload-Post.com (`PUBLISH_API_KEY`, `UPLOAD_POST_USER` — plano Free limitado a 10 uploads/mês; suporta agendamento nativo em `refill_schedule`).
- **`postiz`**: Postiz Cloud ou self-hosted (`PUBLISH_API_KEY`, `POSTIZ_INTEGRATION_IDS`, `POSTIZ_BASE_URL`).
- **`ayrshare`**: Ayrshare (`PUBLISH_API_KEY`, `PUBLISH_MEDIA_BASE_URL`).
- **`webhook`**: n8n / Make.com / Zapier (`PUBLISH_WEBHOOK_URL`, `PUBLISH_API_KEY` opcional).

---

## Comandos Úteis (Local ou CI — zero dependências `pip`)

```bash
# Testar credenciais configuradas (buffer, direct ou upload_post) sem postar nada
PYTHONPATH=src python3 -m cts_factory.publish --check-account

# Simular o reabastecimento do horizonte rolante (6 slots a 14:17 e 19:17 BRT) sem tocar publish_queue.json
PYTHONPATH=src python3 -m cts_factory.publish --refill-schedule --dry-run

# Reenviar apenas plataformas faltantes em episódios com falha parcial (preview seguro)
PYTHONPATH=src python3 -m cts_factory.publish --retry-partial --count 5 --dry-run

# Atualizar publish_queue.json após criar novos episódios aprovados no QA
PYTHONPATH=src python3 -m cts_factory.publish --sync-only
```
