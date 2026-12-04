"""Testes E2E para RBAC por usuário/grupo, coluna Escopo com todo conteúdo do site, restrição estrita de Permissões a Administradores e fluxo de Solicitação + Alerta."""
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

        # 1. Na aba Permissões (somente Administradores), verificar Maria Simone corrigida + coluna Escopo interativa
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(300)
        assert page.locator("#pane-permissoes.active").count() == 1

        maria_row = page.locator("#perms-table-body tr", has_text="Maria Simone De Santana Matos")
        assert maria_row.count() == 1, "Linha da Maria Simone não encontrada na aba Permissões"
        maria_text = maria_row.inner_text()
        assert "Leitor" in maria_text and "Visitante (read)" in maria_text, f"Maria Simone deveria ser Leitor/Visitante: {maria_text}"
        assert "Edição (write)" not in maria_text, f"Maria Simone não deveria ter Edição (write) por padrão: {maria_text}"
        assert maria_row.locator(".rbac-scope-cell-btn").count() == 1
        assert maria_row.locator("button", has_text="Editar").count() == 1

        # Verificar que alertas de solicitação NÃO aparecem sem solicitações pendentes
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # 2. Abrir o seletor da coluna "Escopo" direto na linha da Maria Simone e confirmar que lista TODO o conteúdo do site (46 itens)
        maria_row.locator(".rbac-scope-cell-btn").click()
        page.wait_for_timeout(250)
        popover = page.locator("#rbac-scope-popover")
        assert popover.is_visible(), "Popover da coluna Escopo deve abrir"
        assert popover.locator(".rbac-item-row").count() == 46, "Coluna Escopo deve listar todos os 46 conteúdos do site"
        assert "Painel de Ocorrências" in popover.inner_text()
        assert "Programação Streaming" in popover.inner_text()
        assert "Análise de Dados" in popover.inner_text()
        assert "Links de Internet dos Parceiros" in popover.inner_text()

        # Liberar APENAS Programação Streaming (Leitura) direto pela lista da coluna Escopo, mantendo Painel de Ocorrências bloqueado
        popover.locator(".rbac-item-row[data-scope-item='streaming'] select").select_option("read")
        page.wait_for_timeout(200)
        popover.locator("button", has_text="Concluir").click()
        page.wait_for_timeout(200)

        # 3. Trocar para o perfil da Maria Simone no seletor superior
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(300)

        # Maria Simone NÃO deve ver aba Permissões nem acessar se tentar abrir direto (somente Administradores!)
        assert not page.locator("#nav-tab-permissoes").is_visible()
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(200)
        assert not page.locator("#pane-permissoes.active").count() == 1, "Aba Permissões deve ser exclusiva para Administradores"
        assert page.locator("#pane-access-denied.active").count() == 1
        assert "Exclusiva de Administradores" in page.locator("#pane-access-denied").inner_text()

        # Programação Streaming deve abrir em Leitura (porque foi liberado na coluna Escopo), mas Painel de Ocorrências continua bloqueado!
        page.evaluate("() => showPane('streaming', 'Programação Streaming')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-streaming.active").count() == 1
        assert page.locator("#global-readonly-banner").is_visible()
        assert not page.locator("#pane-streaming .sp-btn-new").is_visible()

        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-access-denied.active").count() == 1, "Painel de Ocorrências deve continuar bloqueado"

        # 4. Maria Simone solicita permissão de Escrita no Painel de Ocorrências
        page.select_option("#inline-req-level", "write")
        page.fill("#inline-req-reason", "Preciso acompanhar e registrar ocorrências do turno")
        page.locator("#form-inline-access-request button[type='submit']").click()
        page.wait_for_timeout(300)

        # Não-administradores (Maria Simone e Operador) NÃO veem o alerta de proprietários nem acessam Permissões
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        page.select_option("#user-role-select", "operador")
        page.wait_for_timeout(200)
        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(150)
        assert not page.locator("#pane-permissoes.active").count() == 1, "Operador não pode acessar página de Permissões"

        # 5. Administrador / Proprietário (Cleber) entra, vê alerta exclusivo e aprova
        page.select_option("#user-role-select", "admin")
        page.wait_for_timeout(300)
        assert page.locator("#owner-access-requests-bell").is_visible(), "Administrador/Proprietário deve ver sino de solicitações"
        assert "1" in page.locator("#owner-requests-count").inner_text()
        assert page.locator("#owner-pending-alert-bar").is_visible(), "Administrador/Proprietário deve ver alerta"
        assert "Maria Simone" in page.locator("#owner-pending-alert-text").inner_text()

        page.locator("#owner-access-requests-bell").click()
        page.wait_for_timeout(300)
        assert page.locator("#pane-permissoes.active").count() == 1
        assert page.locator("#owner-requests-panel").is_visible()
        page.locator("#owner-requests-list button", has_text="Aprovar").first.click()
        page.wait_for_timeout(300)

        assert not page.locator("#owner-access-requests-bell").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # 6. Testar que a aprovação refletiu de fato em Painel de Ocorrências para Maria Simone + persiste no reload!
        page.reload()
        page.wait_for_timeout(600)
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(300)

        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-ocorrencias.active").count() == 1, "Maria Simone agora deve acessar Ocorrências"
        assert page.locator("#pane-ocorrencias .sp-btn-new").is_visible(), "Maria Simone agora deve ter + Novo em Ocorrências"
        assert page.locator("#btn-grid-oco").is_visible(), "Maria Simone agora deve ter Modo Grade em Ocorrências"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()
