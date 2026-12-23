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

        # Verificar que o sino de notificações fica sempre visível para Admin (em estado idle com 0), e o banner de alerta só aparece com pendências
        assert page.locator("#owner-access-requests-bell").is_visible()
        assert "is-idle" in (page.locator("#owner-access-requests-bell").get_attribute("class") or "")
        assert page.locator("#owner-requests-count").inner_text().strip() == "0"
        assert page.locator("#btn-sync-gdrive-perms").is_visible()
        assert not page.locator("#owner-pending-alert-bar").is_visible()

        # 2. Abrir o seletor da coluna "Escopo" direto na linha da Maria Simone e confirmar que lista TODO o conteúdo do site (47 itens)
        maria_row.locator(".rbac-scope-cell-btn").click()
        page.wait_for_timeout(250)
        popover = page.locator("#rbac-scope-popover")
        assert popover.is_visible(), "Popover da coluna Escopo deve abrir"
        assert popover.locator(".rbac-item-row").count() == 47, "Coluna Escopo deve listar todos os 47 conteúdos do site"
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
        assert page.locator("#owner-notif-drawer.open").is_visible(), "Drawer de notificações do Admin deve abrir ao clicar no sino"
        assert "Maria Simone" in page.locator("#owner-notif-drawer-body").inner_text()
        page.locator("#owner-notif-drawer-body button", has_text="Aprovar").first.click()
        page.wait_for_timeout(300)

        assert page.locator("#owner-access-requests-bell").is_visible()
        assert "is-idle" in (page.locator("#owner-access-requests-bell").get_attribute("class") or "")
        assert page.locator("#owner-requests-count").inner_text().strip() == "0"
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


def test_rbac_maria_simone_per_list_write_reflection():
    assert PORTAL_HTML.exists(), f"Arquivo não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri(), wait_until="domcontentloaded")
        page.wait_for_timeout(500)

        # 1. Admin abre Permissões e edita Maria Simone dando Escrita apenas em listas específicas
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(200)
        page.evaluate("() => openEditPermModal('maria.matos@ibope.com')")
        page.wait_for_timeout(200)

        for item_id in ["redmine", "backup", "links_parceiros"]:
            sel = page.locator(f"#perm-scope-matrix-body [data-scope-item='{item_id}'] select")
            sel.select_option("write")
        page.locator("#btn-save-perm-submit").click()
        page.wait_for_timeout(250)

        # 2. Troca para Maria Simone e verifica que Redmine tem escrita real (Novo, Modo Grade, Excluir, Modal Editável)
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(200)
        page.evaluate("() => showPane('redmine', 'Redmine')")
        page.wait_for_timeout(250)

        assert page.locator("#pane-list-viewer.active").count() == 1
        assert not page.locator("#global-readonly-banner").is_visible(), "Lista com Escrita não deve mostrar banner somente leitura"
        assert page.locator("#pane-list-viewer .sp-btn-new").is_visible(), "+ Novo deve aparecer em lista com Escrita"
        assert page.locator("#btn-grid-generic").is_visible(), "Modo Grade deve aparecer em lista com Escrita"

        page.locator("#list-viewer-tbody .check-item-generic").first.check()
        page.wait_for_timeout(150)
        assert page.locator("#btn-delete-generic").is_visible(), "Botão Excluir deve aparecer em lista com Escrita ao marcar item"

        # Double-click na linha deve ativar o Modo de Edição em Grade na lista com Escrita
        page.locator("#list-viewer-tbody tr").first.locator("td").nth(1).dblclick()
        page.wait_for_timeout(200)
        assert page.locator("#generic-grid-mode-alert").is_visible(), "Double-click na linha deve ativar Modo Grade"
        page.evaluate("() => toggleGenericListGridEdit()")
        page.wait_for_timeout(150)

        # Abrir modal de edição do item deve mostrar botão Salvar em lista com Escrita
        page.evaluate("() => openEditListItemModal(0)")
        page.wait_for_timeout(200)
        assert page.locator("#modal-new-list-item").is_visible()
        assert page.locator("#modal-new-list-item button[type='submit']").is_visible(), "Modal de item deve permitir Salvar em lista com Escrita"
        page.evaluate("() => closeNewListItemModal()")
        page.wait_for_timeout(150)

        # 3. Abrir Drive Documentos (somente Leitura) e filtrar — Modo Grade e lixeira devem continuar ocultos
        page.evaluate("() => showPane('documentos', 'Documentos')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-drive-viewer.active").count() == 1
        assert page.locator("#global-readonly-banner").is_visible(), "Drive somente leitura deve mostrar banner somente leitura"
        assert not page.locator("#pane-drive-viewer .btn-grid-edit").is_visible(), "Modo Grade deve ficar oculto no Drive somente leitura"
        page.fill("#drive-viewer-search", "a")
        page.wait_for_timeout(200)
        visible_deletes = page.evaluate("""() => Array.from(document.querySelectorAll('#drive-viewer-tbody .btn-doc-delete')).filter(el => el.offsetParent !== null).length""")
        assert visible_deletes == 0, "Botões de lixeira no Drive devem permanecer ocultos após filtrar em modo Leitura"

        # 4. Abrir com ?user=maria.matos@ibope.com trava o seletor de perfil para quem sofre a regra
        page.goto(PORTAL_HTML.as_uri() + "?user=maria.matos@ibope.com", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        assert page.locator("#user-role-select").is_disabled(), "Usuário não-administrador vinculado não pode trocar seu próprio perfil"
        assert "maria.matos@ibope.com" in page.locator("#user-role-select").input_value().lower()

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_dev_config_site_admin_only_and_live_reflection_e2e():
    assert PORTAL_HTML.exists(), f"Arquivo não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset", wait_until="domcontentloaded")
        page.wait_for_timeout(500)

        # 1. Admin acessa DEV -> Config. do Site e altera subtítulo do portal
        page.evaluate("() => showPane('config_site', 'Config. do Site')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-config_site.active").count() == 1
        assert page.locator("#cfg-audit-cards > div").count() == 6

        page.fill("#cfg-site-title", "| Suporte Captação NOC")
        page.locator("#cfg-flow-subtabs button[data-cfg-tab='sla_redmine']").click()
        page.wait_for_timeout(150)
        page.fill("#cfg-sla-24h", "12")
        page.fill("#cfg-sla-48h", "36")
        page.fill("#cfg-sla-pendente-days", "3")
        page.fill("#cfg-sla-teams-webhook", "https://teams.example.com/webhook/redmine")
        page.locator("#cfg-flow-subtabs button[data-cfg-tab='indicadores']").click()
        page.wait_for_timeout(150)
        page.fill("#cfg-indicadores-teams-webhook", "https://teams.example.com/webhook/indicadores")
        page.locator("#pane-config_site .sp-btn-new").click()
        page.wait_for_timeout(200)
        assert page.locator("#site-header-subtitle").inner_text().strip() == "| Suporte Captação NOC"

        # 1.5 Testar Galeria de Fluxos Prontos + Criação de Novo Fluxo que vira Nova Subaba
        page.locator("#cfg-flow-subtabs button[data-cfg-tab='templates']").click()
        page.wait_for_timeout(150)
        assert page.locator("#cfg-templates-grid > div").count() == 6, "Galeria deve exibir 6 fluxos prontos"
        page.locator("#cfg-templates-grid button", has_text="Usar este Modelo").first.click()
        page.wait_for_timeout(200)
        assert page.locator("#modal-new-automation-flow").is_visible()
        page.fill("#nf-email-to", "cleber.goncalves@ibope.com")
        page.locator("#btn-submit-new-flow").click()
        page.wait_for_timeout(250)
        assert not page.locator("#modal-new-automation-flow").is_visible()
        assert page.locator("#cfg-custom-flow-tabs-container button").count() == 1, "Novo fluxo deve virar subaba imediatamente"
        assert page.locator("#cfg-subpane-custom_flow").is_visible()

        # Persiste no reload
        page.reload()
        page.wait_for_timeout(500)
        assert page.locator("#site-header-subtitle").inner_text().strip() == "| Suporte Captação NOC"
        page.evaluate("() => showPane('config_site', 'Config. do Site')")
        page.wait_for_timeout(200)
        assert page.locator("#cfg-custom-flow-tabs-container button").count() == 1, "Subaba do fluxo customizado deve persistir no reload"
        assert page.locator("#cfg-sla-24h").input_value() == "12"
        assert page.locator("#cfg-sla-48h").input_value() == "36"
        assert page.locator("#cfg-sla-pendente-days").input_value() == "3"
        assert page.locator("#cfg-indicadores-sheet-id").input_value() == "1qvHsScn-6Qh4ekcVcQa_kxnUYyjAl7UGXtwGlaZzJ9U"
        assert page.locator("#cfg-sla-teams-webhook").input_value() == "https://teams.example.com/webhook/redmine"
        assert page.locator("#cfg-indicadores-teams-webhook").input_value() == "https://teams.example.com/webhook/indicadores"

        # 2. Usuário não-admin (Maria Simone) é bloqueado em Config. do Site
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(200)
        assert not page.locator("#nav-link-config-site").is_visible(), "Link Config. do Site deve ficar oculto para não-administradores"
        page.evaluate("() => showPane('config_site', 'Config. do Site')")
        page.wait_for_timeout(200)
        assert page.locator("#pane-access-denied.active").count() == 1, "Não-administrador deve cair em Acesso Restrito em Config. do Site"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_drive_upload_overwrite_rbac_and_no_url_modal_e2e(tmp_path):
    assert PORTAL_HTML.exists(), f"Portal não encontrado em {PORTAL_HTML}"
    sample_file = tmp_path / "Relatorio_Teste_Upload.xlsx"
    sample_file.write_bytes(b"PK\x03\x04dummy-xlsx-content")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE.error: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri())
        page.wait_for_timeout(500)
        page.evaluate("() => localStorage.clear()")
        page.reload()
        page.wait_for_timeout(500)

        # 1. Como Admin (Cleber), abrir biblioteca Metas e verificar Upload + Dropzone visíveis
        page.evaluate("() => handleMenuClick('metas', 'Metas & OKRs da Equipe')")
        page.wait_for_timeout(350)
        assert page.locator("#pane-drive-viewer.active").count() == 1
        assert page.locator("#btn-upload-drive-file").is_visible(), "Botão Upload deve estar visível para escrita/admin"
        assert page.locator("#drive-upload-dropzone").is_visible(), "Dropzone deve estar visível para escrita/admin"

        # 2. Fazer upload de um novo arquivo
        page.set_input_files("#drive-upload-input", str(sample_file))
        page.wait_for_timeout(350)
        assert page.locator("#drive-viewer-tbody tr", has_text="Relatorio_Teste_Upload.xlsx").count() == 1

        # 3. Fazer upload do MESMO arquivo -> deve abrir modal in-DOM perguntando se quer substituir
        page.set_input_files("#drive-upload-input", str(sample_file))
        page.wait_for_timeout(350)
        assert page.locator("#modal-drive-upload-overwrite").is_visible(), "Modal de substituição deve abrir para arquivo duplicado"
        page.locator("#btn-ovw-replace").click()
        page.wait_for_timeout(300)
        assert not page.locator("#modal-drive-upload-overwrite").is_visible()
        assert page.locator("#drive-viewer-tbody tr", has_text="Relatorio_Teste_Upload.xlsx").count() == 1

        # 4. Como Visitante (somente leitura), Upload e Dropzone devem ficar OCULTOS
        page.select_option("#user-role-select", "leitor")
        page.wait_for_timeout(300)
        assert not page.locator("#btn-upload-drive-file").is_visible(), "Visitante não pode ver botão Upload"
        assert not page.locator("#drive-upload-dropzone").is_visible(), "Visitante não pode ver Dropzone"

        # 5. Garantir que o modal antigo inútil #modal-gsheet-linker NÃO existe mais ao abrir documento
        page.evaluate("() => handleOpenGoogleSheetsDirect('Metas%20-%202026%20N1.docx', 'Metas - 2026 N1.docx', '')")
        page.wait_for_timeout(200)
        assert page.locator("#modal-gsheet-linker").count() == 0, "Modal inútil de colar URL não deve mais existir"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()



def test_sharepoint_parity_full_suite_e2e(tmp_path):
    assert PORTAL_HTML.exists(), f"Portal não encontrado em {PORTAL_HTML}"
    attach_file = tmp_path / "evidencia_noc.pdf"
    attach_file.write_bytes(b"%PDF-1.4 dummy-attachment")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE.error: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset")
        page.wait_for_timeout(500)
        page.evaluate("() => localStorage.clear()")
        page.reload()
        page.wait_for_timeout(500)

        # 1. Nova Pasta + Renomear em Biblioteca de Documentos
        page.evaluate("() => handleMenuClick('metas', 'Metas & OKRs da Equipe')")
        page.wait_for_timeout(300)
        assert page.locator("#btn-new-drive-folder").is_visible()
        page.locator("#btn-new-drive-folder").click()
        page.wait_for_timeout(150)
        page.fill("#inp-new-drive-folder-name", "Pasta Teste 2026")
        page.locator("#btn-confirm-new-folder").click()
        page.wait_for_timeout(250)
        folder_row = page.locator("#drive-viewer-tbody tr", has_text="Pasta Teste 2026")
        assert folder_row.count() == 1

        folder_row.locator(".btn-doc-rename").click()
        page.wait_for_timeout(150)
        page.fill("#inp-rename-drive-item", "Pasta Renomeada 2026")
        page.locator("#btn-confirm-rename-item").click()
        page.wait_for_timeout(250)
        assert page.locator("#drive-viewer-tbody tr", has_text="Pasta Renomeada 2026").count() == 1

        # 2. Excluir item -> verificar na Lixeira Centralizada e Restaurar
        first_del = page.locator("#drive-viewer-tbody .btn-doc-delete").first
        if first_del.count() > 0:
            first_del.click()
            page.wait_for_timeout(200)
            page.locator("#modal-generic-confirm-delete button", has_text="Sim").click()
            page.wait_for_timeout(250)

        # 3. Abrir Config. do Site -> Subabas Auditoria e Lixeira
        page.evaluate("() => showPane('config_site', 'Config. do Site')")
        page.wait_for_timeout(250)
        page.locator("#cfg-flow-subtabs button[data-cfg-tab='auditoria']").click()
        page.wait_for_timeout(200)
        audit_text = page.locator("#cfg-audit-log-tbody").inner_text()
        assert "create_folder" in audit_text and "rename_item" in audit_text, f"Auditoria incompleta: {audit_text}"

        page.locator("#cfg-flow-subtabs button[data-cfg-tab='lixeira']").click()
        page.wait_for_timeout(200)
        if page.locator("#cfg-recycle-bin-tbody button", has_text="Restaurar").count() > 0:
            page.locator("#cfg-recycle-bin-tbody button", has_text="Restaurar").first.click()
            page.wait_for_timeout(200)

        # 4. Busca Global Unificada (46 listas + 21 bibliotecas)
        page.fill("#global-search", "SLA")
        page.wait_for_timeout(300)
        assert page.locator("#global-search-results").is_visible(), "Resultados da Busca Global Unificada devem abrir"
        gs_txt = page.locator("#global-search-results").inner_text().lower()
        assert "bibliotecas" in gs_txt and "listas" in gs_txt

        # 5. Anexo em Lista Genérica (Redmine)
        page.evaluate("() => handleMenuClick('redmine', 'Redmine')")
        page.wait_for_timeout(300)
        assert page.locator("#btn-attach-generic-item").is_visible()
        page.set_input_files("#list-attach-input", str(attach_file))
        page.wait_for_timeout(250)

        # 6. Modal de Identificação Corporativa (@ibope.com)
        page.evaluate("() => openIdentityBindModal()")
        page.wait_for_timeout(200)
        assert page.locator("#modal-corp-identity").is_visible()
        page.select_option("#inp-corp-identity-select", "maria.matos@ibope.com")
        page.locator("#btn-confirm-corp-identity").click()
        page.wait_for_timeout(250)
        assert not page.locator("#modal-corp-identity").is_visible()
        assert page.evaluate("() => localStorage.getItem('sp_logged_user_email')") == "maria.matos@ibope.com"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_ad_user_quick_include_and_permission_groups_e2e():
    assert PORTAL_HTML.exists(), f"Portal não encontrado em {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE.error: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset")
        page.wait_for_timeout(500)
        page.evaluate("() => localStorage.clear()")
        page.reload()
        page.wait_for_timeout(500)

        # 1. Abrir aba Permissões e digitar um usuário novo do AD na barra de busca
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(250)
        page.fill("#search-perm-box", "Carlos Eduardo")
        page.wait_for_timeout(250)
        assert page.locator("#perm-ad-quick-add-bar").is_visible(), "Barra de inclusão rápida do AD deve aparecer ao buscar"

        # Clicar para incluir o usuário do AD e atribuir permissões
        page.locator("#btn-quick-add-custom-ad").click()
        page.wait_for_timeout(250)
        assert page.locator("#modal-new-perm").is_visible()
        assert page.locator("#new-perm-nome").input_value() == "Carlos Eduardo"
        assert "carlos.eduardo@ibope.com" in page.locator("#new-perm-email").input_value()
        page.locator("#btn-save-perm-submit").click()
        page.wait_for_timeout(300)
        assert page.locator("#perms-table-body tr", has_text="Carlos Eduardo").count() == 1

        # 2. Criar um novo Grupo de Permissão com permissões únicas e adicionar um membro do AD
        page.fill("#search-perm-box", "")
        page.wait_for_timeout(200)
        page.locator("#btn-create-perm-group").click()
        page.wait_for_timeout(250)
        assert page.locator("#modal-perm-group").is_visible()
        page.fill("#grp-perm-name", "Equipe Qualidade SLA")
        page.fill("#grp-member-search", "fernanda.silva@ibope.com")
        page.locator("#btn-grp-add-typed-member").click()
        page.wait_for_timeout(200)
        assert "fernanda.silva@ibope.com" in page.locator("#grp-members-chips").inner_text()

        # Definir permissão única do grupo: bloquear tudo, liberar APENAS 'sla' como Escrita
        page.locator("#modal-perm-group button", has_text="Bloquear Tudo").click()
        page.wait_for_timeout(150)
        page.locator("#grp-scope-matrix-body select[data-grp-scope-item='sla']").select_option("write")
        page.locator("#btn-save-perm-group").click()
        page.wait_for_timeout(300)
        assert not page.locator("#modal-perm-group").is_visible()
        # Após salvar grupo, deve estar na subaba Grupos mostrando APENAS grupos (sem misturar usuários!)
        assert page.locator("#btn-perms-tab-groups.active").count() == 1
        assert page.locator("#perms-table-body tr", has_text="Equipe Qualidade SLA").count() == 1
        assert page.locator("#perms-table-body tr", has_text="fernanda.silva@ibope.com").count() == 0, "Usuários não devem misturar na subaba Grupos"

        # Trocar para a subaba Usuários: mostra o membro com badge do grupo e NENHUM grupo misturado
        page.locator("#btn-perms-tab-users").click()
        page.wait_for_timeout(200)
        assert page.locator("#perms-table-body tr", has_text="fernanda.silva@ibope.com").filter(has_text="Grupo: Equipe Qualidade SLA").count() == 1
        assert page.locator("#perms-table-body tr", has_text="Grupo de Segurança").count() == 0, "Grupos não devem misturar na subaba Usuários"

        # 3. Verificar herança real das permissões únicas do grupo para o membro (fernanda.silva@ibope.com)
        page.select_option("#user-role-select", "perm:fernanda.silva@ibope.com")
        page.wait_for_timeout(300)
        page.evaluate("() => handleMenuClick('sla', 'SLA de Atendimento')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-drive-viewer.active").count() == 1, "Membro do grupo deve acessar SLA"
        assert page.locator("#btn-upload-drive-file").is_visible(), "Membro do grupo deve herdar Escrita (Upload) em SLA"

        page.evaluate("() => handleMenuClick('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(250)
        assert page.locator("#pane-access-denied.active").count() == 1, "Membro do grupo deve ter Ocorrências bloqueado conforme permissão única do grupo"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_grid_edit_save_dblclick_and_drive_docs_e2e():
    assert PORTAL_HTML.exists(), f"Portal não encontrado em {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE.error: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset")
        page.wait_for_timeout(500)
        page.evaluate("() => localStorage.clear()")
        page.reload()
        page.wait_for_timeout(500)

        # 1. Menu Suporte deve ter apenas 1 opção de Acesso Remoto (sem duplicata)
        remoto_links = page.locator(".sp-nav-menus a.sp-dropdown-link", has_text="Acesso Remoto")
        assert remoto_links.count() == 1, f"Deve haver apenas 1 link Acesso Remoto no menu, encontrados: {remoto_links.count()}"

        # 2. Programação Streaming: Double-click na linha abre Modo de Edição, edita e SALVA (inclusive após reload!)
        page.evaluate("() => handleMenuClick('streaming', 'Programação Streaming')")
        page.wait_for_timeout(350)
        assert not page.locator("#stream-grid-mode-alert").is_visible()
        first_cell = page.locator("#table-body tr").first.locator("td").nth(5)
        first_cell.dblclick()
        page.wait_for_timeout(300)
        assert page.locator("#stream-grid-mode-alert").is_visible(), "Double-click na linha de Streaming deve abrir Modo Grade"

        resp_cell = page.locator("#table-body tr").first.locator(".sp-grid-cell").nth(5)
        resp_cell.click()
        resp_cell.fill("Operador Teste Salvamento")
        # Clicar direto em Concluir e Salvar (testando flush automático de blur!)
        page.locator("#stream-grid-mode-alert button", has_text="Concluir e Salvar").click()
        page.wait_for_timeout(300)
        assert not page.locator("#stream-grid-mode-alert").is_visible()
        assert "Operador Teste Salvamento" in page.locator("#table-body tr").first.inner_text(), "Edição em Streaming deve aparecer imediatamente após salvar"

        # Confirmar persistência após reload!
        page.reload()
        page.wait_for_timeout(500)
        page.evaluate("() => handleMenuClick('streaming', 'Programação Streaming')")
        page.wait_for_timeout(350)
        assert "Operador Teste Salvamento" in page.locator("#table-body tr").first.inner_text(), "Edição em Streaming deve persistir após reload"

        # 3. Double-click na linha de Redmine (lista genérica) também abre Modo Grade
        page.evaluate("() => handleMenuClick('redmine', 'Redmine')")
        page.wait_for_timeout(350)
        assert not page.locator("#generic-grid-mode-alert").is_visible()
        page.locator("#list-viewer-tbody tr").first.locator("td").nth(3).dblclick()
        page.wait_for_timeout(300)
        assert page.locator("#generic-grid-mode-alert").is_visible(), "Double-click na linha de Lista Genérica (Redmine) deve abrir Modo Grade"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()



def test_ocorrencias_previsao_resolucao_and_email_config_e2e():
    assert PORTAL_HTML.exists(), f"Arquivo não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset", wait_until="domcontentloaded")
        page.wait_for_timeout(500)

        # 1. Abrir Painel de Ocorrências e validar coluna Previsão de Resolução (14 colunas)
        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(300)
        headers = page.locator("#pane-ocorrencias thead th").all_inner_texts()
        assert any("Previsão de Resolução" in h for h in headers), f"Coluna Previsão de Resolução ausente: {headers}"

        # 2. Abrir modal + Novo, preencher Previsão de Resolução e salvar
        page.evaluate("() => openNewOcoModal()")
        page.wait_for_timeout(200)
        assert page.locator("#new-oco-previsao").is_visible(), "Campo Previsão de Resolução deve aparecer no modal"
        page.select_option("#new-oco-host", "Itumbiara")
        page.select_option("#new-oco-veiculo", "BAND")
        page.fill("#new-oco-redmine", "9999")
        page.fill("#new-oco-previsao", "2026-12-23T21:00")
        page.fill("#new-oco-acoes", "Teste automático E2E Previsão de Resolução")
        page.locator("#form-new-oco button[type='submit']").click()
        page.wait_for_timeout(300)

        first_row = page.locator("#oco-table-body tr").first.inner_text()
        assert "Itumbiara" in first_row and "23/12/2026" in first_row, f"Nova ocorrência com Previsão não apareceu no topo: {first_row}"

        # 3. Validar subaba E-mail Ocorrências em DEV -> Config. do Site
        page.evaluate("() => showPane('config_site', 'Config. do Site')")
        page.wait_for_timeout(250)
        page.locator("#cfg-flow-subtabs button[data-cfg-tab='ocorrencias_email']").click()
        page.wait_for_timeout(150)
        assert page.locator("#cfg-subpane-ocorrencias_email").is_visible()
        page.fill("#cfg-oco-email-recipients", "suporte.captacao@ibope.com, cleber.goncalves@ibope.com")
        page.locator("#pane-config_site .sp-btn-new").click()
        page.wait_for_timeout(200)

        page.reload()
        page.wait_for_timeout(500)
        page.evaluate("() => showPane('config_site', 'Config. do Site')")
        page.wait_for_timeout(200)
        page.locator("#cfg-flow-subtabs button[data-cfg-tab='ocorrencias_email']").click()
        page.wait_for_timeout(150)
        assert "suporte.captacao@ibope.com" in page.locator("#cfg-oco-email-recipients").input_value()

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_sobreaviso_and_metas_gestao_rbac_e2e():
    assert PORTAL_HTML.exists(), f"Arquivo não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset", wait_until="domcontentloaded")
        page.wait_for_timeout(500)

        # 1. Menu Administração deve conter ambas as novas páginas
        page.locator(".sp-menu-btn", has_text="Administração").click()
        page.wait_for_timeout(150)
        assert page.locator(".sp-dropdown-link", has_text="Gerador de Sobreaviso RH").count() >= 1
        assert page.locator(".sp-dropdown-link", has_text="Gerenciamento de Metas (Workday)").count() >= 1

        # 2. Abrir Gerador de Sobreaviso RH como Admin e validar Escala Regular real (Novembro = >=30 dias)
        page.evaluate("() => showPane('sobreaviso-gen', '⚡ Gerador de Sobreaviso RH')")
        page.wait_for_timeout(300)
        assert page.locator("#pane-sobreaviso-gen.active").count() == 1
        assert page.locator("#sa-summary-tbody tr").count() == 5, "Deve listar os 5 colaboradores oficiais do Sobreaviso"
        page.select_option("#sa-mes", "Novembro")
        page.wait_for_timeout(200)
        page.locator("#btn-sa-calc").click()
        page.wait_for_timeout(250)
        nov_dias = int(page.locator("#sa-kpi-dias").inner_text().strip())
        assert nov_dias >= 30, f"Novembro 2026 deve ter >=30 dias vindos da Escala 2026, obtido {nov_dias}"
        assert "Escala Regular" in page.locator("#sa-details-tbody").inner_text(), "Deve exibir dias de Escala Regular"

        # Voltar para Dezembro, adicionar dia extra manual e validar recálculo
        page.select_option("#sa-mes", "Dezembro")
        page.wait_for_timeout(200)
        page.locator("#btn-sa-add-manual").click()
        page.wait_for_timeout(150)
        page.select_option("#sa-manual-colab", "Cleber")
        page.fill("#sa-manual-date", "2026-12-25")
        page.fill("#sa-manual-desc", "Plantão Natal E2E")
        page.locator("#modal-sa-add-day button[type='submit']").click()
        page.wait_for_timeout(250)
        det_txt = page.locator("#sa-details-tbody").inner_text()
        assert "25/12/2026" in det_txt and "Natal" in det_txt, f"Dia manual de Natal não apareceu: {det_txt[:200]}"
        assert int(page.locator("#sa-kpi-dias").inner_text().strip()) >= 1

        # 3. Abrir Gerenciamento de Metas (Workday) como Admin
        page.evaluate("() => showPane('metas-gestao', '🎯 Gerenciamento de Metas (Workday)')")
        page.wait_for_timeout(300)
        assert page.locator("#pane-metas-gestao.active").count() == 1
        assert "META-01" in page.locator("#mg-goals-container").inner_text(), "Meta seed META-01 deve aparecer"

        # Criar nova meta via modal
        page.locator("#btn-meta-new").click()
        page.wait_for_timeout(150)
        page.fill("#mf-code", "META-99")
        page.fill("#mf-title", "Automação 100% Relatórios NOC")
        page.fill("#mf-what", "Garantir entrega automática de relatórios com zero falhas.")
        page.fill("#mf-how", "Validar pipelines\nMonitorar SLAs")
        page.locator(".mf-assignee-chk").first.check()
        page.locator("#form-meta-crud button[type='submit']").click()
        page.wait_for_timeout(250)
        assert "META-99" in page.locator("#mg-goals-container").inner_text()

        # Check-in mensal + Evidência Semântica + Calibração + Relatório Workday
        page.locator("#mg-goals-container button", has_text="Check-in").first.click()
        page.wait_for_timeout(150)
        page.fill("#mc-summary", "Evolução E2E concluída com sucesso.")
        page.locator("#modal-meta-checkin button[type='submit']").click()
        page.wait_for_timeout(200)

        page.locator("#mg-goals-container button", has_text="Evidência").first.click()
        page.wait_for_timeout(150)
        page.fill("#me-title", "Relatório KPI Perdas Gravações")
        page.fill("#me-text", "Resultados de perda de gravações e automação relatórios NOC validados.")
        page.locator("#modal-meta-evidence button[type='submit']").click()
        page.wait_for_timeout(200)
        assert "Relatório KPI Perdas Gravações" in page.locator("#mg-goals-container").inner_text()

        page.locator("#btn-metas-tab-calibracao").click()
        page.wait_for_timeout(200)
        assert page.locator("#mg-calib-content").is_visible()
        page.locator("#mg-calib-individual-wrap input[type='number']").first.fill("4.5")
        page.locator("#mg-calib-individual-wrap button", has_text="Salvar").first.click()
        page.wait_for_timeout(200)
        assert "4.5" in page.locator("#mg-calib-individual-wrap").inner_text()

        page.locator("#metas-gestao-subtabs button[data-metas-tab='relatorio']").click()
        page.wait_for_timeout(200)
        assert "atingiu" in page.locator("#mg-workday-report-wrap").inner_text()

        # 4. Validar RBAC: escopos presentes na matriz de Permissões e bloqueio para usuário Sem Acesso
        page.evaluate("() => showPane('permissoes', 'Permissões')")
        page.wait_for_timeout(200)
        page.evaluate("() => openEditPermModal('maria.matos@ibope.com')")
        page.wait_for_timeout(200)
        assert page.locator("#perm-scope-matrix-body [data-scope-item='sobreaviso-gen']").count() == 1
        assert page.locator("#perm-scope-matrix-body [data-scope-item='metas-gestao']").count() == 1
        page.locator("#perm-scope-matrix-body [data-scope-item='sobreaviso-gen'] select").select_option("none")
        page.locator("#perm-scope-matrix-body [data-scope-item='metas-gestao'] select").select_option("read")
        page.locator("#btn-save-perm-submit").click()
        page.wait_for_timeout(200)

        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(200)
        # Sobreaviso = none -> bloqueado (tela de solicitação de acesso)
        page.evaluate("() => showPane('sobreaviso-gen', '⚡ Gerador de Sobreaviso RH')")
        page.wait_for_timeout(200)
        assert page.locator("#pane-access-denied.active").count() == 1, "Usuário sem acesso não pode abrir Sobreaviso"

        # Metas = read -> abre em somente leitura, sem botão + Nova Meta e sem Calibração
        page.evaluate("() => showPane('metas-gestao', '🎯 Gerenciamento de Metas (Workday)')")
        page.wait_for_timeout(200)
        assert page.locator("#pane-metas-gestao.active").count() == 1
        assert not page.locator("#btn-meta-new").is_visible(), "Usuário somente Leitura não pode ver + Nova Meta"
        assert not page.locator("#btn-metas-tab-calibracao").is_visible(), "Calibração deve ficar oculta para não-gestores de metas"
        assert not page.locator("#mg-filter-colab").is_visible(), "Filtro de colaboradores deve ficar oculto para não-gestores de metas"

        # 5. Validar regra estrita: mesmo outro Owner (ex: Vinicius Dantas) só vê SUAS próprias metas (somente Cleber e Luiz Lemos veem todos)
        page.select_option("#user-role-select", "perm:vinicius.dantas@ibope.com")
        page.wait_for_timeout(200)
        page.evaluate("() => showPane('metas-gestao', '🎯 Gerenciamento de Metas (Workday)')")
        page.wait_for_timeout(250)
        vin_txt = page.locator("#mg-goals-container").inner_text()
        assert "Vinicius Dantas" in vin_txt, "Vinicius deve ver sua própria meta"
        assert "Marcos Antonio" not in vin_txt and "Marcelo Pereira" not in vin_txt, f"Vinicius não pode ver metas de colegas: {vin_txt[:200]}"
        assert not page.locator("#btn-metas-tab-calibracao").is_visible(), "Calibração é exclusiva de Cleber e Luiz Lemos"
        assert not page.locator("#mg-filter-colab").is_visible(), "Filtro de colegas deve ficar oculto para Vinicius"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_ocorrencias_redmine_links_email_on_close_and_drive_dragdrop_rbac_e2e():
    assert PORTAL_HTML.exists(), f"Portal não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(PORTAL_HTML.as_uri() + "?user=reset", wait_until="domcontentloaded")
        page.wait_for_timeout(500)

        # 1. Painel de Ocorrências: coluna Redmine NÃO pode conter nomes de pessoas; somente #numero clicável ou '-'
        page.evaluate("() => showPane('ocorrencias', 'Painel de Ocorrências')")
        page.wait_for_timeout(300)
        redmine_cells = page.evaluate("""() => {
            return Array.from(document.querySelectorAll('#oco-table-body tr')).slice(0, 40).map(tr => {
                const td = tr.querySelectorAll('td')[12];
                const a = td ? td.querySelector('a') : null;
                return { text: td ? td.innerText.trim() : '', href: a ? a.getAttribute('href') : '' };
            });
        }""")
        assert len(redmine_cells) > 0
        for c in redmine_cells:
            assert c["text"] == "-" or (c["text"].startswith("#") and c["text"][1:].isdigit()), f"Valor inválido na coluna Redmine: {c}"
            if c["text"].startswith("#"):
                assert "redmine/issues/" in c["href"], f"Link Redmine ausente: {c}"

        # 2. Encerramento rápido deve acionar alerta de encerramento (eventType = closed)
        page.evaluate("""() => {
            window.__ocoNotifyCalls = [];
            const orig = notifyOcorrenciaCloudAndEmail;
            window.notifyOcorrenciaCloudAndEmail = function(o, a, ev) {
                window.__ocoNotifyCalls.push({ action: a, eventType: ev, status: o && o.Status });
                return orig(o, a, ev);
            };
        }""")
        page.locator("#oco-table-body tr").first.locator(".sp-badge").first.click()
        page.wait_for_timeout(200)
        assert page.locator("#modal-quick-close-oco").is_visible()
        page.locator("#modal-quick-close-oco button[type='submit']").click()
        page.wait_for_timeout(250)
        calls = page.evaluate("() => window.__ocoNotifyCalls")
        assert any(c["eventType"] == "closed" for c in calls), f"Encerramento não acionou e-mail: {calls}"

        # 3. Drag-and-Drop em biblioteca de documentos respeitando RBAC (Com Escrita vs Somente Leitura)
        page.evaluate("() => showPane('drive_escala', '📁 Arquivos da Escala (Drive)')")
        page.wait_for_timeout(300)
        assert page.locator("#pane-drive-viewer.active").count() == 1
        # Simular drop direto no #pane-drive-viewer (área da tabela) como Admin (tem Escrita)
        page.evaluate("""() => {
            const dt = new DataTransfer();
            dt.items.add(new File(['teste drag drop'], 'Teste_DragDrop_E2E.txt', { type: 'text/plain' }));
            const ev = new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt });
            document.getElementById('pane-drive-viewer').dispatchEvent(ev);
        }""")
        page.wait_for_timeout(350)
        assert "Teste_DragDrop_E2E.txt" in page.locator("#drive-viewer-tbody").inner_text(), "Drag-and-drop no #pane-drive-viewer falhou para usuário com Escrita"

        # Trocar para Maria Simone (Somente Leitura em drive_escala) -> drop deve ser bloqueado
        page.select_option("#user-role-select", "perm:maria.matos@ibope.com")
        page.wait_for_timeout(200)
        page.evaluate("() => showPane('drive_escala', '📁 Arquivos da Escala (Drive)')")
        page.wait_for_timeout(250)
        page.evaluate("""() => {
            const dt = new DataTransfer();
            dt.items.add(new File(['bloqueado'], 'Bloqueado_ReadOnly.txt', { type: 'text/plain' }));
            const ev = new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt });
            document.getElementById('pane-drive-viewer').dispatchEvent(ev);
        }""")
        page.wait_for_timeout(250)
        assert "Bloqueado_ReadOnly.txt" not in page.locator("#drive-viewer-tbody").inner_text(), "Usuário somente Leitura não pode fazer upload por drag-and-drop"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()


def test_joao_diego_admin_full_access_and_create_group_e2e():
    assert PORTAL_HTML.exists(), f"Portal não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        # Abrir portal vinculado como Joao Diego Silva Merino (?user=joao.merino@ibope.com)
        page.goto(PORTAL_HTML.as_uri() + "?user=joao.merino@ibope.com", wait_until="domcontentloaded")
        page.wait_for_timeout(500)

        assert page.evaluate("() => isCurrentUserOwner()") is True, "João Diego deve ser reconhecido como Administrador/Owner"
        assert not page.locator("#btn-topbar-request-access").is_visible(), "Administrador não deve ver botão Solicitar Acesso"

        # Aba Permissões deve estar visível e desbloqueada no menu superior
        perm_btn = page.locator(".sp-nav-menus button", has_text="Permissões")
        assert perm_btn.is_visible(), "Aba Permissões deve aparecer para João Diego"
        perm_btn.click()
        page.wait_for_timeout(300)
        assert page.locator("#pane-permissoes.active").count() == 1, "João Diego deve conseguir abrir a aba Permissões"

        # Botão Criar Grupo deve funcionar sem erro para João Diego
        btn_grp = page.locator("#pane-permissoes button", has_text="Criar Grupo")
        assert btn_grp.is_visible(), "Botão Criar Grupo deve aparecer para João Diego"
        btn_grp.click()
        page.wait_for_timeout(200)
        assert page.locator("#modal-perm-group").is_visible(), "Modal Criar Grupo deve abrir para João Diego"
        page.locator("#modal-perm-group button", has_text="Cancelar").click()
        page.wait_for_timeout(150)

        # Deve conseguir abrir edição de permissões de qualquer usuário
        page.evaluate("() => openEditPermModal('maria.matos@ibope.com')")
        page.wait_for_timeout(200)
        assert page.locator("#modal-new-perm").is_visible(), "João Diego deve conseguir editar permissões"
        page.evaluate("() => closeNewPermModal()")

        # Deve ter acesso de escrita/upload na Biblioteca da Escala
        page.evaluate("() => showPane('drive_escala', '📁 Arquivos da Escala (Drive)')")
        page.wait_for_timeout(250)
        assert page.locator("#drive-upload-dropzone").is_visible(), "João Diego deve ver a área de Drag-and-Drop na Escala"

        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()
