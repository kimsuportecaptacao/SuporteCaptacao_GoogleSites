# Suporte Captação — Portal Web & Google Sites (IBOPE)

Repositório oficial dedicado ao Portal Web / Google Sites do **Suporte Captação**, separado do projeto de agentes/executáveis (`Monitor_Esportes`) para edição colaborativa em equipe via GitHub + Antigravity.

- **Portal Online (GitHub Pages):** `https://kimsuportecaptacao.github.io/SuporteCaptacao_GoogleSites/`
- **Pasta Google Drive `@ibope.com` (Planilhas Editáveis):** `Suporte Captação - Planilhas Editáveis (Google Sheets)`

## Como configurar no seu computador (Cássio / Vinícius)

1. Aceite o convite de **Collaborator** no GitHub (`kimsuportecaptacao/SuporteCaptacao_GoogleSites`).
2. Clone o repositório usando sua conta GitHub pessoal (via Git Credential Manager ou `gh auth login`):
   ```powershell
   git clone https://github.com/kimsuportecaptacao/SuporteCaptacao_GoogleSites.git
   cd SuporteCaptacao_GoogleSites
   ```
3. Instale dependências Python/testes caso ainda não tenha:
   ```powershell
   pip install pytest playwright selenium openpyxl requests
   playwright install chromium
   ```
4. Abra a pasta `SuporteCaptacao_GoogleSites` no **Antigravity** — o arquivo `GEMINI.md` já contém todo o contexto, regras e mapa do projeto.

## Fluxo diário de trabalho

```powershell
git pull origin main
# (fazer alterações / pedir ajustes no Antigravity)
python scripts/build_portal_web.py
pytest tests/test_sharepoint_parity_and_redmine_e2e.py tests/test_portal_web_e2e.py -v
git add -A
git commit -m "feat(portal): descricao da melhoria"
git push origin main
```
