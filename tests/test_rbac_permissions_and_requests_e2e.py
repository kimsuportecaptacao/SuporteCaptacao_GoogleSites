"""Testes E2E para RBAC por usuário/grupo, editor de Escopo e fluxo de Solicitação + Alerta para Proprietários."""
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
PORTAL_HTML = ROOT_DIR / "docs" / "index.html"


def test_rbac_scope_editor_maria_simone_and_access_requests_e2e():
    assert PORTAL_HTML.exists(), f"Portal não encontrado em {PORTAL_HTML}"
    url = PORTAL_HTML.as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE.error: {msg.text}") if msg.type == "error" else None)

        page.goto(url)
        page.wait_for_timeout(600)
        page.evaluate("() => localStorage.clear()")
        page.reload()
        page.wait_for_timeout(600)

        # 1. Na aba Permissões (como Proprietário), verificar Maria Simone corrigida + botão Editar
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(300)
        assert page.locator("#pane-permissoes.active").count() == 1

        maria_row = page.locator("#perms-table-body tr", has_text="Maria Simone De Santana Matos")
        assert maria_row.count() == 1, "Linha da Maria Simone não encontrada na aba Permissões"
        maria_text = maria_row.inner_text()
        assert "Leitor" in maria_text and "Visitante (read)" in maria_text, f"Maria Simone deveria ser Leitor/Visitante: {maria_text}"
        assert "Edição (write)" not in maria_text, f"Maria Simone não deveria ter Edição (write) por padrão: {maria_text}"
        assert maria_row.locator("button", has_text="Editar").count() == 1
        assert maria_row.locator("button", has_text="Testar").count() == 1

        # Verificar que alertas de solicitação NÃO aparecem sem solicitações pendentes
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # 2. Trocar para o perfil real da Maria Simone no seletor superior
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(300)

        # Maria Simone NÃO deve ver aba Permissões nem painel/alerta de proprietários
        assert not page.locator("#nav-tab-permissoes").is_visible()
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # Maria Simone NÃO deve acessar Área Operacional (ex: ocorrências / streaming) -> deve abrir tela de acesso restrito
        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-access-denied.active").count() == 1, "Área Operacional deve bloquear Maria Simone por padrão"
        assert not page.locator("#pane-ocorrencias.active").count() == 1

        # Maria Simone PODE acessar Qualidade -> Redmine em modo Somente Leitura
        page.evaluate("() => showPane('redmine', 'Redmine')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-list-viewer.active").count() == 1
        assert page.locator("#global-readonly-banner").is_visible()
        assert not page.locator("#pane-list-viewer .sp-btn-new").is_visible()
        assert not page.locator("#btn-grid-generic").is_visible()

        # 3. Maria Simone solicita permissão de Escrita na Área Operacional
        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(200)
        assert page.locator("#pane-access-denied.active").count() == 1
        page.select_option("#inline-req-level", "write")
        page.fill("#inline-req-reason", "Preciso acompanhar e registrar ocorrências do turno")
        page.locator("#form-inline-access-request button[type='submit']").click()
        page.wait_for_timeout(300)

        # Como Maria Simone NÃO é proprietária, ela NÃO pode ver o alerta de aprovação de proprietários!
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # Operador também NÃO pode ver o alerta exclusivo de proprietários
        page.select_option("#user-role-select", "operador")
        page.wait_for_timeout(200)
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # 4. Proprietário (Cleber) entra e recebe o alerta exclusivo no site + pode aprovar
        page.select_option("#user-role-select", "admin")
        page.wait_for_timeout(300)
        assert page.locator("#owner-access-requests-bell").is_visible(), "Proprietário deve ver sino de solicitações"
        assert "1" in page.locator("#owner-requests-count").inner_text()
        assert page.locator("#owner-pending-alert-bar").is_visible(), "Proprietário deve ver banner de alerta de solicitação"
        assert "Maria Simone" in page.locator("#owner-pending-alert-text").inner_text()

        # Abrir gerenciador na aba Permissões e aprovar
        page.locator("#owner-access-requests-bell").click()
        page.wait_for_timeout(300)
        assert page.locator("#pane-permissoes.active").count() == 1
        assert page.locator("#owner-requests-panel").is_visible()
        assert "Maria Simone" in page.locator("#owner-requests-list").inner_text()

        page.locator("#owner-requests-list button", has_text="Aprovar").first.click()
        page.wait_for_timeout(300)

        # Alerta deve sumir após aprovação
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # 5. Testar que a aprovação refletiu de fato para Maria Simone!
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(300)
        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-ocorrencias.active").count() == 1, "Maria Simone agora deve acessar Ocorrências"
        assert page.locator("#pane-ocorrencias .sp-btn-new").is_visible(), "Maria Simone agora deve ter botão + Novo em Ocorrências"
        assert page.locator("#btn-grid-oco").is_visible(), "Maria Simone agora deve ter Modo Grade em Ocorrências"

        # 6. Proprietário edita escopo via Modal simples (Escopo: Qualidade -> Escrita, Operacional -> Sem Acesso) e verifica persistência
        page.select_option("#user-role-select", "admin")
        page.wait_for_timeout(250)
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(250)
        maria_row = page.locator("#perms-table-body tr", has_text="Maria Simone De Santana Matos")
        maria_row.locator("button", has_text="Editar").click()
        page.wait_for_timeout(250)
        assert page.locator("#modal-new-perm").is_visible()

        # Na matriz de escopo do modal: Operacional -> Sem Acesso, Qualidade -> Escrita
        page.locator(".rbac-scope-row[data-scope-row='operacional'] button", has_text="Sem Acesso").click()
        page.locator(".rbac-scope-row[data-scope-row='qualidade'] button", has_text="Escrita").click()
        page.locator("#btn-save-perm-submit").click()
        page.wait_for_timeout(300)

        # Recarregar página e verificar que persistiu e reflete de fato
        page.reload()
        page.wait_for_timeout(600)
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(300)

        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(200)
        assert page.locator("#pane-access-denied.active").count() == 1, "Operacional deve estar bloqueado após edição no modal"

        page.evaluate("() => showPane('redmine', 'Redmine')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-list-viewer.active").count() == 1
        assert page.locator("#pane-list-viewer .sp-btn-new").is_visible(), "Qualidade (Redmine) deve estar com Escrita liberada"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()
