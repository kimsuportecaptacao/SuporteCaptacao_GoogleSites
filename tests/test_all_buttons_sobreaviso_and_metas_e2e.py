# -*- coding: utf-8 -*-
"""
Auditoria E2E completa de TODOS os botões, modais, downloads, uploads, filtros,
cálculos e regras de permissão das páginas:
  1) Administração -> ⚡ Gerador de Sobreaviso RH
  2) Administração -> 🎯 Gerenciamento de Metas (Workday)
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORTAL_HTML = ROOT / "docs" / "index.html"
ESCALA_XLSX = ROOT / "docs" / "sheets" / "Escala de trabalho 2026.xlsx"


def test_every_button_sobreaviso_and_metas_e2e(tmp_path):
    assert PORTAL_HTML.exists(), f"Portal não encontrado: {PORTAL_HTML}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            accept_downloads=True,
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = context.new_page()
        errors = []
        native_dialogs = []
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("dialog", lambda d: (native_dialogs.append(d.message), d.dismiss()))

        page.goto(PORTAL_HTML.as_uri() + "?user=reset", wait_until="domcontentloaded")
        page.wait_for_timeout(600)

        # =====================================================================
        # PARTE 1: TODOS OS BOTÕES DO GERADOR DE SOBREAVISO RH
        # =====================================================================
        page.locator(".sp-menu-btn", has_text="Administração").click()
        page.wait_for_timeout(150)
        page.locator(".sp-dropdown-link", has_text="Gerador de Sobreaviso RH").click()
        page.wait_for_timeout(350)
        assert page.locator("#pane-sobreaviso-gen.active").count() == 1

        # 1.1 Mudar mês (Novembro) + clicar em Calcular & Pré-visualizar
        page.select_option("#sa-mes", "Novembro")
        page.wait_for_timeout(200)
        page.locator("#btn-sa-calc").click()
        page.wait_for_timeout(250)
        nov_dias = int(page.locator("#sa-kpi-dias").inner_text().strip())
        nov_horas_before = float(page.locator("#sa-kpi-horas").inner_text().replace("h", "").strip())
        assert nov_dias >= 30, f"Novembro deve ter >=30 dias, obtido {nov_dias}"
        assert nov_horas_before > 300, f"Novembro deve ter >300h, obtido {nov_horas_before}"
        assert "Escala Regular" in page.locator("#sa-details-tbody").inner_text()

        # 1.2 Editar HE do Dia inline (2h) e confirmar redução exata de 2h no total
        first_he = page.locator("#sa-details-tbody input[type='number']").first
        first_he.fill("2")
        first_he.dispatch_event("change")
        page.wait_for_timeout(250)
        nov_horas_after = float(page.locator("#sa-kpi-horas").inner_text().replace("h", "").strip())
        assert abs((nov_horas_before - nov_horas_after) - 2.0) < 0.01, f"HE de 2h não abateu do total: {nov_horas_before} -> {nov_horas_after}"
        # Restaurar HE para 0
        first_he = page.locator("#sa-details-tbody input[type='number']").first
        first_he.fill("0")
        first_he.dispatch_event("change")
        page.wait_for_timeout(200)

        # 1.3 Filtrar colaborador específico (Cleber) + testar botão Baixar .xlsx da linha
        page.select_option("#sa-colab", "Cleber")
        page.wait_for_timeout(200)
        assert page.locator("#sa-summary-tbody tr").count() == 1
        with page.expect_download() as dl_single:
            page.locator("#sa-summary-tbody button", has_text="Baixar .xlsx").first.click()
        d1 = dl_single.value
        p1 = tmp_path / d1.suggested_filename
        d1.save_as(p1)
        assert p1.exists() and p1.stat().st_size > 100, f"Download individual falhou: {d1.suggested_filename}"

        # 1.4 Voltar para TODOS + testar botão Baixar Planilha(s) RH (.xlsx / .zip)
        page.select_option("#sa-colab", "TODOS")
        page.wait_for_timeout(200)
        assert page.locator("#sa-summary-tbody tr").count() == 5
        with page.expect_download() as dl_batch:
            page.locator("#btn-sa-download").click()
        d2 = dl_batch.value
        p2 = tmp_path / d2.suggested_filename
        d2.save_as(p2)
        assert p2.exists() and p2.stat().st_size > 200, f"Download lote falhou: {d2.suggested_filename}"

        # 1.5 Botão CSV
        with page.expect_download() as dl_csv:
            page.locator("#pane-sobreaviso-gen button", has_text="CSV").click()
        d3 = dl_csv.value
        p3 = tmp_path / d3.suggested_filename
        d3.save_as(p3)
        csv_txt = p3.read_text(encoding="utf-8-sig")
        assert "Colaborador" in csv_txt and "Cleber" in csv_txt

        # 1.6 Botão Copiar Resumo
        page.locator("#pane-sobreaviso-gen button", has_text="Copiar Resumo").click()
        page.wait_for_timeout(200)

        # 1.7 Botão + Dia Extra Manual + Remover dia manual (🗑️)
        page.select_option("#sa-mes", "Fevereiro")
        page.wait_for_timeout(200)
        page.locator("#btn-sa-add-manual").click()
        page.wait_for_timeout(150)
        page.select_option("#sa-manual-colab", "Marcos")
        page.fill("#sa-manual-date", "2026-02-17")  # Carnaval (feriado móvel!)
        page.fill("#sa-manual-desc", "Cobertura Carnaval E2E")
        page.locator("#modal-sa-add-day button[type='submit']").click()
        page.wait_for_timeout(250)
        feb_txt = page.locator("#sa-details-tbody").inner_text()
        assert "17/02/2026" in feb_txt and "Carnaval" in feb_txt and "24h" in feb_txt, "Feriado móvel Carnaval (24h) não detectado"
        # Remover o dia manual adicionado
        page.locator("#sa-details-tbody button[title='Remover dia manual']").first.click()
        page.wait_for_timeout(250)
        assert "Cobertura Carnaval E2E" not in page.locator("#sa-details-tbody").inner_text()

        # 1.8 Botão Importar Escala (.xlsx) com arquivo real
        if ESCALA_XLSX.exists():
            page.locator("#sa-import-xlsx-input").set_input_files(str(ESCALA_XLSX))
            page.wait_for_timeout(800)

        # =====================================================================
        # PARTE 2: TODOS OS BOTÕES DO GERENCIAMENTO DE METAS (WORKDAY)
        # =====================================================================
        page.locator(".sp-menu-btn", has_text="Administração").click()
        page.wait_for_timeout(150)
        page.locator(".sp-dropdown-link", has_text="Gerenciamento de Metas (Workday)").click()
        page.wait_for_timeout(350)
        assert page.locator("#pane-metas-gestao.active").count() == 1

        # 2.1 Botão + Nova Meta (criando meta em grupo para 2 colaboradores)
        page.locator("#btn-meta-new").click()
        page.wait_for_timeout(150)
        page.fill("#mf-code", "META-E2E")
        page.fill("#mf-title", "Zero Perdas de Gravação TV Aberta 2026")
        page.fill("#mf-what", "Reduzir perdas de gravação e monitorar SLA continuamente.")
        page.fill("#mf-how", "Auditar logs diários\nAutomatizar alertas Google Chat")
        page.fill("#mf-weight", "25")
        chks = page.locator(".mf-assignee-chk")
        chks.nth(0).check()
        chks.nth(1).check()
        page.locator("#form-meta-crud button[type='submit']").click()
        page.wait_for_timeout(250)
        assert "META-E2E" in page.locator("#mg-goals-container").inner_text()

        # 2.2 Filtros + botão Limpar
        page.fill("#mg-filter-q", "META-E2E")
        page.wait_for_timeout(200)
        assert int(page.locator("#mg-kpi-total").inner_text().strip()) == 2
        page.locator("#pane-metas-gestao button", has_text="Limpar").click()
        page.wait_for_timeout(200)
        assert int(page.locator("#mg-kpi-total").inner_text().strip()) >= 6

        # 2.3 Checklist How interativo
        page.locator("#mg-goals-container input[type='checkbox']").first.check()
        page.wait_for_timeout(150)

        # 2.4 Botão Check-in Mensal
        page.locator("#mg-goals-container button", has_text="Check-in").first.click()
        page.wait_for_timeout(150)
        page.fill("#mc-pct", "60")
        page.select_option("#mc-status", "atencao")
        page.fill("#mc-summary", "60% concluído com logs auditados.")
        page.locator("#modal-meta-checkin button[type='submit']").click()
        page.wait_for_timeout(200)
        assert "60%" in page.locator("#mg-goals-container").inner_text()

        # 2.5 Botão Evidência + Validação Semântica + Override Gestor (✓ / ✕)
        page.locator("#mg-goals-container button", has_text="Evidência").first.click()
        page.wait_for_timeout(150)
        page.fill("#me-title", "Auditoria Perdas Gravação SLA")
        page.fill("#me-url", "https://docs.google.com/spreadsheets/d/1VOIcgEBtHdtMvd2nS-RzVjNE1BBCgiZGqlSohCk4eIY/edit")
        page.fill("#me-text", "Reduzir perdas de gravação e monitorar SLA com alertas Google Chat e logs diários.")
        page.locator("#modal-meta-evidence button[type='submit']").click()
        page.wait_for_timeout(200)
        assert "Auditoria Perdas Gravação SLA" in page.locator("#mg-goals-container").inner_text()
        assert "APROVADA" in page.locator("#mg-goals-container").inner_text()
        # Testar override manual ✕ depois ✓
        page.locator("#mg-goals-container button", has_text="✕").first.click()
        page.wait_for_timeout(150)
        assert "RECUSADA" in page.locator("#mg-goals-container").inner_text()
        page.locator("#mg-goals-container button", has_text="✓").first.click()
        page.wait_for_timeout(150)
        assert "APROVADA" in page.locator("#mg-goals-container").inner_text()

        # 2.6 Botão Feedback
        page.locator("#mg-goals-container button", has_text="Feedback").first.click()
        page.wait_for_timeout(150)
        page.fill("#mfb-msg", "Excelente evolução no trimestre!")
        page.locator("#modal-meta-feedback button[type='submit']").click()
        page.wait_for_timeout(200)
        assert "Excelente evolução no trimestre!" in page.locator("#mg-goals-container").inner_text()

        # 2.7 Botão Editar Meta
        page.locator("#mg-goals-container button", has_text="Editar").first.click()
        page.wait_for_timeout(150)
        page.fill("#mf-title", "Zero Perdas de Gravação TV Aberta 2026 (Editada)")
        page.locator("#form-meta-crud button[type='submit']").click()
        page.wait_for_timeout(200)
        assert "(Editada)" in page.locator("#mg-goals-container").inner_text()

        # 2.8 Subaba Calibração (1-5) + Salvar Nota Ponderada
        page.locator("#btn-metas-tab-calibracao").click()
        page.wait_for_timeout(200)
        assert page.locator("#mg-calib-content").is_visible()
        page.locator("#mg-calib-individual-wrap input[type='number']").first.fill("4.5")
        page.locator("#mg-calib-individual-wrap input[type='text']").first.fill("Destaque técnico")
        page.locator("#mg-calib-individual-wrap button", has_text="Salvar").first.click()
        page.wait_for_timeout(200)
        assert "4.5" in page.locator("#mg-calib-individual-wrap").inner_text()

        # 2.9 Subaba Relatório Workday + Exportar Excel/CSV + Imprimir/PDF (via spy)
        page.locator("#metas-gestao-subtabs button[data-metas-tab='relatorio']").click()
        page.wait_for_timeout(200)
        assert "atingiu" in page.locator("#mg-workday-report-wrap").inner_text()
        with page.expect_download() as dl_wd:
            page.locator("#pane-metas-gestao button", has_text="Exportar Workday").click()
        d4 = dl_wd.value
        p4 = tmp_path / d4.suggested_filename
        d4.save_as(p4)
        wd_csv = p4.read_text(encoding="utf-8-sig")
        assert "Resumo Executivo (Workday)" in wd_csv and "META-E2E" in wd_csv

        page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
        page.locator("#pane-metas-gestao button", has_text="Imprimir / PDF").first.click()
        page.wait_for_timeout(350)
        assert page.evaluate("() => window.__printed") is True, "Botão Imprimir / PDF deve acionar window.print()"

        # 2.10 Voltar para Metas & Evolução e testar botão Excluir (modal in-DOM, sem window.confirm!)
        page.locator("#metas-gestao-subtabs button[data-metas-tab='metas']").click()
        page.wait_for_timeout(200)
        page.fill("#mg-filter-q", "META-E2E")
        page.wait_for_timeout(200)
        page.locator("#mg-goals-container button", has_text="🗑️").first.click()
        page.wait_for_timeout(150)
        assert page.locator("#modal-meta-delete").is_visible()
        page.locator("#modal-meta-delete button", has_text="Excluir Definitivamente").click()
        page.wait_for_timeout(200)
        page.locator("#pane-metas-gestao button", has_text="Limpar").click()
        page.wait_for_timeout(200)
        assert "META-E2E" not in page.locator("#mg-goals-container").inner_text()

        # 2.11 Botão Arquivos de Metas (Drive)
        page.locator("#pane-metas-gestao button", has_text="Arquivos de Metas (Drive)").click()
        page.wait_for_timeout(300)
        assert page.locator("#pane-drive-viewer.active").count() == 1

        # 2.12 Privacidade estrita: Luiz Lemos vê todos + Calibração; Cassio/Vinicius só veem próprias metas
        page.select_option("#user-role-select", "perm:luiz.lemos@ibope.com")
        page.wait_for_timeout(200)
        page.evaluate("() => showPane('metas-gestao', '🎯 Gerenciamento de Metas (Workday)')")
        page.wait_for_timeout(250)
        assert page.locator("#btn-metas-tab-calibracao").is_visible(), "Luiz Lemos deve ver Calibração"
        assert page.locator("#mg-filter-colab").is_visible(), "Luiz Lemos deve ver filtro de colaboradores"
        assert "Marcos Antonio" in page.locator("#mg-goals-container").inner_text()

        page.select_option("#user-role-select", "perm:cassio.esteves@ibope.com")
        page.wait_for_timeout(200)
        page.evaluate("() => showPane('metas-gestao', '🎯 Gerenciamento de Metas (Workday)')")
        page.wait_for_timeout(250)
        assert not page.locator("#btn-metas-tab-calibracao").is_visible(), "Cássio não pode ver Calibração"
        assert not page.locator("#mg-filter-colab").is_visible(), "Cássio não pode ver filtro de colegas"
        assert "Marcos Antonio" not in page.locator("#mg-goals-container").inner_text(), "Cássio não pode ver metas de colegas"

        assert len(native_dialogs) == 0, f"Dialogs nativos proibidos disparados: {native_dialogs}"
        assert len(errors) == 0, f"Erros de console/runtime encontrados: {errors}"
        browser.close()
