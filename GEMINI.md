# CONTEXTO OFICIAL E DIRETRIZES — SUPORTE CAPTAÇÃO (GOOGLE SITES & GOOGLE WORKSPACE)

> [!IMPORTANT]
> **LEITURA OBRIGATÓRIA PARA O ANTIGRAVITY (CLEBER, CÁSSIO E VINÍCIUS)**
> Este repositório é **exclusivo do Portal Web / Google Sites do Suporte Captação (IBOPE)**, 100% separado dos robôs/executáveis do projeto `Monitor_Esportes`.
> Toda alteração no site, menus, tabelas, links Google Drive/Sheets ou relatórios deve ser feita e testada **aqui**.

---

## 1. Arquitetura e URLs Oficiais

- **Repositório GitHub:** `https://github.com/kimsuportecaptacao/SuporteCaptacao_GoogleSites` (branch `main`)
- **Publicação GitHub Pages / Portal:** `https://kimsuportecaptacao.github.io/SuporteCaptacao_GoogleSites/` (servido a partir da pasta `docs/`)
- **Google Sites Corporativo ("Suporte Captação") — Editor:** `https://sites.google.com/d/1s2CdLPpMn1pquKvFavcZef_fb-BgI3fR/edit` (ID: `1s2CdLPpMn1pquKvFavcZef_fb-BgI3fR`)
- **Pasta Oficial no Google Drive (`@ibope.com`) — Planilhas Editáveis:**
  - `Suporte Captação - Planilhas Editáveis (Google Sheets)` ID: `1WoK1c2PqHGPTl-HFXn0AapMJVmBfQoo4` (dentro de `Suporte Captação - Legacy` ID: `1o9cDh9tl17dBod7Tq1T_vk_c40pLxA91`, compartilhada com toda a equipe `@ibope.com`).
  - **Escala de trabalho 2026 (Google Sheets ao vivo):** `1VOIcgEBtHdtMvd2nS-RzVjNE1BBCgiZGqlSohCk4eIY` (`https://docs.google.com/spreadsheets/d/1VOIcgEBtHdtMvd2nS-RzVjNE1BBCgiZGqlSohCk4eIY/edit`).
  - Mapeamento global das **295 planilhas** em `config/google_drive_links.json` (injetado em `window.GOOGLE_DRIVE_LINKS`).

---

## 2. Estrutura do Projeto

- `scripts/build_portal_web.py`: **Gerador principal do Portal**. Lê `config/` + `docs/reports/index_*.json` e gera `portal_web/index.html` e `docs/index.html`.
- `config/google_drive_links.json`: Mapeamento direto `nome_arquivo -> URL Google Sheets/Drive (@ibope.com)` para abertura em 1 clique sem modal.
- `config/sharepoint_portal_master_data.json`: Base unificada com **21 drives** (incluindo árvores completas como `Acesso Remoto > Guatemala > Bloco 02` e relatórios locais) e **46 listas** com colunas não nulas.
- `config/sharepoint_user_lookup.json`: Mapeamento de `LookupId -> Nome completo` dos analistas/técnicos.
- `docs/assets/logos/`: **139 logos oficiais** das emissoras (`SBT.png`, `Rede Bandeirantes.png`, `Rede TV.png`, `Rede Globo.png`, `Radio BR.png`, `Todos.png`, etc.).
- `docs/sheets/`: Planilhas autênticas (.xlsx/.xls) e snapshots em `docs/assets/rich_sheets/`.
- `docs/reports/`: PDFs de auditoria de **Futebol, YouTube e NBA** + índices `index_futebol.json`, `index_youtube.json`, `index_nba.json` (alimentados automaticamente pelo `Monitor_Esportes`).
- `scripts/sync_sheets_to_google_drive.py`: Upload/conversão em lote retomável de planilhas locais para o Google Drive `@ibope.com`.
- `scripts/google_apps_script_automation.js` + `scripts/api_portal_google_powershell.ps1`: Integração Google Apps Script / PowerShell (`Streaming`, `Painel de Ocorrências` e `Redmine` com 47 colunas `PascalCase`).
- `catalogo_lista_redmine.txt`: Catálogo oficial das **47 colunas** da lista `Redmine` no padrão **PascalCase**.

---

## 3. Fluxo Obrigatório de Edição e Colaboração (Git + Antigravity)

1. **Antes de começar qualquer tarefa:** rodar `git pull origin main` para baixar relatórios e alterações dos colegas.
2. **Alterar somente o código-fonte (`scripts/build_portal_web.py`, `config/`, etc.) — nunca editar `docs/index.html` na mão**, pois ele é sobrescrito pelo build.
3. **Recompilar o portal:**
   ```powershell
   python scripts/build_portal_web.py
   ```
4. **Validação obrigatória ANTES de `git commit` / `git push`:**
   - **Encoding UTF-8:** Nunca usar `Get-Content | Set-Content` do PowerShell em `.html`, `.js` ou `.py` (causa mojibake). Usar ferramentas UTF-8 explícitas.
   - **Sintaxe JS e E2E Playwright/Selenium (proibido entregar sem rodar):**
     ```powershell
     pytest tests/test_sharepoint_parity_and_redmine_e2e.py tests/test_portal_web_e2e.py -v
     ```
   - Verificar 0 erros de `pageerror` e `console.error`.
5. **Publicação no GitHub:** `git add ...`, `git commit -m "..."`, `git push origin main` (nunca commitar `.env`, `secret.key`, tokens ou caches).

---

## 4. Regras de Ouro do Portal (Zero Dependência SharePoint)

1. **Zero links para `adgbl.sharepoint.com`**: Botões de abertura, download, visualização ou edição nunca podem redirecionar para o SharePoint. Relatórios abrem de `docs/reports/...` e planilhas editáveis abrem direto do Google Drive/Sheets (`GOOGLE_DRIVE_LINKS`).
2. **Proibido usar `window.confirm()`, `window.alert()` ou `window.prompt()`**: O Google Sites bloqueia caixas nativas dentro de iframes; usar sempre modais in-DOM (`showCustomDeleteModal`, `showToast`).
3. **Padrão da Lista Redmine (`Qualidade -> Redmine`):** Manter todas as **47 colunas** do `catalogo_lista_redmine.txt` em **PascalCase**, com coluna `Logo` renderizando `docs/assets/logos/*.png`, bolinha de status antes do `#ID`, abas rápidas `Andamento | Pendente | Resolvido | Todos os Itens` e ordenação padrão decrescente (mais recente no topo).
4. **Sincronização do inspetor:** Sempre preservar `drives` (árvore profunda de subpastas) e `columns` em `sharepoint_portal_master_data.json`.

---

## 5. Atualização Obrigatória e Autônoma do Google Apps Script (NUNCA delegar cópia manual ao usuário)

> [!CAUTION]
> **REGRA OBRIGATÓRIA PARA O AGENTE:** Sempre que houver qualquer alteração em `scripts/google_apps_script_automation.js`, **o próprio agente DEVE atualizar o projeto no Google Apps Script, publicar uma Nova Versão na implantação existente (sem mudar a URL) e validar ao vivo os endpoints HTTP.** É expressamente proibido pedir ao usuário para copiar e colar o código manualmente.

- **ID do Projeto Apps Script (`cleber.goncalves@ibope.com`):** `1RomrkwAgzuf0QSNr2aRXMyasmvKaWvXySaKcCv52neSVsiDRbN_Uo2Rr`
- **Deployment ID fixo (NUNCA criar nova URL):** `AKfycbwrnpbwpaD7vE9diI18AEHjSxgbruP7jJKV4sh2D88ooFsKMUN35h1WORrAf_pOZflw`
- **Web App URL Oficial:** `https://script.google.com/macros/s/AKfycbwrnpbwpaD7vE9diI18AEHjSxgbruP7jJKV4sh2D88ooFsKMUN35h1WORrAf_pOZflw/exec`
- **Pasta de Deploy `clasp`:** `apps_script_clasp/` (`.clasp.json`, `appsscript.json`, `Code.gs`)

### Fluxo Oficial em 1 Comando (`scripts/deploy_apps_script.py`):
1. **Deploy rápido via CLI (`clasp`, ~3 segundos):**
   ```powershell
   python scripts/deploy_apps_script.py --desc "Resumo objetivo da alteração"
   ```
   *(Valida sintaxe com `node -c`, sincroniza `apps_script_clasp/Code.gs`, envia com `clasp push --force`, publica nova versão no mesmo Deployment ID e executa smoke test HTTP ao vivo em `?format=json`, `?resource=permissions` e `?resource=redmine`.)*
2. **Autenticação única do `clasp` (caso `~/.clasprc.json` ainda não exista na máquina):**
   ```powershell
   python scripts/deploy_apps_script.py --login
   ```
   *(Se o script retornar código `2` indicando que o `clasp` ainda não foi autenticado na máquina, o agente deve assumir automaticamente o deploy via subagente de navegador `browser` na conta `cleber.goncalves@ibope.com`, e ao final rodar `python scripts/deploy_apps_script.py --verify` para comprovar HTTP 200 ao vivo.)*
3. **Validação rápida a qualquer momento (sem redeploy):**
   ```powershell
   python scripts/deploy_apps_script.py --verify
   ```
