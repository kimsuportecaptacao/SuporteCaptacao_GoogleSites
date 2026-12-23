# -*- coding: utf-8 -*-
"""
Módulo integrado de Sobreaviso (SobreAviso Easy RH) e Gerenciamento de Metas (Workday)
portado de e:\desenvolvimento\acompanhamento_metas_ibope para execução 100% client-side
no Portal Web / Google Sites do Suporte Captação (IBOPE).
"""

import os
import json
import datetime

COLABORADORES_SA = {
    "Cleber": {"nome_completo": "Cleber de Souza Gonçalves", "id": "1000461", "aliases": ["cleber"]},
    "Marcos": {"nome_completo": "Marcos Antonio Bezerra da Silva", "id": "1000304", "aliases": ["marcos"]},
    "Marcelo": {"nome_completo": "Marcelo Pereira Silva", "id": "1000489", "aliases": ["marcelo"]},
    "Lucieudes": {"nome_completo": "Lucieudes Vicente Ferreira", "id": "1003832", "aliases": ["lucieudes", "luciuedes"]},
    "Vinicius": {"nome_completo": "Vinicius Dantas Ferreira da Silva", "id": "1011369", "aliases": ["vinicius", "luis"]},
}

MESES_LIST_PT = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
]


def _match_colab_key(text: str):
    low = str(text or "").strip().lower()
    if not low:
        return None
    for key, info in COLABORADORES_SA.items():
        for alias in info["aliases"]:
            if alias in low:
                return key
    return None


def extract_sobreaviso_data(base_dir: str, master_data: dict) -> dict:
    """
    Pré-extrai no build os dados reais da Escala de Trabalho 2026 (.xlsx, respeitando merged_cells)
    e os eventos da lista 'Programação de eventos - Streaming' para uso 100% autônomo no browser.
    """
    escala_by_month = {m: {k: [] for k in COLABORADORES_SA} for m in MESES_LIST_PT}
    xlsx_candidates = [
        os.path.join(base_dir, "docs", "sheets", "Escala de trabalho 2026.xlsx"),
        os.path.join(base_dir, "docs", "Escala_de_trabalho_2026.xlsx"),
        r"E:\desenvolvimento\acompanhamento_metas_ibope\data\sobreaviso\Escala_de_trabalho_2026.xlsx",
    ]
    xlsx_path = next((p for p in xlsx_candidates if os.path.exists(p)), None)

    if xlsx_path:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(xlsx_path, data_only=True)
            sheet_map = {name.strip().lower(): name for name in wb.sheetnames}

            for mes in MESES_LIST_PT:
                mes_low = mes.lower()
                ws_name = sheet_map.get(mes_low)
                if not ws_name and mes == "Dezembro":
                    ws_name = sheet_map.get("dezembro_prototipo") or next(
                        (orig for low, orig in sheet_map.items() if low.startswith("dezembro")), None
                    )
                if not ws_name:
                    ws_name = next((orig for low, orig in sheet_map.items() if low.startswith(mes_low[:4])), None)
                if not ws_name:
                    continue

                ws = wb[ws_name]
                # Resolver células mescladas em memória
                merged_vals = {}
                for rng in ws.merged_cells.ranges:
                    top_val = ws.cell(rng.min_row, rng.min_col).value
                    if top_val is not None:
                        for rr in range(rng.min_row, rng.max_row + 1):
                            for cc in range(rng.min_col, rng.max_col + 1):
                                merged_vals[(rr, cc)] = top_val

                def cell_val(r, c):
                    v = ws.cell(r, c).value
                    return v if v is not None else merged_vals.get((r, c))

                # Detectar linha de dias (linha com >=10 inteiros 1..31 contendo 1 e 2 — evita confundir com 'Dias da Semana')
                day_row = 4
                for r in range(1, min(12, ws.max_row + 1)):
                    ints = []
                    for c in range(1, min(40, ws.max_column + 1)):
                        v = cell_val(r, c)
                        if isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= int(v) <= 31:
                            ints.append(int(v))
                    if len(ints) >= 10 and 1 in ints and 2 in ints:
                        day_row = r
                        break

                col_to_day = {}
                for c in range(1, min(46, ws.max_column + 1)):
                    v = cell_val(day_row, c)
                    if isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= int(v) <= 31:
                        col_to_day[c] = int(v)

                # Detectar linha de sobreaviso
                sa_row = 25
                for r in range(15, min(42, ws.max_row + 1)):
                    a_txt = str(cell_val(r, 1) or "").strip().lower()
                    if "sobre" in a_txt and ("atendimento" in a_txt or "aviso" in a_txt):
                        sa_row = r
                        break

                for c, day_num in col_to_day.items():
                    v = cell_val(sa_row, c)
                    if not v:
                        continue
                    ck = _match_colab_key(str(v))
                    if ck and day_num not in escala_by_month[mes][ck]:
                        escala_by_month[mes][ck].append(day_num)

                for ck in escala_by_month[mes]:
                    escala_by_month[mes][ck].sort()
        except Exception as exc:
            print(f"[AVISO] Falha ao pré-extrair Escala de Sobreaviso de {xlsx_path}: {exc}")

    # Extrair eventos da lista Programação de eventos - Streaming
    eventos_sa = []
    lists_dict = (master_data or {}).get("lists") or {}
    stream_items = (
        (lists_dict.get("Programação de eventos - Streaming") or {}).get("items")
        or (lists_dict.get("Programação de eventos - Stream") or {}).get("items")
        or []
    )
    for it in stream_items:
        raw_dt = str(it.get("Data") or it.get("data") or "").strip()
        resp = str(
            it.get("BKP_x0020__x0028_Uso_x0020_Supor")
            or it.get("Responsavel")
            or it.get("responsavel")
            or ""
        ).strip()
        partida = str(it.get("Partida") or it.get("Title") or it.get("partida") or "Partida de Streaming").strip()
        if raw_dt and resp:
            eventos_sa.append({"data": raw_dt, "responsavel": resp, "partida": partida})

    return {
        "escala_by_month": escala_by_month,
        "eventos": eventos_sa,
        "source_xlsx": os.path.basename(xlsx_path) if xlsx_path else "",
    }


SOBREAVISO_AND_METAS_HTML = """
    <!-- ============================================================ -->
    <!-- PÁGINA DEDICADA 1: GERADOR DE SOBREAVISO RH (SOBREAVISO EASY) -->
    <!-- ============================================================ -->
    <div id="pane-sobreaviso-gen" class="pane-container">
      <div class="sp-command-bar">
        <div class="sp-command-left">
          <button type="button" class="sp-btn-new" id="btn-sa-calc" onclick="runSobreavisoPreview(true)" title="Recalcular dias, feriados, jogos extras e horas">
            <span>⚡</span> Calcular &amp; Pré-visualizar
          </button>
          <button type="button" class="sp-btn-cmd" id="btn-sa-download" onclick="downloadSobreavisoRH()" style="background:#15803D;color:#FFFFFF;border-color:#15803D;font-weight:700;" title="Gerar planilha oficial RH (.xlsx individual ou .zip da equipe)">
            <span>📥</span> Baixar Planilha(s) RH (.xlsx / .zip)
          </button>
          <button type="button" class="sp-btn-cmd" id="btn-sa-add-manual" onclick="openAddSaDayModal()" title="Incluir dia extra manual de sobreaviso">
            <span>➕</span> Dia Extra Manual
          </button>
          <label class="sp-btn-cmd" id="btn-sa-import-xlsx" style="cursor:pointer;margin:0;" title="Importar planilha Escala_de_trabalho_2026.xlsx atualizada">
            <span>📂</span> Importar Escala (.xlsx)
            <input type="file" id="sa-import-xlsx-input" accept=".xlsx" style="display:none;" onchange="importSobreavisoEscalaXlsx(this)">
          </label>
          <button type="button" class="sp-btn-cmd" onclick="exportSobreavisoCSV()" title="Exportar detalhamento em CSV">
            <span>📄</span> CSV
          </button>
          <button type="button" class="sp-btn-cmd" onclick="copySobreavisoSummary()" title="Copiar resumo formatado para e-mail ou Google Chat">
            <span>📋</span> Copiar Resumo
          </button>
        </div>
      </div>

      <div class="sp-list-header-row" style="margin-bottom:12px;">
        <div>
          <h2 class="sp-list-main-title">⚡ SobreAviso Easy — Geração Oficial de Planilhas RH</h2>
          <div style="font-size:12.5px;color:#64748B;margin-top:2px;">
            Cruzamento automático da <b>Escala de Trabalho 2026</b> com <b>Programação Streaming</b> (regra anti-duplicação, feriados nacionais fixos/móveis, 13h úteis vs 24h FDS/feriado e bloco de assinatura RH).
          </div>
        </div>
      </div>

      <!-- FILTROS SOBREAVISO -->
      <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:14px 16px;margin-bottom:16px;display:flex;gap:14px;flex-wrap:wrap;align-items:flex-end;">
        <div class="sp-form-group" style="margin:0;min-width:160px;">
          <label class="sp-form-label" for="sa-mes">Mês de Referência</label>
          <select id="sa-mes" class="sp-form-select" onchange="runSobreavisoPreview()">
            <option value="Janeiro">Janeiro</option>
            <option value="Fevereiro">Fevereiro</option>
            <option value="Março">Março</option>
            <option value="Abril">Abril</option>
            <option value="Maio">Maio</option>
            <option value="Junho">Junho</option>
            <option value="Julho">Julho</option>
            <option value="Agosto">Agosto</option>
            <option value="Setembro">Setembro</option>
            <option value="Outubro">Outubro</option>
            <option value="Novembro">Novembro</option>
            <option value="Dezembro" selected>Dezembro</option>
          </select>
        </div>
        <div class="sp-form-group" style="margin:0;width:110px;">
          <label class="sp-form-label" for="sa-ano">Ano</label>
          <input type="number" id="sa-ano" class="sp-form-input" value="2026" min="2024" max="2035" onchange="runSobreavisoPreview()">
        </div>
        <div class="sp-form-group" style="margin:0;min-width:290px;flex:1;">
          <label class="sp-form-label" for="sa-colab">Colaborador</label>
          <select id="sa-colab" class="sp-form-select" onchange="runSobreavisoPreview()">
            <option value="TODOS">Todos os Colaboradores (Lote .zip)</option>
          </select>
        </div>
        <div style="font-size:12px;color:#475569;padding-bottom:6px;">
          <span id="sa-source-badge" style="background:#EFF6FF;color:#1D4ED8;border:1px solid #BFDBFE;padding:4px 10px;border-radius:999px;font-weight:600;">Fonte: Escala 2026 + Streaming</span>
        </div>
      </div>

      <!-- 4 CARDS KPI SOBREAVISO -->
      <div id="sa-kpis" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:16px;">
        <div style="background:#EFF6FF;border:1px solid #BFDBFE;border-radius:8px;padding:14px;">
          <div style="font-size:11.5px;font-weight:700;color:#1E40AF;text-transform:uppercase;">Colaboradores Ativos</div>
          <div id="sa-kpi-ativos" style="font-size:26px;font-weight:800;color:#1D4ED8;margin-top:4px;">0</div>
        </div>
        <div style="background:#F0FDFA;border:1px solid #99F6E4;border-radius:8px;padding:14px;">
          <div style="font-size:11.5px;font-weight:700;color:#115E59;text-transform:uppercase;">Dias Totais de Plantão</div>
          <div id="sa-kpi-dias" style="font-size:26px;font-weight:800;color:#0F766E;margin-top:4px;">0</div>
        </div>
        <div style="background:#FFFBEB;border:1px solid #FDE68A;border-radius:8px;padding:14px;">
          <div style="font-size:11.5px;font-weight:700;color:#92400E;text-transform:uppercase;">Jogos Fora da Escala</div>
          <div id="sa-kpi-extras" style="font-size:26px;font-weight:800;color:#B45309;margin-top:4px;">0</div>
        </div>
        <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:8px;padding:14px;">
          <div style="font-size:11.5px;font-weight:700;color:#166534;text-transform:uppercase;">Total Horas a Pagar</div>
          <div id="sa-kpi-horas" style="font-size:26px;font-weight:800;color:#15803D;margin-top:4px;">0h</div>
        </div>
      </div>

      <!-- TABELA 1: RESUMO POR COLABORADOR -->
      <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:14px 16px;margin-bottom:16px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <h3 style="margin:0;font-size:15px;color:#0F172A;">👥 Resumo por Colaborador</h3>
          <span style="font-size:12px;color:#64748B;">Clique em <b>Baixar .xlsx</b> na linha para gerar a planilha RH individual</span>
        </div>
        <div class="sp-table-scroll">
          <table class="sp-list-table" id="sa-summary-table">
            <thead>
              <tr>
                <th>Colaborador</th>
                <th>Matrícula (ID)</th>
                <th class="td-center">Dias</th>
                <th class="td-center">Jogos Extras</th>
                <th class="td-center">HE Descontada</th>
                <th class="td-center">Total Horas a Pagar</th>
                <th class="td-center">Planilha RH</th>
              </tr>
            </thead>
            <tbody id="sa-summary-tbody"></tbody>
          </table>
        </div>
      </div>

      <!-- TABELA 2: DETALHAMENTO DIÁRIO -->
      <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:14px 16px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px;">
          <h3 style="margin:0;font-size:15px;color:#0F172A;">📅 Detalhamento dos Dias (Feriados em Destaque &amp; HE Editável)</h3>
          <span style="font-size:12px;color:#64748B;">Dia útil: <b>13h</b> (00:00-08:00 / 19:00-24:00) | FDS/Feriado: <b>24h</b> (00:00-24:00)</span>
        </div>
        <div class="sp-table-scroll">
          <table class="sp-list-table" id="sa-details-table">
            <thead>
              <tr>
                <th>Colaborador</th>
                <th>Data</th>
                <th>Dia da Semana</th>
                <th class="td-center">Origem</th>
                <th>Horários</th>
                <th class="td-center">Plantão</th>
                <th class="td-center" style="width:110px;">HE do Dia (h)</th>
                <th class="td-center">A Pagar</th>
                <th>Partidas / Feriado</th>
                <th class="td-center">Ação</th>
              </tr>
            </thead>
            <tbody id="sa-details-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ============================================================ -->
    <!-- PÁGINA DEDICADA 2: GERENCIAMENTO DE METAS (PADRÃO WORKDAY)   -->
    <!-- ============================================================ -->
    <div id="pane-metas-gestao" class="pane-container">
      <div class="sp-command-bar">
        <div class="sp-command-left">
          <button type="button" class="sp-btn-new" id="btn-meta-new" onclick="openMetaFormModal()" title="Cadastrar nova meta individual ou em grupo">
            <span>+</span> Nova Meta
          </button>
          <button type="button" class="sp-btn-cmd" onclick="exportMetasWorkdayCSV()" title="Exportar consolidado de metas padrão Workday para Excel/CSV">
            <span>📥</span> Exportar Workday (CSV/Excel)
          </button>
          <button type="button" class="sp-btn-cmd" onclick="printMetasWorkdayReport()" title="Imprimir ou salvar relatório em PDF">
            <span>🖨️</span> Imprimir / PDF
          </button>
          <button type="button" class="sp-btn-cmd" onclick="handleMenuClick('metas', '🎯 Metas & OKRs da Equipe', event)" title="Abrir biblioteca de arquivos Word/Excel de Metas">
            <span>📁</span> Arquivos de Metas (Drive)
          </button>
        </div>
      </div>

      <div class="sp-list-header-row" style="margin-bottom:10px;">
        <div>
          <h2 class="sp-list-main-title">🎯 Gerenciamento de Metas &amp; OKRs (Padrão Workday)</h2>
          <div style="font-size:12.5px;color:#64748B;margin-top:2px;">
            Acompanhamento de metas individuais e em grupo (<b>What / How</b>), check-ins mensais, validação semântica de evidências, calibração 1–5 e relatório executivo Workday.
          </div>
        </div>
      </div>

      <!-- SUBABAS DE GERENCIAMENTO DE METAS -->
      <div id="metas-gestao-subtabs" style="display:flex;gap:8px;flex-wrap:wrap;border-bottom:2px solid #E2E8F0;padding-bottom:10px;margin-bottom:16px;">
        <button type="button" class="metas-subtab-btn active" data-metas-tab="metas" onclick="switchMetasGestaoTab('metas')" style="padding:7px 14px;border-radius:6px;border:1px solid #0078D4;background:#0078D4;color:#FFFFFF;font-size:13px;font-weight:700;cursor:pointer;">📋 Metas &amp; Evolução</button>
        <button type="button" class="metas-subtab-btn" id="btn-metas-tab-calibracao" data-metas-tab="calibracao" onclick="switchMetasGestaoTab('calibracao')" style="padding:7px 14px;border-radius:6px;border:1px solid #CBD5E1;background:#F8FAFC;color:#334155;font-size:13px;font-weight:600;cursor:pointer;">⚖️ Calibração (1–5)</button>
        <button type="button" class="metas-subtab-btn" data-metas-tab="relatorio" onclick="switchMetasGestaoTab('relatorio')" style="padding:7px 14px;border-radius:6px;border:1px solid #CBD5E1;background:#F8FAFC;color:#334155;font-size:13px;font-weight:600;cursor:pointer;">📊 Relatório Workday</button>
      </div>

      <!-- SUBABA 1: METAS & EVOLUÇÃO -->
      <div id="metas-subpane-metas" class="metas-subpane">
        <!-- 4 KPI CARDS -->
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:16px;">
          <div style="background:#EFF6FF;border:1px solid #BFDBFE;border-radius:8px;padding:14px;">
            <div style="font-size:11.5px;font-weight:700;color:#1E40AF;text-transform:uppercase;">Metas no Filtro</div>
            <div id="mg-kpi-total" style="font-size:26px;font-weight:800;color:#1D4ED8;margin-top:4px;">0</div>
          </div>
          <div style="background:#F0FDFA;border:1px solid #99F6E4;border-radius:8px;padding:14px;">
            <div style="font-size:11.5px;font-weight:700;color:#115E59;text-transform:uppercase;">Progresso Médio</div>
            <div id="mg-kpi-avg" style="font-size:26px;font-weight:800;color:#0F766E;margin-top:4px;">0%</div>
          </div>
          <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:8px;padding:14px;">
            <div style="font-size:11.5px;font-weight:700;color:#166534;text-transform:uppercase;">Concluídas</div>
            <div id="mg-kpi-done" style="font-size:26px;font-weight:800;color:#15803D;margin-top:4px;">0</div>
          </div>
          <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:8px;padding:14px;">
            <div style="font-size:11.5px;font-weight:700;color:#991B1B;text-transform:uppercase;">Em Risco</div>
            <div id="mg-kpi-risk" style="font-size:26px;font-weight:800;color:#DC2626;margin-top:4px;">0</div>
          </div>
        </div>

        <!-- FILTROS METAS -->
        <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:12px 14px;margin-bottom:16px;display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
          <input type="text" id="mg-filter-q" class="sp-form-input" placeholder="Buscar por código, título, categoria ou colaborador..." style="flex:1;min-width:220px;" oninput="renderMetasGestaoPane()">
          <select id="mg-filter-year" class="sp-form-select" style="width:120px;" onchange="renderMetasGestaoPane()">
            <option value="">Ciclo: Todos</option>
            <option value="2026" selected>2026</option>
            <option value="2027">2027</option>
          </select>
          <select id="mg-filter-type" class="sp-form-select" style="width:140px;" onchange="renderMetasGestaoPane()">
            <option value="">Tipo: Todos</option>
            <option value="individual">Individual</option>
            <option value="grupo">Em Grupo</option>
          </select>
          <select id="mg-filter-status" class="sp-form-select" style="width:160px;" onchange="renderMetasGestaoPane()">
            <option value="">Status: Todos</option>
            <option value="em_andamento">Em Andamento</option>
            <option value="atencao">Atenção</option>
            <option value="em_risco">Em Risco</option>
            <option value="concluida">Concluída</option>
          </select>
          <select id="mg-filter-colab" class="sp-form-select" style="width:210px;" onchange="renderMetasGestaoPane()">
            <option value="">Colaborador: Todos</option>
          </select>
          <button type="button" class="sp-btn-cmd" onclick="clearMetasGestaoFilters()">Limpar ✕</button>
        </div>

        <!-- LISTA DE CARDS DE METAS -->
        <div id="mg-goals-container" style="display:flex;flex-direction:column;gap:14px;"></div>
      </div>

      <!-- SUBABA 2: CALIBRAÇÃO (1-5) -->
      <div id="metas-subpane-calibracao" class="metas-subpane" style="display:none;">
        <div id="mg-calib-guard" style="display:none;background:#FEF2F2;border:1px solid #FECACA;border-radius:8px;padding:16px;color:#991B1B;font-weight:600;">
          🔒 Acesso restrito à Coordenação e Diretoria (Proprietários do Portal).
        </div>
        <div id="mg-calib-content">
          <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:16px;margin-bottom:16px;">
            <h3 style="margin:0 0 10px 0;font-size:15px;color:#0F172A;">⚖️ Comparativo Lado a Lado — Metas em Grupo</h3>
            <div id="mg-calib-group-wrap"></div>
          </div>
          <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:16px;">
            <h3 style="margin:0 0 10px 0;font-size:15px;color:#0F172A;">🏆 Calibração Individual &amp; Nota Final Ponderada (1.0 a 5.0)</h3>
            <div id="mg-calib-individual-wrap"></div>
          </div>
        </div>
      </div>

      <!-- SUBABA 3: RELATÓRIO WORKDAY -->
      <div id="metas-subpane-relatorio" class="metas-subpane" style="display:none;">
        <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:10px;">
            <div>
              <h3 style="margin:0;font-size:15px;color:#0F172A;">📊 Consolidação Executiva — Padrão Workday</h3>
              <div style="font-size:12px;color:#64748B;">Resumo automático pronto para avaliação de desempenho e exportação Excel/PDF.</div>
            </div>
            <div style="display:flex;gap:8px;">
              <button type="button" class="btn-action btn-action-primary" onclick="exportMetasWorkdayCSV()">📥 Exportar Excel/CSV</button>
              <button type="button" class="btn-action btn-action-secondary" onclick="printMetasWorkdayReport()">🖨️ Imprimir / PDF</button>
            </div>
          </div>
          <div id="mg-workday-report-wrap"></div>
        </div>
      </div>
    </div>

    <!-- MODAL: ADICIONAR DIA EXTRA MANUAL DE SOBREAVISO -->
    <div class="modal-overlay" id="modal-sa-add-day">
      <div class="modal-card" style="max-width:480px;">
        <div class="modal-header">
          <h3 style="margin:0;">➕ Incluir Dia Extra Manual de Sobreaviso</h3>
          <button type="button" class="modal-close-btn" onclick="closeAddSaDayModal()">&times;</button>
        </div>
        <form onsubmit="saveAddSaDay(event)">
          <div class="modal-body">
            <div class="sp-form-group">
              <label class="sp-form-label" for="sa-manual-colab">Colaborador *</label>
              <select id="sa-manual-colab" class="sp-form-select" required></select>
            </div>
            <div class="sp-form-group">
              <label class="sp-form-label" for="sa-manual-date">Data *</label>
              <input type="date" id="sa-manual-date" class="sp-form-input" required>
            </div>
            <div class="sp-form-group">
              <label class="sp-form-label" for="sa-manual-desc">Motivo / Evento</label>
              <input type="text" id="sa-manual-desc" class="sp-form-input" placeholder="Ex: Cobertura de Jogo Extra / Acionamento N2">
            </div>
          </div>
          <div class="sp-modal-footer">
            <button type="button" class="btn-action btn-action-secondary" onclick="closeAddSaDayModal()">Cancelar</button>
            <button type="submit" class="btn-action btn-action-primary">💾 Adicionar Dia</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: CRIAR / EDITAR META -->
    <div class="modal-overlay" id="modal-meta-form">
      <div class="modal-card" style="max-width:740px;">
        <div class="modal-header">
          <h3 id="modal-meta-form-title" style="margin:0;">🎯 Nova Meta (Workday)</h3>
          <button type="button" class="modal-close-btn" onclick="closeMetaFormModal()">&times;</button>
        </div>
        <form id="form-meta-crud" onsubmit="saveMetaForm(event)">
          <input type="hidden" id="mf-goal-id" value="">
          <div class="modal-body" style="max-height:72vh;overflow-y:auto;">
            <div class="sp-form-grid">
              <div class="sp-form-group">
                <label class="sp-form-label" for="mf-code">Código *</label>
                <input type="text" id="mf-code" class="sp-form-input" placeholder="Ex: META-02" required>
              </div>
              <div class="sp-form-group">
                <label class="sp-form-label" for="mf-category">Categoria / Pilar</label>
                <input type="text" id="mf-category" class="sp-form-input" value="KPIs & Qualidade">
              </div>
              <div class="sp-form-group full-width">
                <label class="sp-form-label" for="mf-title">Título da Meta *</label>
                <input type="text" id="mf-title" class="sp-form-input" placeholder="Ex: Reduzir perdas de gravação TV Aberta em 15%" required>
              </div>
              <div class="sp-form-group full-width">
                <label class="sp-form-label" for="mf-what">What (O quê — Objetivo detalhado) *</label>
                <textarea id="mf-what" class="sp-form-textarea" rows="3" required></textarea>
              </div>
              <div class="sp-form-group full-width">
                <label class="sp-form-label" for="mf-how">How (Como — 1 ação/etapa por linha)</label>
                <textarea id="mf-how" class="sp-form-textarea" rows="3" placeholder="Ação 1&#10;Ação 2&#10;Ação 3"></textarea>
              </div>
              <div class="sp-form-group">
                <label class="sp-form-label" for="mf-kpi">KPI Baseline</label>
                <input type="text" id="mf-kpi" class="sp-form-input" placeholder="Ex: Abaixo do índice 2025">
              </div>
              <div class="sp-form-group">
                <label class="sp-form-label" for="mf-weight">Peso (%)</label>
                <input type="number" id="mf-weight" class="sp-form-input" value="20" min="1" max="100" step="1">
              </div>
              <div class="sp-form-group">
                <label class="sp-form-label" for="mf-cycle">Ciclo / Ano</label>
                <select id="mf-cycle" class="sp-form-select">
                  <option value="2026" selected>2026</option>
                  <option value="2027">2027</option>
                </select>
              </div>
              <div class="sp-form-group">
                <label class="sp-form-label" for="mf-due">Previsão / Prazo</label>
                <input type="date" id="mf-due" class="sp-form-input" value="2026-12-31">
              </div>
              <div class="sp-form-group full-width">
                <label class="sp-form-label">Colaboradores Atribuídos * (se marcar mais de 1, vira Meta em Grupo automaticamente)</label>
                <div id="mf-assignees-box" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:6px;max-height:160px;overflow-y:auto;border:1px solid #CBD5E1;border-radius:6px;padding:10px;background:#F8FAFC;"></div>
              </div>
            </div>
          </div>
          <div class="sp-modal-footer">
            <button type="button" class="btn-action btn-action-secondary" onclick="closeMetaFormModal()">Cancelar</button>
            <button type="submit" class="btn-action btn-action-primary">💾 Salvar Meta</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: CHECK-IN MENSAL -->
    <div class="modal-overlay" id="modal-meta-checkin">
      <div class="modal-card" style="max-width:520px;">
        <div class="modal-header">
          <h3 style="margin:0;">📈 Registrar Check-in Mensal</h3>
          <button type="button" class="modal-close-btn" onclick="closeMetaCheckinModal()">&times;</button>
        </div>
        <form onsubmit="saveMetaCheckin(event)">
          <input type="hidden" id="mc-assign-id" value="">
          <div class="modal-body">
            <div id="mc-meta-label" style="font-size:13px;font-weight:700;color:#0F172A;margin-bottom:12px;"></div>
            <div class="sp-form-grid">
              <div class="sp-form-group">
                <label class="sp-form-label" for="mc-month">Mês de Referência *</label>
                <input type="month" id="mc-month" class="sp-form-input" required>
              </div>
              <div class="sp-form-group">
                <label class="sp-form-label" for="mc-status">Status *</label>
                <select id="mc-status" class="sp-form-select">
                  <option value="em_andamento">Em Andamento</option>
                  <option value="atencao">Atenção</option>
                  <option value="em_risco">Em Risco</option>
                  <option value="concluida">Concluída</option>
                </select>
              </div>
              <div class="sp-form-group full-width">
                <label class="sp-form-label" for="mc-pct">Progresso Atual (%): <b id="mc-pct-val">0%</b></label>
                <input type="range" id="mc-pct" min="0" max="100" step="5" value="0" style="width:100%;" oninput="document.getElementById('mc-pct-val').innerText=this.value+'%'">
              </div>
              <div class="sp-form-group full-width">
                <label class="sp-form-label" for="mc-summary">Resumo da Evolução *</label>
                <textarea id="mc-summary" class="sp-form-textarea" rows="3" placeholder="Descreva os avanços do mês, entregas realizadas e próximos passos..." required></textarea>
              </div>
            </div>
          </div>
          <div class="sp-modal-footer">
            <button type="button" class="btn-action btn-action-secondary" onclick="closeMetaCheckinModal()">Cancelar</button>
            <button type="submit" class="btn-action btn-action-primary">💾 Salvar Check-in</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: EVIDÊNCIA + VALIDAÇÃO SEMÂNTICA -->
    <div class="modal-overlay" id="modal-meta-evidence">
      <div class="modal-card" style="max-width:560px;">
        <div class="modal-header">
          <h3 style="margin:0;">📎 Anexar Evidência (com Pré-Análise Semântica)</h3>
          <button type="button" class="modal-close-btn" onclick="closeMetaEvidenceModal()">&times;</button>
        </div>
        <form onsubmit="saveMetaEvidence(event)">
          <input type="hidden" id="me-assign-id" value="">
          <div class="modal-body">
            <div id="me-meta-label" style="font-size:13px;font-weight:700;color:#0F172A;margin-bottom:10px;"></div>
            <div class="sp-form-group">
              <label class="sp-form-label" for="me-title">Nome / Título da Evidência *</label>
              <input type="text" id="me-title" class="sp-form-input" placeholder="Ex: Relatório KPI Perdas Q1 2026" required>
            </div>
            <div class="sp-form-group">
              <label class="sp-form-label" for="me-url">Link da Evidência (Google Drive / Sheets / Relatório)</label>
              <input type="url" id="me-url" class="sp-form-input" placeholder="https://docs.google.com/...">
            </div>
            <div class="sp-form-group">
              <label class="sp-form-label" for="me-text">Resumo / Conteúdo da Evidência (usado na validação semântica automática) *</label>
              <textarea id="me-text" class="sp-form-textarea" rows="3" placeholder="Cole aqui os resultados, indicadores ou justificativa técnica da evidência..." required></textarea>
            </div>
          </div>
          <div class="sp-modal-footer">
            <button type="button" class="btn-action btn-action-secondary" onclick="closeMetaEvidenceModal()">Cancelar</button>
            <button type="submit" class="btn-action btn-action-primary">🤖 Validar &amp; Registrar Evidência</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: FEEDBACK -->
    <div class="modal-overlay" id="modal-meta-feedback">
      <div class="modal-card" style="max-width:500px;">
        <div class="modal-header">
          <h3 style="margin:0;">💬 Registrar Feedback / Orientação</h3>
          <button type="button" class="modal-close-btn" onclick="closeMetaFeedbackModal()">&times;</button>
        </div>
        <form onsubmit="saveMetaFeedback(event)">
          <input type="hidden" id="mfb-assign-id" value="">
          <div class="modal-body">
            <div id="mfb-meta-label" style="font-size:13px;font-weight:700;color:#0F172A;margin-bottom:10px;"></div>
            <div class="sp-form-group">
              <label class="sp-form-label" for="mfb-msg">Mensagem / Orientação *</label>
              <textarea id="mfb-msg" class="sp-form-textarea" rows="3" placeholder="Escreva o feedback para o colaborador..." required></textarea>
            </div>
          </div>
          <div class="sp-modal-footer">
            <button type="button" class="btn-action btn-action-secondary" onclick="closeMetaFeedbackModal()">Cancelar</button>
            <button type="submit" class="btn-action btn-action-primary">💬 Salvar Feedback</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: CONFIRMAR EXCLUSÃO DE META (IN-DOM) -->
    <div class="modal-overlay" id="modal-meta-delete">
      <div class="modal-card" style="max-width:440px;">
        <div class="modal-header" style="background:#FEF2F2;">
          <h3 style="margin:0;color:#991B1B;">🗑️ Excluir Meta</h3>
          <button type="button" class="modal-close-btn" onclick="closeMetaDeleteModal()">&times;</button>
        </div>
        <div class="modal-body">
          <input type="hidden" id="mdel-goal-id" value="">
          <p id="mdel-goal-msg" style="font-size:13.5px;color:#334155;margin:0;"></p>
        </div>
        <div class="sp-modal-footer">
          <button type="button" class="btn-action btn-action-secondary" onclick="closeMetaDeleteModal()">Cancelar</button>
          <button type="button" class="btn-action" style="background:#DC2626;color:#FFFFFF;" onclick="confirmDeleteMeta()">🗑️ Excluir Definitivamente</button>
        </div>
      </div>
    </div>
"""


SOBREAVISO_AND_METAS_JS = r"""
    // =========================================================================
    // MÓDULO 1: SOBREAVISO EASY — MOTOR CLIENT-SIDE + PLANILHAS OFICIAIS RH
    // =========================================================================
    const SOBREAVISO_PREBUILT_DATA = __SOBREAVISO_PREBUILT_JSON__;
    const SA_COLABORADORES = {
      Cleber:    { nome_completo: "Cleber de Souza Gonçalves",        id: "1000461", aliases: ["cleber"] },
      Marcos:    { nome_completo: "Marcos Antonio Bezerra da Silva",  id: "1000304", aliases: ["marcos"] },
      Marcelo:   { nome_completo: "Marcelo Pereira Silva",            id: "1000489", aliases: ["marcelo"] },
      Lucieudes: { nome_completo: "Lucieudes Vicente Ferreira",       id: "1003832", aliases: ["lucieudes", "luciuedes"] },
      Vinicius:  { nome_completo: "Vinicius Dantas Ferreira da Silva",id: "1011369", aliases: ["vinicius", "luis"] }
    };
    const SA_MESES_MAP = {
      Janeiro: 1, Fevereiro: 2, "Março": 3, Abril: 4, Maio: 5, Junho: 6,
      Julho: 7, Agosto: 8, Setembro: 9, Outubro: 10, Novembro: 11, Dezembro: 12
    };
    const SA_DIAS_SEMANA = ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado"];
    const SA_MANUAL_KEY = "sp_sobreaviso_manual_v1";
    const SA_HE_KEY = "sp_sobreaviso_he_v1";
    const SA_IMPORTED_ESCALA_KEY = "sp_sobreaviso_imported_escala_v1";
    let lastSobreavisoResult = null;

    function calcularPascoaJS(ano) {
      const a = ano % 19;
      const b = Math.floor(ano / 100);
      const c = ano % 100;
      const d = Math.floor(b / 4);
      const e = b % 4;
      const f = Math.floor((b + 8) / 25);
      const g = Math.floor((b - f + 1) / 3);
      const h = (19 * a + b - d - g + 15) % 30;
      const i = Math.floor(c / 4);
      const k = c % 4;
      const l = (32 + 2 * e + 2 * i - h - k) % 7;
      const m = Math.floor((a + 11 * h + 22 * l) / 451);
      const mes = Math.floor((h + l - 7 * m + 114) / 31);
      const dia = ((h + l - 7 * m + 114) % 31) + 1;
      return new Date(ano, mes - 1, dia);
    }

    function getFeriadosAnoJS(ano) {
      const map = {};
      const fmtKey = (dt) => `${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}-${String(dt.getDate()).padStart(2,'0')}`;
      const addDays = (dt, n) => new Date(dt.getFullYear(), dt.getMonth(), dt.getDate() + n);
      const fixed = [
        [1, 1, "Confraternização Universal"], [4, 21, "Tiradentes"], [5, 1, "Dia do Trabalho"],
        [9, 7, "Independência do Brasil"], [10, 12, "Nossa Senhora Aparecida"], [11, 2, "Finados"],
        [11, 15, "Proclamação da República"], [11, 20, "Dia da Consciência Negra"], [12, 25, "Natal"]
      ];
      fixed.forEach(([m, d, name]) => { map[fmtKey(new Date(ano, m - 1, d))] = name; });
      const pascoa = calcularPascoaJS(ano);
      map[fmtKey(addDays(pascoa, -47))] = "Carnaval (Terça-Feira)";
      map[fmtKey(addDays(pascoa, -2))]  = "Sexta-Feira Santa";
      map[fmtKey(pascoa)]               = "Páscoa";
      map[fmtKey(addDays(pascoa, 60))]  = "Corpus Christi";
      return map;
    }

    function getSaManualDays() {
      try { return JSON.parse(localStorage.getItem(SA_MANUAL_KEY) || "[]"); } catch (e) { return []; }
    }
    function getSaHeMap() {
      try { return JSON.parse(localStorage.getItem(SA_HE_KEY) || "{}"); } catch (e) { return {}; }
    }
    function getSaEscalaSource() {
      try {
        const imp = JSON.parse(localStorage.getItem(SA_IMPORTED_ESCALA_KEY) || "null");
        if (imp && imp.escala_by_month) return imp.escala_by_month;
      } catch (e) {}
      return (SOBREAVISO_PREBUILT_DATA && SOBREAVISO_PREBUILT_DATA.escala_by_month) || {};
    }

    function matchSaColabKey(txt) {
      const low = String(txt || "").toLowerCase();
      for (const k of Object.keys(SA_COLABORADORES)) {
        if (SA_COLABORADORES[k].aliases.some(a => low.includes(a))) return k;
      }
      return null;
    }

    function initSobreavisoGenPane() {
      const sel = document.getElementById("sa-colab");
      const mSel = document.getElementById("sa-manual-colab");
      if (sel && sel.options.length <= 1) {
        Object.keys(SA_COLABORADORES).forEach(k => {
          const info = SA_COLABORADORES[k];
          const opt = document.createElement("option");
          opt.value = k;
          opt.textContent = `${k} — ${info.nome_completo} (ID ${info.id})`;
          sel.appendChild(opt);
        });
      }
      if (mSel && mSel.options.length === 0) {
        Object.keys(SA_COLABORADORES).forEach(k => {
          const opt = document.createElement("option");
          opt.value = k;
          opt.textContent = `${k} — ${SA_COLABORADORES[k].nome_completo}`;
          mSel.appendChild(opt);
        });
      }
      runSobreavisoPreview();
    }

    function computeSobreaviso(mes, ano, colabFilter) {
      const mNum = SA_MESES_MAP[mes] || 12;
      const feriados = getFeriadosAnoJS(ano);
      const escalaAll = getSaEscalaSource();
      const escalaMes = escalaAll[mes] || {};
      const heMap = getSaHeMap();
      const manualAll = getSaManualDays();
      const eventos = (SOBREAVISO_PREBUILT_DATA && SOBREAVISO_PREBUILT_DATA.eventos) || [];

      // Mapear jogos de Streaming por colaborador e dia do mês/ano
      const jogosPorColab = {};
      Object.keys(SA_COLABORADORES).forEach(k => { jogosPorColab[k] = {}; });
      eventos.forEach(ev => {
        const dt = new Date(ev.data);
        if (isNaN(dt.getTime())) return;
        if (dt.getUTCFullYear() !== ano || (dt.getUTCMonth() + 1) !== mNum) return;
        const dNum = dt.getUTCDate();
        const ck = matchSaColabKey(ev.responsavel);
        if (ck) {
          if (!jogosPorColab[ck][dNum]) jogosPorColab[ck][dNum] = [];
          jogosPorColab[ck][dNum].push(ev.partida || "Partida de Streaming");
        }
      });

      const targetCols = (colabFilter && colabFilter !== "TODOS" && SA_COLABORADORES[colabFilter])
        ? [colabFilter]
        : Object.keys(SA_COLABORADORES);

      const resumo = [];
      const detalhes = [];
      let totalDiasAll = 0, totalExtrasAll = 0, totalHorasAll = 0;

      targetCols.forEach(ck => {
        const info = SA_COLABORADORES[ck];
        const diasEscala = new Set((escalaMes[ck] || []).map(Number));
        const diasJogos = new Set(Object.keys(jogosPorColab[ck] || {}).map(Number));
        const manualForCol = {};
        manualAll.forEach(m => {
          if (m.colab === ck && m.year === ano && m.month === mNum) {
            manualForCol[Number(m.day)] = m;
          }
        });
        const diasManuais = new Set(Object.keys(manualForCol).map(Number));

        const todosDiasSet = new Set([...diasEscala, ...diasJogos, ...diasManuais]);
        const todosDias = Array.from(todosDiasSet).sort((a, b) => a - b);

        let colHorasBrutas = 0, colHeTotal = 0, colHorasLiquidas = 0, colExtras = 0;
        const colRows = [];

        todosDias.forEach(dNum => {
          const dt = new Date(ano, mNum - 1, dNum);
          if (dt.getMonth() !== mNum - 1) return;
          const isoKey = `${ano}-${String(mNum).padStart(2,'0')}-${String(dNum).padStart(2,'0')}`;
          const dataBr = `${String(dNum).padStart(2,'0')}/${String(mNum).padStart(2,'0')}/${ano}`;
          const dow = dt.getDay();
          const diaSemana = SA_DIAS_SEMANA[dow];
          const holName = feriados[isoKey] || "";
          const isHoliday = Boolean(holName);
          const isWeekend = (dow === 0 || dow === 6);
          const isFull24 = isWeekend || isHoliday;
          const horasBrutas = isFull24 ? 24 : 13;
          const horarioLabel = isFull24 ? "00:00 - 24:00 (24h)" : "00:00-08:00 / 19:00-24:00 (13h)";

          let origem = "Escala Regular";
          if (!diasEscala.has(dNum)) {
            if (diasManuais.has(dNum)) { origem = "Manual"; }
            else { origem = "Jogo Extra"; colExtras++; }
          }
          const heKey = `${ck}|${isoKey}`;
          const heVal = Math.max(0, Math.min(horasBrutas, parseFloat(heMap[heKey] || 0) || 0));
          const horasLiq = Math.max(0, horasBrutas - heVal);

          const partidas = [];
          if (holName) partidas.push(`🔴 ${holName}`);
          if (jogosPorColab[ck][dNum]) partidas.push(...jogosPorColab[ck][dNum]);
          if (manualForCol[dNum] && manualForCol[dNum].desc) partidas.push(`Manual: ${manualForCol[dNum].desc}`);

          colHorasBrutas += horasBrutas;
          colHeTotal += heVal;
          colHorasLiquidas += horasLiq;

          const rowObj = {
            colabKey: ck, nome_completo: info.nome_completo, id: info.id,
            day: dNum, isoKey, dataBr, diaSemana, origem, horarioLabel,
            isHoliday, isWeekend, isFull24, holName,
            horasBrutas, heVal, horasLiq,
            partidasText: partidas.join(" | "),
            manualId: manualForCol[dNum] ? manualForCol[dNum].id : ""
          };
          colRows.push(rowObj);
          detalhes.push(rowObj);
        });

        totalDiasAll += colRows.length;
        totalExtrasAll += colExtras;
        totalHorasAll += colHorasLiquidas;

        resumo.push({
          colabKey: ck, nome_completo: info.nome_completo, id: info.id,
          total_dias: colRows.length, jogos_fora_escala: colExtras,
          total_he: colHeTotal, total_horas: colHorasLiquidas,
          mes, ano, rows: colRows
        });
      });

      return { mes, ano, colabFilter, resumo, detalhes, totalDiasAll, totalExtrasAll, totalHorasAll };
    }

    function runSobreavisoPreview(userTriggered = false) {
      const mes = document.getElementById("sa-mes")?.value || "Dezembro";
      const ano = parseInt(document.getElementById("sa-ano")?.value || "2026", 10) || 2026;
      const colab = document.getElementById("sa-colab")?.value || "TODOS";
      const res = computeSobreaviso(mes, ano, colab);
      lastSobreavisoResult = res;
      const canWriteSa = typeof canUserWrite === "function" ? canUserWrite("sobreaviso-gen") : true;
      const btnAddMan = document.getElementById("btn-sa-add-manual");
      const btnImpXlsx = document.getElementById("btn-sa-import-xlsx");
      if (btnAddMan) btnAddMan.style.display = canWriteSa ? "inline-flex" : "none";
      if (btnImpXlsx) btnImpXlsx.style.display = canWriteSa ? "inline-flex" : "none";

      const ativos = res.resumo.filter(r => r.total_dias > 0).length;
      const elA = document.getElementById("sa-kpi-ativos");
      const elD = document.getElementById("sa-kpi-dias");
      const elE = document.getElementById("sa-kpi-extras");
      const elH = document.getElementById("sa-kpi-horas");
      if (elA) elA.innerText = ativos;
      if (elD) elD.innerText = res.totalDiasAll;
      if (elE) elE.innerText = res.totalExtrasAll;
      if (elH) elH.innerText = `${Number(res.totalHorasAll.toFixed(1))}h`;

      if (userTriggered) {
        const kpiBox = document.getElementById("sa-kpis");
        if (kpiBox) {
          kpiBox.style.transition = "transform 0.15s ease";
          kpiBox.style.transform = "scale(1.01)";
          setTimeout(() => { kpiBox.style.transform = "scale(1)"; }, 180);
        }
        showToast(`⚡ Sobreaviso recalculado (${mes}/${ano}): ${ativos} colaborador(es), ${res.totalDiasAll} dias (${res.totalExtrasAll} jogos extras) → ${Number(res.totalHorasAll.toFixed(1))}h a pagar!`, "success");
      }

      const sTbody = document.getElementById("sa-summary-tbody");
      if (sTbody) {
        sTbody.innerHTML = res.resumo.map(r => `
          <tr>
            <td><b>${r.nome_completo}</b> <span style="color:#64748B;font-size:11.5px;">(${r.colabKey})</span></td>
            <td style="font-family:monospace;">${r.id}</td>
            <td class="td-center"><b>${r.total_dias}</b></td>
            <td class="td-center">${r.jogos_fora_escala > 0 ? `<span class="sp-badge" style="background:#FEF3C7;color:#92400E;">+${r.jogos_fora_escala}</span>` : '0'}</td>
            <td class="td-center">${r.total_he > 0 ? `${r.total_he}h` : '-'}</td>
            <td class="td-center"><b style="color:#15803D;">${Number(r.total_horas.toFixed(1))}h</b></td>
            <td class="td-center">
              <button type="button" class="sp-btn-cmd" style="padding:4px 10px;font-size:12px;" onclick="downloadSingleSobreavisoXlsx('${r.colabKey}')" ${r.total_dias === 0 ? 'disabled' : ''}>📥 Baixar .xlsx</button>
            </td>
          </tr>
        `).join("");
      }

      const dTbody = document.getElementById("sa-details-tbody");
      if (dTbody) {
        if (res.detalhes.length === 0) {
          dTbody.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:20px;color:#64748B;">Nenhum dia de sobreaviso encontrado para ${mes}/${ano}. Use <b>➕ Dia Extra Manual</b> ou <b>📂 Importar Escala (.xlsx)</b>.</td></tr>`;
        } else {
          dTbody.innerHTML = res.detalhes.map(r => {
            const origBadge = r.origem === "Jogo Extra"
              ? `<span class="sp-badge" style="background:#FEF3C7;color:#92400E;">⚽ Jogo Extra</span>`
              : (r.origem === "Manual"
                ? `<span class="sp-badge" style="background:#EDE9FE;color:#5B21B6;">✏️ Manual</span>`
                : `<span class="sp-badge" style="background:#DBEAFE;color:#1E40AF;">📅 Escala Regular</span>`);
            const rowStyle = r.isHoliday ? "background:#FEF2F2;color:#B91C1C;font-weight:700;" : "";
            return `
              <tr style="${rowStyle}">
                <td><b>${r.colabKey}</b></td>
                <td style="font-family:monospace;">${r.dataBr}</td>
                <td>${r.diaSemana}</td>
                <td class="td-center">${origBadge}</td>
                <td style="font-size:12px;">${r.horarioLabel}</td>
                <td class="td-center">${r.horasBrutas}h</td>
                <td class="td-center">
                  <input type="number" min="0" max="${r.horasBrutas}" step="0.5" value="${r.heVal}" ${canWriteSa ? "" : "disabled"} style="width:68px;padding:3px 6px;border:1px solid #CBD5E1;border-radius:4px;text-align:center;" onchange="updateSaHeValue('${r.colabKey}','${r.isoKey}',this.value)">
                </td>
                <td class="td-center"><b style="color:#15803D;">${Number(r.horasLiq.toFixed(1))}h</b></td>
                <td style="font-size:12px;color:${r.isHoliday ? '#B91C1C' : '#475569'};">${r.partidasText || '-'}</td>
                <td class="td-center">${(r.manualId && canWriteSa) ? `<button type="button" class="sp-btn-cmd" style="padding:2px 7px;color:#DC2626;" onclick="removeSaManualDay('${r.manualId}')" title="Remover dia manual">🗑️</button>` : '-'}</td>
              </tr>
            `;
          }).join("");
        }
      }
    }

    function updateSaHeValue(colabKey, isoKey, val) {
      const map = getSaHeMap();
      const num = Math.max(0, parseFloat(val) || 0);
      if (num > 0) map[`${colabKey}|${isoKey}`] = num;
      else delete map[`${colabKey}|${isoKey}`];
      try { localStorage.setItem(SA_HE_KEY, JSON.stringify(map)); } catch (e) {}
      runSobreavisoPreview();
    }

    function openAddSaDayModal() {
      const m = document.getElementById("modal-sa-add-day");
      if (m) m.style.display = "flex";
    }
    function closeAddSaDayModal() {
      const m = document.getElementById("modal-sa-add-day");
      if (m) m.style.display = "none";
    }
    function saveAddSaDay(ev) {
      ev.preventDefault();
      const colab = document.getElementById("sa-manual-colab")?.value;
      const dtStr = document.getElementById("sa-manual-date")?.value;
      const desc = (document.getElementById("sa-manual-desc")?.value || "").trim();
      if (!colab || !dtStr) return;
      const parts = dtStr.split("-").map(Number);
      const list = getSaManualDays();
      const entry = { id: "sam_" + Date.now(), colab, year: parts[0], month: parts[1], day: parts[2], desc };
      list.push(entry);
      try { localStorage.setItem(SA_MANUAL_KEY, JSON.stringify(list)); } catch (e) {}
      if (typeof pushGenericListItemToCloud === "function") {
        pushGenericListItemToCloud("Sobreaviso_Manual_IBOPE", entry, entry.id);
      }
      closeAddSaDayModal();
      runSobreavisoPreview();
      showToast(`✅ Dia extra manual adicionado para ${colab} (${dtStr})!`, "success");
    }
    function removeSaManualDay(id) {
      const list = getSaManualDays().filter(x => x.id !== id);
      try { localStorage.setItem(SA_MANUAL_KEY, JSON.stringify(list)); } catch (e) {}
      runSobreavisoPreview();
      showToast("🗑️ Dia manual removido.", "info");
    }

    async function buildRhExcelBufferForColab(colabData) {
      if (typeof ExcelJS === "undefined") return null;
      const wb = new ExcelJS.Workbook();
      const ws = wb.addWorksheet("SobreAviso");
      ws.columns = [
        { width: 14 }, { width: 16 }, { width: 14 }, { width: 14 }, { width: 14 },
        { width: 14 }, { width: 16 }, { width: 14 }, { width: 12 }, { width: 20 }
      ];
      ws.mergeCells("A1:G1");
      ws.getCell("A1").value = `Plantões - Referente ao mês de ${colabData.mes}/${colabData.ano}`;
      ws.getCell("A1").font = { name: "Calibri", size: 11, bold: true };
      ws.getCell("A1").alignment = { horizontal: "center", vertical: "middle" };

      ws.mergeCells("A2:J2");
      ws.getCell("A2").value = `Contratado: ${colabData.nome_completo.padEnd(45, " ")} ID: ${colabData.id}`;
      ws.getCell("A2").font = { name: "Calibri", size: 10, bold: true };

      const headers = ["Data", "Dia da Semana", "Hora Inicial", "Hora Final", "Hora Inicial", "Hora Final", "Total Plantão", "HE do Dia", "", "Plantão a ser Pago"];
      const thinGray = { style: "thin", color: { argb: "FFB0B0B0" } };
      const borderAll = { top: thinGray, left: thinGray, bottom: thinGray, right: thinGray };
      const hRow = ws.getRow(4);
      headers.forEach((h, idx) => {
        const c = hRow.getCell(idx + 1);
        c.value = h;
        c.font = { name: "Calibri", size: 9, bold: true, color: { argb: "FFFFFFFF" } };
        c.fill = { type: "pattern", pattern: "solid", fgColor: { argb: "FF000000" } };
        c.alignment = { horizontal: "center", vertical: "middle" };
        c.border = borderAll;
      });

      const timeFmt = "[h]:mm:ss";
      let rowIdx = 5;
      colabData.rows.forEach(r => {
        const rr = ws.getRow(rowIdx);
        rr.getCell(1).value = r.dataBr;
        rr.getCell(2).value = r.diaSemana;
        if (r.isFull24) {
          rr.getCell(3).value = 0.0;
          rr.getCell(6).value = 1.0;
          rr.getCell(7).value = 1.0;
        } else {
          rr.getCell(3).value = 0.0;
          rr.getCell(4).value = 8 / 24;
          rr.getCell(5).value = 19 / 24;
          rr.getCell(6).value = 1.0;
          rr.getCell(7).value = 13 / 24;
        }
        if (r.heVal > 0) rr.getCell(8).value = r.heVal / 24;
        rr.getCell(10).value = { formula: `G${rowIdx}-H${rowIdx}` };
        for (let ci = 1; ci <= 10; ci++) {
          const cell = rr.getCell(ci);
          cell.font = r.isHoliday
            ? { name: "Calibri", size: 9, bold: true, color: { argb: "FFFF0000" } }
            : { name: "Calibri", size: 9 };
          cell.border = borderAll;
          cell.alignment = { horizontal: "center", vertical: "middle" };
          if ([3, 4, 5, 6, 7, 8, 10].includes(ci)) cell.numFmt = timeFmt;
        }
        rowIdx++;
      });

      const gridEnd = Math.max(19, rowIdx + 1);
      for (let er = rowIdx; er <= gridEnd; er++) {
        const rr = ws.getRow(er);
        rr.getCell(10).value = { formula: `G${er}-H${er}` };
        for (let ci = 1; ci <= 10; ci++) {
          rr.getCell(ci).border = borderAll;
          if ([3, 4, 5, 6, 7, 8, 10].includes(ci)) rr.getCell(ci).numFmt = timeFmt;
        }
      }

      const totalRow = gridEnd + 2;
      ws.getCell(`I${totalRow}`).value = "Total =";
      ws.getCell(`I${totalRow}`).font = { name: "Calibri", size: 10, bold: true };
      ws.getCell(`I${totalRow}`).alignment = { horizontal: "right" };
      const totCell = ws.getCell(`J${totalRow}`);
      totCell.value = { formula: `SUM(J5:J${gridEnd})` };
      totCell.numFmt = timeFmt;
      totCell.font = { name: "Calibri", size: 10, bold: true };
      totCell.alignment = { horizontal: "center" };
      const medBlk = { style: "medium", color: { argb: "FF000000" } };
      totCell.border = { top: medBlk, left: medBlk, bottom: medBlk, right: medBlk };

      const footRow = totalRow + 3;
      const footSub = footRow + 1;
      const thinBlk = { style: "thin", color: { argb: "FF000000" } };
      ws.mergeCells(`F${footRow}:H${footRow}`);
      ws.getCell(`F${footRow}`).value = colabData.nome_completo;
      ws.getCell(`F${footRow}`).font = { name: "Calibri", size: 10, bold: true };
      ws.getCell(`F${footRow}`).alignment = { horizontal: "center" };
      for (let ci = 6; ci <= 8; ci++) ws.getRow(footRow).getCell(ci).border = { top: thinBlk };

      ws.mergeCells(`A${footSub}:C${footSub}`);
      ws.getCell(`A${footSub}`).value = "GESTOR";
      ws.getCell(`A${footSub}`).font = { name: "Calibri", size: 9, bold: true, color: { argb: "FFFF0000" } };
      ws.getCell(`A${footSub}`).alignment = { horizontal: "center" };
      for (let ci = 1; ci <= 3; ci++) ws.getRow(footSub).getCell(ci).border = { top: thinBlk };

      ws.mergeCells(`F${footSub}:H${footSub}`);
      ws.getCell(`F${footSub}`).value = `ID:${colabData.id}      COLABORADOR`;
      ws.getCell(`F${footSub}`).font = { name: "Calibri", size: 9, bold: true, color: { argb: "FFFF0000" } };
      ws.getCell(`F${footSub}`).alignment = { horizontal: "center" };

      return await wb.xlsx.writeBuffer();
    }

    function triggerBlobDownload(blob, filename) {
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      setTimeout(() => { document.body.removeChild(a); URL.revokeObjectURL(url); }, 300);
    }

    async function downloadSingleSobreavisoXlsx(colabKey) {
      if (!lastSobreavisoResult) runSobreavisoPreview();
      const target = lastSobreavisoResult.resumo.find(r => r.colabKey === colabKey);
      if (!target || target.total_dias === 0) {
        showToast("Sem dias de sobreaviso para exportar neste mês.", "warning");
        return;
      }
      const buf = await buildRhExcelBufferForColab(target);
      if (!buf) {
        exportSobreavisoCSV();
        showToast("ℹ️ Biblioteca ExcelJS offline — exportado em CSV compatível com Excel.", "info");
        return;
      }
      const blob = new Blob([buf], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
      triggerBlobDownload(blob, `SobreAviso_${target.colabKey}_${target.mes}_${target.ano}.xlsx`);
      showToast(`✅ Planilha oficial RH baixada: SobreAviso_${target.colabKey}_${target.mes}_${target.ano}.xlsx`, "success");
    }

    async function downloadSobreavisoRH() {
      if (!lastSobreavisoResult) runSobreavisoPreview();
      const res = lastSobreavisoResult;
      const ativos = res.resumo.filter(r => r.total_dias > 0);
      if (ativos.length === 0) {
        showToast("Nenhum colaborador ativo com plantões neste mês.", "warning");
        return;
      }
      if (ativos.length === 1) {
        return downloadSingleSobreavisoXlsx(ativos[0].colabKey);
      }
      if (typeof ExcelJS === "undefined" || typeof JSZip === "undefined") {
        exportSobreavisoCSV();
        showToast("ℹ️ Modo offline — exportado consolidado CSV compatível com Excel.", "info");
        return;
      }
      const zip = new JSZip();
      for (const col of ativos) {
        const buf = await buildRhExcelBufferForColab(col);
        const safeName = col.nome_completo.replace(/\s+/g, "_");
        zip.file(`SobreAviso_${safeName}_${col.mes}_${col.ano}.xlsx`, buf);
      }
      const zipBlob = await zip.generateAsync({ type: "blob" });
      triggerBlobDownload(zipBlob, `SobreAviso_Equipe_${res.mes}_${res.ano}.zip`);
      showToast(`✅ Lote RH (.zip) gerado com ${ativos.length} planilhas oficiais!`, "success");
    }

    async function importSobreavisoEscalaXlsx(inputEl) {
      const file = inputEl && inputEl.files && inputEl.files[0];
      if (!file) return;
      if (typeof ExcelJS === "undefined") {
        showToast("⚠️ ExcelJS indisponível offline para leitura de .xlsx.", "warning");
        return;
      }
      try {
        const buf = await file.arrayBuffer();
        const wb = new ExcelJS.Workbook();
        await wb.xlsx.load(buf);
        const parsed = {};
        Object.keys(SA_MESES_MAP).forEach(m => {
          parsed[m] = {};
          Object.keys(SA_COLABORADORES).forEach(k => { parsed[m][k] = []; });
        });
        wb.worksheets.forEach(ws => {
          const wLow = ws.name.trim().toLowerCase();
          const mesMatch = Object.keys(SA_MESES_MAP).find(m => wLow === m.toLowerCase() || (m === "Dezembro" && wLow.startsWith("dezembro")));
          if (!mesMatch) return;
          let dayRow = 4, saRow = 25;
          for (let r = 1; r <= Math.min(12, ws.rowCount); r++) {
            const ints = [];
            for (let c = 1; c <= Math.min(40, ws.columnCount); c++) {
              const v = Number(ws.getRow(r).getCell(c).value);
              if (Number.isInteger(v) && v >= 1 && v <= 31) ints.push(v);
            }
            if (ints.length >= 10 && ints.includes(1) && ints.includes(2)) { dayRow = r; break; }
          }
          for (let r = 15; r <= Math.min(40, ws.rowCount); r++) {
            const a = String(ws.getRow(r).getCell(1).value || "").toLowerCase();
            if (a.includes("sobre") && (a.includes("atendimento") || a.includes("aviso"))) { saRow = r; break; }
          }
          for (let c = 1; c <= Math.min(45, ws.columnCount); c++) {
            const dVal = Number(ws.getRow(dayRow).getCell(c).value);
            if (!Number.isInteger(dVal) || dVal < 1 || dVal > 31) continue;
            const raw = ws.getRow(saRow).getCell(c).value;
            const txt = (raw && typeof raw === "object" && raw.result) ? String(raw.result) : String(raw || "");
            const ck = matchSaColabKey(txt);
            if (ck && !parsed[mesMatch][ck].includes(dVal)) parsed[mesMatch][ck].push(dVal);
          }
        });
        localStorage.setItem(SA_IMPORTED_ESCALA_KEY, JSON.stringify({ escala_by_month: parsed, fileName: file.name, importedAt: new Date().toISOString() }));
        const badge = document.getElementById("sa-source-badge");
        if (badge) badge.innerText = `Fonte: ${file.name} (Importado)`;
        runSobreavisoPreview();
        showToast(`✅ Escala '${file.name}' importada e recalculada com sucesso!`, "success");
      } catch (e) {
        showToast("⚠️ Falha ao ler planilha .xlsx: " + e.message, "warning");
      } finally {
        inputEl.value = "";
      }
    }

    function exportSobreavisoCSV() {
      if (!lastSobreavisoResult) runSobreavisoPreview();
      const rows = [["Colaborador", "Matrícula", "Data", "Dia", "Origem", "Horários", "Plantão (h)", "HE (h)", "A Pagar (h)", "Partidas / Feriado"]];
      lastSobreavisoResult.detalhes.forEach(r => {
        rows.push([r.nome_completo, r.id, r.dataBr, r.diaSemana, r.origem, r.horarioLabel, r.horasBrutas, r.heVal, r.horasLiq, r.partidasText]);
      });
      const csv = "\uFEFF" + rows.map(r => r.map(v => '"' + String(v ?? "").replace(/"/g, '""') + '"').join(";")).join("\r\n");
      triggerBlobDownload(new Blob([csv], { type: "text/csv;charset=utf-8;" }), `SobreAviso_${lastSobreavisoResult.mes}_${lastSobreavisoResult.ano}.csv`);
    }

    async function copySobreavisoSummary() {
      if (!lastSobreavisoResult) runSobreavisoPreview();
      const r = lastSobreavisoResult;
      const lines = [`⚡ Resumo Sobreaviso — ${r.mes}/${r.ano}`, ""];
      r.resumo.filter(x => x.total_dias > 0).forEach(x => {
        lines.push(`• ${x.nome_completo} (ID ${x.id}): ${x.total_dias} dias (${x.jogos_fora_escala} extras) → ${Number(x.total_horas.toFixed(1))}h`);
      });
      lines.push("", `Total Geral: ${r.totalDiasAll} dias | ${Number(r.totalHorasAll.toFixed(1))}h a pagar`);
      try {
        await navigator.clipboard.writeText(lines.join("\n"));
        showToast("📋 Resumo de Sobreaviso copiado para a área de transferência!", "success");
      } catch (e) {
        showToast("ℹ️ Não foi possível acessar o clipboard automaticamente.", "info");
      }
    }

    // =========================================================================
    // MÓDULO 2: GERENCIAMENTO DE METAS (PADRÃO WORKDAY + CALIBRAÇÃO 1-5)
    // =========================================================================
    const METAS_STORE_KEY = "sp_metas_gestao_v1";
    const METAS_MANAGER_EMAILS = new Set(["cleber.goncalves@ibope.com", "luiz.lemos@ibope.com"]);
    const MG_STOPWORDS = new Set(["para","com","sem","por","dos","das","nos","nas","uma","uns","umas","que","como","mais","menos","sobre","entre","pela","pelo","este","esta","esse","essa","isso","aqui","onde","quando","porque","muito","cada","todos","todas","outro","outra","apos","antes","ate","desde","junto","base","meio","atraves","seus","suas","nossos","nossas"]);
    let currentMetasGestaoTab = "metas";

    function isMetasManager() {
      const ident = typeof resolveActiveIdentity === "function" ? resolveActiveIdentity() : { email: "", baseLevel: "owner", isOwner: true };
      const em = String(ident.email || "").trim().toLowerCase();
      if (em) return METAS_MANAGER_EMAILS.has(em);
      // Sessão padrão admin local (Cleber) sem ?user= específico
      const selVal = String(document.getElementById("user-role-select")?.value || "").toLowerCase();
      if (selVal === "admin" || selVal === "" || selVal.includes("cleber.goncalves") || selVal.includes("luiz.lemos")) return true;
      return false;
    }

    function doesAssignmentBelongToUser(asg, ident) {
      const em = String((ident && ident.email) || "").trim().toLowerCase();
      const uName = String((ident && ident.name) || "").trim().toLowerCase();
      const asgEm = String((asg && asg.username) || "").trim().toLowerCase();
      const asgName = String((asg && asg.name) || "").trim().toLowerCase();
      if (em && asgEm === em) return true;
      if (em && asgEm && em.split("@")[0] === asgEm.split("@")[0]) return true;
      if (uName && asgName && (asgName === uName || asgName.includes(uName) || uName.includes(asgName))) return true;
      return false;
    }

    function buildSeedMetasState() {
      const nowIso = new Date().toISOString();
      return {
        goals: [
          {
            id: "goal_meta_01",
            code: "META-01",
            title: "1 - Manter KPIs – Suporte Captação Latam (Rádio e TV), com índice abaixo dos valores apresentados em 2025.",
            what_desc: "Reduzir junto aos países Latam (Brasil, Argentina, Colômbia, CAM, Peru e Uruguai), o indicador KPI apresentado em 2025; com base na ferramenta de KPI permitindo assim a tomada de decisões para a melhoria do processo.",
            how_items: [
              "Avaliar os resultados de perda de gravações",
              "Criar estratégias para manter/melhorar a performance dos resultados",
              "Através das novas tecnologias de TV (TBS) e Rádio (stream/sonifex) criar um planejamento para substituir os sistemas de gravações atuais"
            ],
            kpi_baseline: "Abaixo do índice KPI 2025",
            cycle_year: 2026,
            start_date: "2026-01-01",
            due_date: "2027-12-31",
            goal_type: "grupo",
            weight: 30,
            category: "KPIs & Qualidade",
            created_by: "Cleber de Souza Gonçalves",
            created_at: nowIso
          }
        ],
        assignments: [
          { id: "asg_1_marcos",    goal_id: "goal_meta_01", username: "marcos.silva@ibope.com",    name: "Marcos Antonio Bezerra da Silva",  status: "em_andamento", progress_pct: 15, how_done: [false, false, false], last_update_summary: "Planejamento inicial iniciado com levantamento de perdas de 2025.", checkins: [], evidences: [], feedbacks: [], calibration: null },
          { id: "asg_1_marcelo",   goal_id: "goal_meta_01", username: "marcelo.silva@ibope.com",   name: "Marcelo Pereira Silva",            status: "em_andamento", progress_pct: 15, how_done: [false, false, false], last_update_summary: "Planejamento inicial iniciado com levantamento de perdas de 2025.", checkins: [], evidences: [], feedbacks: [], calibration: null },
          { id: "asg_1_lucieudes", goal_id: "goal_meta_01", username: "lucieudes.ferreira@ibope.com", name: "Lucieudes Vicente Ferreira",    status: "em_andamento", progress_pct: 15, how_done: [false, false, false], last_update_summary: "Planejamento inicial iniciado com levantamento de perdas de 2025.", checkins: [], evidences: [], feedbacks: [], calibration: null },
          { id: "asg_1_vinicius",  goal_id: "goal_meta_01", username: "vinicius.dantas@ibope.com", name: "Vinicius Dantas Ferreira da Silva", status: "em_andamento", progress_pct: 15, how_done: [false, false, false], last_update_summary: "Planejamento inicial iniciado com levantamento de perdas de 2025.", checkins: [], evidences: [], feedbacks: [], calibration: null }
        ]
      };
    }

    function loadMetasState() {
      try {
        const raw = JSON.parse(localStorage.getItem(METAS_STORE_KEY) || "null");
        if (raw && Array.isArray(raw.goals) && Array.isArray(raw.assignments)) return raw;
      } catch (e) {}
      const seed = buildSeedMetasState();
      try { localStorage.setItem(METAS_STORE_KEY, JSON.stringify(seed)); } catch (e) {}
      return seed;
    }

    function saveMetasState(state, syncCloud = true) {
      try { localStorage.setItem(METAS_STORE_KEY, JSON.stringify(state)); } catch (e) {}
      if (syncCloud && typeof pushGenericListItemToCloud === "function") {
        pushGenericListItemToCloud("Gestao_Metas_IBOPE", { id: "metas_state_singleton", payload: state, updatedAt: new Date().toISOString() }, "metas_state_singleton");
      }
    }

    function getMetasEligibleCollaborators() {
      const map = new Map();
      const defaults = [
        { email: "marcos.silva@ibope.com", name: "Marcos Antonio Bezerra da Silva" },
        { email: "marcelo.silva@ibope.com", name: "Marcelo Pereira Silva" },
        { email: "lucieudes.ferreira@ibope.com", name: "Lucieudes Vicente Ferreira" },
        { email: "vinicius.dantas@ibope.com", name: "Vinicius Dantas Ferreira da Silva" },
        { email: "cleber.goncalves@ibope.com", name: "Cleber de Souza Gonçalves" },
        { email: "cassio.esteves@ibope.com", name: "Cassio Esteves de Oliveira" }
      ];
      defaults.forEach(d => map.set(d.email.toLowerCase(), d));
      if (Array.isArray(allPermissions)) {
        allPermissions.forEach(p => {
          const em = String(p.email || "").trim().toLowerCase();
          if (em && em.includes("@") && !String(p.type || "").toLowerCase().includes("grupo")) {
            map.set(em, { email: em, name: p.name || em });
          }
        });
      }
      return Array.from(map.values()).sort((a, b) => a.name.localeCompare(b.name, "pt-BR"));
    }

    function evaluateEvidenceSemanticJS(goal, evTitle, evText) {
      const norm = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
      const tokenize = (s) => new Set(norm(s).split(/[^a-z0-9]+/).filter(w => w.length >= 3 && !MG_STOPWORDS.has(w)));
      const goalKw = tokenize(`${goal.title} ${goal.what_desc} ${(goal.how_items || []).join(" ")} ${goal.category || ""}`);
      const evKw = tokenize(`${evTitle} ${evText}`);
      const overlap = [...goalKw].filter(w => evKw.has(w));
      const denom = Math.max(1, Math.min(goalKw.size, 12));
      const coverage = overlap.length / denom;
      let score = Math.min(100, Math.round(coverage * 100 + (overlap.length >= 2 ? 15 : 0)));
      if (overlap.length >= 2 || score >= 30) {
        score = Math.max(65, score);
        return { ai_status: "aprovada", ai_score: score, ai_reason: `Aderência confirmada (${overlap.length} termos-chave: ${overlap.slice(0, 6).join(", ")}).` };
      }
      score = Math.min(25, score);
      return { ai_status: "recusada", ai_score: score, ai_reason: `Baixa aderência semântica. Termos esperados: ${[...goalKw].slice(0, 6).join(", ")}.` };
    }

    function switchMetasGestaoTab(tab) {
      currentMetasGestaoTab = tab;
      document.querySelectorAll(".metas-subtab-btn").forEach(btn => {
        const active = btn.getAttribute("data-metas-tab") === tab;
        btn.style.background = active ? "#0078D4" : "#F8FAFC";
        btn.style.color = active ? "#FFFFFF" : "#334155";
        btn.style.borderColor = active ? "#0078D4" : "#CBD5E1";
        btn.style.fontWeight = active ? "700" : "600";
      });
      document.querySelectorAll(".metas-subpane").forEach(el => {
        el.style.display = (el.id === `metas-subpane-${tab}`) ? "block" : "none";
      });
      renderMetasGestaoPane();
    }

    function clearMetasGestaoFilters() {
      ["mg-filter-q", "mg-filter-year", "mg-filter-type", "mg-filter-status", "mg-filter-colab"].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = "";
      });
      renderMetasGestaoPane();
    }

    function getStatusBadgeMeta(st) {
      if (st === "concluida") return `<span class="sp-badge" style="background:#DCFCE7;color:#166534;">✅ Concluída</span>`;
      if (st === "em_risco")  return `<span class="sp-badge" style="background:#FEE2E2;color:#991B1B;">🚨 Em Risco</span>`;
      if (st === "atencao")   return `<span class="sp-badge" style="background:#FEF3C7;color:#92400E;">⚠️ Atenção</span>`;
      return `<span class="sp-badge" style="background:#DBEAFE;color:#1E40AF;">🔵 Em Andamento</span>`;
    }

    function renderMetasGestaoPane() {
      const state = loadMetasState();
      const isMgr = isMetasManager();
      const canWrite = isMgr;
      const ident = typeof resolveActiveIdentity === "function" ? resolveActiveIdentity() : { name: "Administrador", email: "cleber.goncalves@ibope.com" };

      const btnNew = document.getElementById("btn-meta-new");
      if (btnNew) btnNew.style.display = canWrite ? "inline-flex" : "none";
      const btnCalibTab = document.getElementById("btn-metas-tab-calibracao");
      if (btnCalibTab) btnCalibTab.style.display = isMgr ? "inline-block" : "none";
      if (!isMgr && currentMetasGestaoTab === "calibracao") {
        currentMetasGestaoTab = "metas";
        switchMetasGestaoTab("metas");
        return;
      }

      // Popular filtro de colaboradores (visível APENAS para Cleber Gonçalves e Luiz Lemos)
      const selColab = document.getElementById("mg-filter-colab");
      if (selColab) {
        selColab.style.display = isMgr ? "inline-block" : "none";
        if (isMgr) {
          const prev = selColab.value;
          const colabs = getMetasEligibleCollaborators();
          selColab.innerHTML = `<option value="">Colaborador: Todos</option>` + colabs.map(c => `<option value="${c.email}">${c.name}</option>`).join("");
          if (prev) selColab.value = prev;
        } else {
          selColab.value = "";
        }
      }

      if (currentMetasGestaoTab === "calibracao") {
        renderMetasCalibracaoTab(state, isMgr);
      } else if (currentMetasGestaoTab === "relatorio") {
        renderMetasWorkdayTab(state, isMgr, ident);
      }

      const q = (document.getElementById("mg-filter-q")?.value || "").toLowerCase().trim();
      const fYear = document.getElementById("mg-filter-year")?.value || "";
      const fType = document.getElementById("mg-filter-type")?.value || "";
      const fStatus = document.getElementById("mg-filter-status")?.value || "";
      const fColab = isMgr ? (document.getElementById("mg-filter-colab")?.value || "").toLowerCase() : "";

      const goalById = {};
      state.goals.forEach(g => { goalById[g.id] = g; });

      const filtered = state.assignments.filter(asg => {
        const g = goalById[asg.goal_id];
        if (!g) return false;
        if (!isMgr && !doesAssignmentBelongToUser(asg, ident)) return false;
        if (fYear && String(g.cycle_year) !== String(fYear)) return false;
        if (fType && g.goal_type !== fType) return false;
        if (fStatus && asg.status !== fStatus) return false;
        if (fColab && String(asg.username || "").toLowerCase() !== fColab) return false;
        if (q) {
          const hay = `${g.code} ${g.title} ${g.what_desc} ${g.category} ${asg.name} ${asg.username}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const total = filtered.length;
      const avg = total ? (filtered.reduce((acc, a) => acc + (Number(a.progress_pct) || 0), 0) / total).toFixed(1) : "0";
      const done = filtered.filter(a => a.status === "concluida" || Number(a.progress_pct) >= 100).length;
      const risk = filtered.filter(a => a.status === "em_risco").length;

      const elT = document.getElementById("mg-kpi-total");
      const elA = document.getElementById("mg-kpi-avg");
      const elD = document.getElementById("mg-kpi-done");
      const elR = document.getElementById("mg-kpi-risk");
      if (elT) elT.innerText = total;
      if (elA) elA.innerText = `${avg}%`;
      if (elD) elD.innerText = done;
      if (elR) elR.innerText = risk;

      const wrap = document.getElementById("mg-goals-container");
      if (!wrap) return;
      if (filtered.length === 0) {
        wrap.innerHTML = `<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px;padding:24px;text-align:center;color:#64748B;">Nenhuma meta encontrada para os filtros selecionados.</div>`;
        return;
      }

      wrap.innerHTML = filtered.map(asg => {
        const g = goalById[asg.goal_id];
        const pct = Math.min(100, Math.max(0, Number(asg.progress_pct) || 0));
        const barColor = asg.status === "concluida" ? "#16A34A" : (asg.status === "em_risco" ? "#DC2626" : (asg.status === "atencao" ? "#D97706" : "#0078D4"));
        const howHtml = (g.how_items || []).map((txt, idx) => {
          const checked = Array.isArray(asg.how_done) && asg.how_done[idx];
          return `<label style="display:flex;align-items:flex-start;gap:8px;font-size:12.5px;color:#334155;cursor:pointer;margin-bottom:4px;">
            <input type="checkbox" ${checked ? "checked" : ""} onchange="toggleMetaHowItem('${asg.id}',${idx},this.checked)" style="margin-top:2px;">
            <span style="${checked ? 'text-decoration:line-through;color:#64748B;' : ''}">${txt}</span>
          </label>`;
        }).join("");

        const evsHtml = (asg.evidences || []).map(ev => {
          const effStatus = ev.manager_override || ev.ai_status || "pendente";
          const evColor = effStatus === "aprovada" ? "#166534" : (effStatus === "recusada" ? "#991B1B" : "#92400E");
          const evBg = effStatus === "aprovada" ? "#DCFCE7" : (effStatus === "recusada" ? "#FEE2E2" : "#FEF3C7");
          return `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 10px;border:1px solid #E2E8F0;border-radius:6px;background:#F8FAFC;margin-top:6px;flex-wrap:wrap;">
            <div style="font-size:12px;">
              <b>📎 ${ev.title}</b> ${ev.url ? `<a href="${ev.url}" target="_blank" rel="noopener" style="color:#0078D4;margin-left:4px;">Abrir link ↗</a>` : ""}
              <div style="color:#64748B;font-size:11.5px;">${ev.ai_reason || ""} (Score: ${ev.ai_score || 0}%)</div>
            </div>
            <div style="display:flex;align-items:center;gap:6px;">
              <span style="background:${evBg};color:${evColor};padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">${effStatus.toUpperCase()}</span>
              ${isMgr ? `<button type="button" class="sp-btn-cmd" style="padding:2px 7px;font-size:11px;color:#15803D;" onclick="overrideMetaEvidence('${asg.id}','${ev.id}','aprovada')">✓</button>
              <button type="button" class="sp-btn-cmd" style="padding:2px 7px;font-size:11px;color:#DC2626;" onclick="overrideMetaEvidence('${asg.id}','${ev.id}','recusada')">✕</button>` : ""}
            </div>
          </div>`;
        }).join("");

        const fbsHtml = (asg.feedbacks || []).slice(0, 3).map(fb => `
          <div style="font-size:12px;color:#334155;background:#EFF6FF;border-left:3px solid #0078D4;padding:6px 10px;border-radius:4px;margin-top:6px;">
            <b>💬 ${fb.author}:</b> ${fb.message} <span style="color:#64748B;font-size:11px;">(${formatSPDate(fb.created_at)})</span>
          </div>
        `).join("");

        return `
          <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,0.05);">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:10px;">
              <div>
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
                  <span style="background:#0F172A;color:#FFFFFF;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;font-family:monospace;">${g.code}</span>
                  <span style="background:#F1F5F9;color:#334155;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;">${g.goal_type === "grupo" ? "👥 Grupo" : "👤 Individual"}</span>
                  <span style="background:#EFF6FF;color:#1D4ED8;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;">Peso ${g.weight}%</span>
                  <span style="background:#F8FAFC;color:#475569;padding:2px 8px;border-radius:4px;font-size:11px;">Ciclo ${g.cycle_year} | Prazo ${g.due_date || "-"}</span>
                  ${getStatusBadgeMeta(asg.status)}
                </div>
                <div style="font-size:15.5px;font-weight:700;color:#0F172A;">${g.title}</div>
                <div style="font-size:12.5px;color:#0369A1;font-weight:600;margin-top:2px;">👤 ${asg.name} (${asg.username})</div>
              </div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button type="button" class="sp-btn-cmd" style="padding:5px 10px;font-size:12px;" onclick="openMetaCheckinModal('${asg.id}')">📈 Check-in</button>
                <button type="button" class="sp-btn-cmd" style="padding:5px 10px;font-size:12px;" onclick="openMetaEvidenceModal('${asg.id}')">📎 Evidência</button>
                <button type="button" class="sp-btn-cmd" style="padding:5px 10px;font-size:12px;" onclick="openMetaFeedbackModal('${asg.id}')">💬 Feedback</button>
                ${canWrite ? `<button type="button" class="sp-btn-cmd" style="padding:5px 10px;font-size:12px;" onclick="openMetaFormModal('${g.id}')">✏️ Editar</button>
                <button type="button" class="sp-btn-cmd" style="padding:5px 10px;font-size:12px;color:#DC2626;" onclick="openMetaDeleteModal('${g.id}')">🗑️</button>` : ""}
              </div>
            </div>

            <div style="margin:10px 0;">
              <div style="display:flex;justify-content:space-between;font-size:12px;font-weight:700;color:#334155;margin-bottom:4px;">
                <span>Progresso da Meta</span><span>${pct}%</span>
              </div>
              <div style="height:9px;background:#E2E8F0;border-radius:999px;overflow:hidden;">
                <div style="height:100%;width:${pct}%;background:${barColor};transition:width 0.3s;"></div>
              </div>
            </div>

            <div style="font-size:12.5px;color:#334155;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:6px;padding:10px 12px;margin-bottom:10px;">
              <b>What (O quê):</b> ${g.what_desc}
              ${g.kpi_baseline ? `<div style="margin-top:4px;color:#475569;"><b>KPI Baseline:</b> ${g.kpi_baseline}</div>` : ""}
            </div>

            ${howHtml ? `<div style="margin-bottom:10px;"><div style="font-size:12px;font-weight:700;color:#0F172A;margin-bottom:4px;">How (Como / Entregas):</div>${howHtml}</div>` : ""}
            ${asg.last_update_summary ? `<div style="font-size:12px;color:#475569;margin-bottom:6px;"><b>Última atualização:</b> ${asg.last_update_summary}</div>` : ""}
            ${evsHtml ? `<div style="margin-top:8px;"><div style="font-size:12px;font-weight:700;color:#0F172A;">Evidências (${asg.evidences.length}):</div>${evsHtml}</div>` : ""}
            ${fbsHtml ? `<div style="margin-top:8px;">${fbsHtml}</div>` : ""}
          </div>
        `;
      }).join("");
    }

    function toggleMetaHowItem(asgId, idx, checked) {
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === asgId);
      if (!asg) return;
      if (!Array.isArray(asg.how_done)) asg.how_done = [];
      asg.how_done[idx] = Boolean(checked);
      saveMetasState(state);
      renderMetasGestaoPane();
    }

    function openMetaFormModal(goalId = "") {
      const state = loadMetasState();
      const g = goalId ? state.goals.find(x => x.id === goalId) : null;
      document.getElementById("mf-goal-id").value = g ? g.id : "";
      document.getElementById("modal-meta-form-title").innerText = g ? `✏️ Editar Meta (${g.code})` : "🎯 Nova Meta (Workday)";
      document.getElementById("mf-code").value = g ? g.code : `META-0${state.goals.length + 1}`;
      document.getElementById("mf-category").value = g ? (g.category || "KPIs & Qualidade") : "KPIs & Qualidade";
      document.getElementById("mf-title").value = g ? g.title : "";
      document.getElementById("mf-what").value = g ? g.what_desc : "";
      document.getElementById("mf-how").value = g ? (g.how_items || []).join("\n") : "";
      document.getElementById("mf-kpi").value = g ? (g.kpi_baseline || "") : "";
      document.getElementById("mf-weight").value = g ? (g.weight || 20) : 20;
      document.getElementById("mf-cycle").value = g ? String(g.cycle_year || 2026) : "2026";
      document.getElementById("mf-due").value = g ? (g.due_date || "2026-12-31") : "2026-12-31";

      const existingAssigned = new Set(g ? state.assignments.filter(a => a.goal_id === g.id).map(a => a.username.toLowerCase()) : []);
      const box = document.getElementById("mf-assignees-box");
      if (box) {
        box.innerHTML = getMetasEligibleCollaborators().map(c => `
          <label style="display:flex;align-items:center;gap:6px;font-size:12px;cursor:pointer;">
            <input type="checkbox" class="mf-assignee-chk" value="${c.email}" data-name="${c.name}" ${existingAssigned.has(c.email.toLowerCase()) ? "checked" : ""}>
            <span>${c.name}</span>
          </label>
        `).join("");
      }
      document.getElementById("modal-meta-form").style.display = "flex";
    }
    function closeMetaFormModal() { document.getElementById("modal-meta-form").style.display = "none"; }

    function saveMetaForm(ev) {
      ev.preventDefault();
      const chks = Array.from(document.querySelectorAll(".mf-assignee-chk:checked"));
      if (chks.length === 0) {
        showToast("Selecione pelo menos 1 colaborador para a meta.", "warning");
        return;
      }
      const state = loadMetasState();
      const goalId = document.getElementById("mf-goal-id").value || ("goal_" + Date.now());
      const howItems = document.getElementById("mf-how").value.split("\n").map(s => s.trim()).filter(Boolean);
      const goalObj = {
        id: goalId,
        code: document.getElementById("mf-code").value.trim(),
        category: document.getElementById("mf-category").value.trim() || "Operacional",
        title: document.getElementById("mf-title").value.trim(),
        what_desc: document.getElementById("mf-what").value.trim(),
        how_items: howItems,
        kpi_baseline: document.getElementById("mf-kpi").value.trim(),
        weight: parseFloat(document.getElementById("mf-weight").value) || 20,
        cycle_year: parseInt(document.getElementById("mf-cycle").value, 10) || 2026,
        due_date: document.getElementById("mf-due").value || "2026-12-31",
        goal_type: chks.length > 1 ? "grupo" : "individual",
        updated_at: new Date().toISOString()
      };

      const gIdx = state.goals.findIndex(x => x.id === goalId);
      if (gIdx >= 0) state.goals[gIdx] = { ...state.goals[gIdx], ...goalObj };
      else state.goals.unshift({ ...goalObj, created_at: new Date().toISOString() });

      const selectedEmails = new Set(chks.map(c => c.value.toLowerCase()));
      state.assignments = state.assignments.filter(a => a.goal_id !== goalId || selectedEmails.has(a.username.toLowerCase()));
      chks.forEach(c => {
        const em = c.value.toLowerCase();
        const exists = state.assignments.some(a => a.goal_id === goalId && a.username.toLowerCase() === em);
        if (!exists) {
          state.assignments.unshift({
            id: `asg_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
            goal_id: goalId, username: em, name: c.getAttribute("data-name") || em,
            status: "em_andamento", progress_pct: 0, how_done: howItems.map(() => false),
            last_update_summary: "Meta atribuída.", checkins: [], evidences: [], feedbacks: [], calibration: null
          });
        }
      });

      saveMetasState(state);
      closeMetaFormModal();
      renderMetasGestaoPane();
      showToast(`✅ Meta '${goalObj.code}' salva para ${chks.length} colaborador(es)!`, "success");
    }

    function openMetaCheckinModal(asgId) {
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === asgId);
      const g = asg && state.goals.find(x => x.id === asg.goal_id);
      if (!asg || !g) return;
      document.getElementById("mc-assign-id").value = asgId;
      document.getElementById("mc-meta-label").innerText = `${g.code} — ${asg.name}`;
      const now = new Date();
      document.getElementById("mc-month").value = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
      document.getElementById("mc-status").value = asg.status || "em_andamento";
      document.getElementById("mc-pct").value = asg.progress_pct || 0;
      document.getElementById("mc-pct-val").innerText = `${asg.progress_pct || 0}%`;
      document.getElementById("mc-summary").value = "";
      document.getElementById("modal-meta-checkin").style.display = "flex";
    }
    function closeMetaCheckinModal() { document.getElementById("modal-meta-checkin").style.display = "none"; }

    function saveMetaCheckin(ev) {
      ev.preventDefault();
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === document.getElementById("mc-assign-id").value);
      if (!asg) return;
      const pct = Number(document.getElementById("mc-pct").value) || 0;
      const st = document.getElementById("mc-status").value;
      const summary = document.getElementById("mc-summary").value.trim();
      const month_ref = document.getElementById("mc-month").value;
      asg.progress_pct = pct;
      asg.status = pct >= 100 ? "concluida" : st;
      asg.last_update_summary = `[${month_ref}] ${summary}`;
      asg.checkins = asg.checkins || [];
      asg.checkins.unshift({ month_ref, status: asg.status, progress_pct: pct, summary, created_at: new Date().toISOString() });
      saveMetasState(state);
      closeMetaCheckinModal();
      renderMetasGestaoPane();
      showToast("✅ Check-in mensal registrado com sucesso!", "success");
    }

    function openMetaEvidenceModal(asgId) {
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === asgId);
      const g = asg && state.goals.find(x => x.id === asg.goal_id);
      if (!asg || !g) return;
      document.getElementById("me-assign-id").value = asgId;
      document.getElementById("me-meta-label").innerText = `${g.code} — ${asg.name}`;
      document.getElementById("me-title").value = "";
      document.getElementById("me-url").value = "";
      document.getElementById("me-text").value = "";
      document.getElementById("modal-meta-evidence").style.display = "flex";
    }
    function closeMetaEvidenceModal() { document.getElementById("modal-meta-evidence").style.display = "none"; }

    function saveMetaEvidence(ev) {
      ev.preventDefault();
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === document.getElementById("me-assign-id").value);
      const g = asg && state.goals.find(x => x.id === asg.goal_id);
      if (!asg || !g) return;
      const title = document.getElementById("me-title").value.trim();
      const url = document.getElementById("me-url").value.trim();
      const text = document.getElementById("me-text").value.trim();
      const evalRes = evaluateEvidenceSemanticJS(g, title, text);
      asg.evidences = asg.evidences || [];
      asg.evidences.unshift({
        id: "ev_" + Date.now(), title, url, text,
        ai_status: evalRes.ai_status, ai_score: evalRes.ai_score, ai_reason: evalRes.ai_reason,
        manager_override: "", created_at: new Date().toISOString()
      });
      saveMetasState(state);
      closeMetaEvidenceModal();
      renderMetasGestaoPane();
      showToast(`🤖 Evidência registrada (${evalRes.ai_status.toUpperCase()} — ${evalRes.ai_score}%)!`, evalRes.ai_status === "aprovada" ? "success" : "warning");
    }

    function overrideMetaEvidence(asgId, evId, decision) {
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === asgId);
      const evObj = asg && (asg.evidences || []).find(e => e.id === evId);
      if (!evObj) return;
      evObj.manager_override = decision;
      saveMetasState(state);
      renderMetasGestaoPane();
      showToast(`✅ Evidência marcada como ${decision.toUpperCase()} pela gestão.`, "success");
    }

    function openMetaFeedbackModal(asgId) {
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === asgId);
      const g = asg && state.goals.find(x => x.id === asg.goal_id);
      if (!asg || !g) return;
      document.getElementById("mfb-assign-id").value = asgId;
      document.getElementById("mfb-meta-label").innerText = `${g.code} — ${asg.name}`;
      document.getElementById("mfb-msg").value = "";
      document.getElementById("modal-meta-feedback").style.display = "flex";
    }
    function closeMetaFeedbackModal() { document.getElementById("modal-meta-feedback").style.display = "none"; }

    function saveMetaFeedback(ev) {
      ev.preventDefault();
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === document.getElementById("mfb-assign-id").value);
      if (!asg) return;
      const ident = typeof resolveActiveIdentity === "function" ? resolveActiveIdentity() : { name: "Gestão" };
      asg.feedbacks = asg.feedbacks || [];
      asg.feedbacks.unshift({ author: ident.name || "Gestão", message: document.getElementById("mfb-msg").value.trim(), created_at: new Date().toISOString() });
      saveMetasState(state);
      closeMetaFeedbackModal();
      renderMetasGestaoPane();
      showToast("💬 Feedback registrado!", "success");
    }

    function openMetaDeleteModal(goalId) {
      const state = loadMetasState();
      const g = state.goals.find(x => x.id === goalId);
      if (!g) return;
      document.getElementById("mdel-goal-id").value = goalId;
      document.getElementById("mdel-goal-msg").innerText = `Deseja excluir definitivamente a meta "${g.code} — ${g.title}" e todas as suas atribuições/check-ins?`;
      document.getElementById("modal-meta-delete").style.display = "flex";
    }
    function closeMetaDeleteModal() { document.getElementById("modal-meta-delete").style.display = "none"; }
    function confirmDeleteMeta() {
      const gid = document.getElementById("mdel-goal-id").value;
      const state = loadMetasState();
      state.goals = state.goals.filter(g => g.id !== gid);
      state.assignments = state.assignments.filter(a => a.goal_id !== gid);
      saveMetasState(state);
      closeMetaDeleteModal();
      renderMetasGestaoPane();
      showToast("🗑️ Meta excluída.", "info");
    }

    function calcWeightedFinalScore(assignments, goalById) {
      let wSum = 0, sSum = 0, simpleSum = 0, count = 0;
      assignments.forEach(a => {
        if (a.calibration && a.calibration.score) {
          const sc = Number(a.calibration.score);
          const w = Number((goalById[a.goal_id] || {}).weight || 0);
          if (w > 0) { wSum += w; sSum += sc * w; }
          simpleSum += sc; count++;
        }
      });
      if (count === 0) return null;
      return wSum > 0 ? Number((sSum / wSum).toFixed(2)) : Number((simpleSum / count).toFixed(2));
    }

    function renderMetasCalibracaoTab(state, isOwner) {
      const guard = document.getElementById("mg-calib-guard");
      const content = document.getElementById("mg-calib-content");
      if (!isOwner) {
        if (guard) guard.style.display = "block";
        if (content) content.style.display = "none";
        return;
      }
      if (guard) guard.style.display = "none";
      if (content) content.style.display = "block";

      const goalById = {};
      state.goals.forEach(g => { goalById[g.id] = g; });

      // 1. Comparativo Metas em Grupo
      const groupGoals = state.goals.filter(g => g.goal_type === "grupo");
      const grpWrap = document.getElementById("mg-calib-group-wrap");
      if (grpWrap) {
        grpWrap.innerHTML = groupGoals.length === 0
          ? `<div style="color:#64748B;font-size:13px;">Nenhuma meta em grupo cadastrada.</div>`
          : groupGoals.map(g => {
              const rows = state.assignments.filter(a => a.goal_id === g.id);
              return `<div style="margin-bottom:14px;">
                <div style="font-weight:700;color:#0F172A;margin-bottom:6px;">${g.code} — ${g.title} (Peso ${g.weight}%)</div>
                <table class="sp-list-table">
                  <thead><tr><th>Colaborador</th><th class="td-center">Avanço</th><th class="td-center">Evidências Aprovadas</th><th class="td-center">Nota (1–5)</th><th>Diferencial Individual</th></tr></thead>
                  <tbody>${rows.map(a => {
                    const appr = (a.evidences || []).filter(e => (e.manager_override || e.ai_status) === "aprovada").length;
                    const sc = a.calibration ? a.calibration.score : "-";
                    const diff = a.calibration ? (a.calibration.note || "-") : "-";
                    return `<tr><td><b>${a.name}</b></td><td class="td-center">${a.progress_pct}%</td><td class="td-center">${appr}</td><td class="td-center"><b>${sc}</b></td><td>${diff}</td></tr>`;
                  }).join("")}</tbody>
                </table>
              </div>`;
            }).join("");
      }

      // 2. Painel Individual
      const byUser = {};
      state.assignments.forEach(a => {
        if (!byUser[a.username]) byUser[a.username] = { name: a.name, items: [] };
        byUser[a.username].items.push(a);
      });
      const indWrap = document.getElementById("mg-calib-individual-wrap");
      if (indWrap) {
        indWrap.innerHTML = Object.keys(byUser).map(em => {
          const u = byUser[em];
          const finalSc = calcWeightedFinalScore(u.items, goalById);
          return `<div style="border:1px solid #E2E8F0;border-radius:8px;padding:12px;margin-bottom:12px;background:#F8FAFC;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <b>👤 ${u.name} (${em})</b>
              <span style="background:#0F172A;color:#FFFFFF;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;">Nota Final Ponderada: ${finalSc !== null ? finalSc : "Pendente"}</span>
            </div>
            ${u.items.map(a => {
              const g = goalById[a.goal_id] || {};
              const curSc = a.calibration ? a.calibration.score : "";
              const curNote = a.calibration ? (a.calibration.note || "") : "";
              return `<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:#FFFFFF;padding:8px;border:1px solid #E2E8F0;border-radius:6px;margin-top:6px;">
                <div style="flex:1;min-width:200px;font-size:12.5px;"><b>${g.code || ""}</b> ${g.title || ""} <span style="color:#64748B;">(Peso ${g.weight || 0}% | ${a.progress_pct}%)</span></div>
                <input type="number" id="cal-sc-${a.id}" min="1" max="5" step="0.5" value="${curSc}" placeholder="1.0-5.0" style="width:82px;padding:5px;border:1px solid #CBD5E1;border-radius:4px;">
                <input type="text" id="cal-nt-${a.id}" value="${curNote.replace(/"/g,'&quot;')}" placeholder="Diferencial / Justificativa" style="flex:1;min-width:180px;padding:5px 8px;border:1px solid #CBD5E1;border-radius:4px;">
                <button type="button" class="sp-btn-cmd" style="background:#0078D4;color:#FFFFFF;border-color:#0078D4;" onclick="saveMetaCalibration('${a.id}')">💾 Salvar</button>
              </div>`;
            }).join("")}
          </div>`;
        }).join("");
      }
    }

    function saveMetaCalibration(asgId) {
      const state = loadMetasState();
      const asg = state.assignments.find(a => a.id === asgId);
      if (!asg) return;
      const sc = parseFloat(document.getElementById(`cal-sc-${asgId}`)?.value);
      const note = (document.getElementById(`cal-nt-${asgId}`)?.value || "").trim();
      if (isNaN(sc) || sc < 1 || sc > 5) {
        showToast("Informe uma nota válida entre 1.0 e 5.0.", "warning");
        return;
      }
      asg.calibration = { score: sc, note, updated_at: new Date().toISOString() };
      saveMetasState(state);
      renderMetasGestaoPane();
      showToast(`✅ Calibração (${sc}) salva e Nota Final recalculada!`, "success");
    }

    function renderMetasWorkdayTab(state, isMgr, ident) {
      const goalById = {};
      state.goals.forEach(g => { goalById[g.id] = g; });
      const wrap = document.getElementById("mg-workday-report-wrap");
      if (!wrap) return;
      const visibleAssignments = isMgr ? state.assignments : state.assignments.filter(a => doesAssignmentBelongToUser(a, ident));
      const byUser = {};
      visibleAssignments.forEach(a => {
        if (!byUser[a.username]) byUser[a.username] = { name: a.name, items: [] };
        byUser[a.username].items.push(a);
      });
      if (Object.keys(byUser).length === 0) {
        wrap.innerHTML = `<div style="color:#64748B;font-size:13px;padding:12px;">Nenhuma meta atribuída ao seu usuário neste ciclo.</div>`;
        return;
      }
      wrap.innerHTML = Object.keys(byUser).map(em => {
        const u = byUser[em];
        const avg = (u.items.reduce((s, a) => s + (Number(a.progress_pct) || 0), 0) / Math.max(1, u.items.length)).toFixed(1);
        const finalSc = isMgr ? calcWeightedFinalScore(u.items, goalById) : null;
        return `<div style="border:1px solid #E2E8F0;border-radius:8px;padding:12px;margin-bottom:12px;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <b>👤 ${u.name} (${em})</b>
            <span style="font-size:12.5px;font-weight:700;color:#0F766E;">Progresso Médio: ${avg}% ${finalSc !== null ? `| Nota Calibrada: ${finalSc}` : ""}</span>
          </div>
          ${u.items.map(a => {
            const g = goalById[a.goal_id] || {};
            const appr = (a.evidences || []).filter(e => (e.manager_override || e.ai_status) === "aprovada").length;
            const pend = (a.evidences || []).length - appr;
            const execSummary = `${u.name} atingiu ${a.progress_pct}% na meta '${g.title || ""}'. Último registro: ${a.last_update_summary || "-"} Evidências validadas: ${appr} (pendentes/recusadas: ${pend}).`;
            return `<div style="font-size:12.5px;color:#334155;background:#F8FAFC;padding:8px 10px;border-radius:6px;margin-top:6px;">
              <b>${g.code || ""}</b> (Peso ${g.weight || 0}%): ${execSummary}
            </div>`;
          }).join("")}
        </div>`;
      }).join("");
    }

    function exportMetasWorkdayCSV() {
      const state = loadMetasState();
      const isMgr = isMetasManager();
      const ident = typeof resolveActiveIdentity === "function" ? resolveActiveIdentity() : { name: "", email: "" };
      const visibleAssignments = isMgr ? state.assignments : state.assignments.filter(a => doesAssignmentBelongToUser(a, ident));
      const goalById = {};
      state.goals.forEach(g => { goalById[g.id] = g; });
      const headers = ["Colaborador", "E-mail", "Ciclo", "Código", "Meta", "Tipo", "Peso (%)", "Previsão", "Progresso (%)", "Status", "Evidências Validadas", "Resumo Executivo (Workday)"];
      if (isMgr) headers.push("Nota Meta (1-5)");
      const rows = [headers];
      visibleAssignments.forEach(a => {
        const g = goalById[a.goal_id] || {};
        const appr = (a.evidences || []).filter(e => (e.manager_override || e.ai_status) === "aprovada").length;
        const pend = (a.evidences || []).length - appr;
        const execSummary = `${a.name} atingiu ${a.progress_pct}% na meta '${g.title || ""}'. Último registro: ${a.last_update_summary || "-"} Evidências validadas: ${appr} (pendentes/recusadas: ${pend}).`;
        const row = [a.name, a.username, g.cycle_year || "", g.code || "", g.title || "", g.goal_type || "", g.weight || 0, g.due_date || "", a.progress_pct || 0, a.status || "", appr, execSummary];
        if (isMgr) row.push(a.calibration ? a.calibration.score : "");
        rows.push(row);
      });
      const csv = "\uFEFF" + rows.map(r => r.map(v => '"' + String(v ?? "").replace(/"/g, '""') + '"').join(";")).join("\r\n");
      triggerBlobDownload(new Blob([csv], { type: "text/csv;charset=utf-8;" }), `Relatorio_Metas_Workday_${new Date().getFullYear()}.csv`);
      showToast("📥 Relatório Workday exportado em CSV/Excel!", "success");
    }

    function printMetasWorkdayReport() {
      switchMetasGestaoTab("relatorio");
      setTimeout(() => { window.print(); }, 250);
    }

    // Expor no window
    window.initSobreavisoGenPane = initSobreavisoGenPane;
    window.runSobreavisoPreview = runSobreavisoPreview;
    window.downloadSobreavisoRH = downloadSobreavisoRH;
    window.downloadSingleSobreavisoXlsx = downloadSingleSobreavisoXlsx;
    window.importSobreavisoEscalaXlsx = importSobreavisoEscalaXlsx;
    window.exportSobreavisoCSV = exportSobreavisoCSV;
    window.copySobreavisoSummary = copySobreavisoSummary;
    window.openAddSaDayModal = openAddSaDayModal;
    window.closeAddSaDayModal = closeAddSaDayModal;
    window.saveAddSaDay = saveAddSaDay;
    window.removeSaManualDay = removeSaManualDay;
    window.updateSaHeValue = updateSaHeValue;
    window.renderMetasGestaoPane = renderMetasGestaoPane;
    window.switchMetasGestaoTab = switchMetasGestaoTab;
    window.clearMetasGestaoFilters = clearMetasGestaoFilters;
    window.toggleMetaHowItem = toggleMetaHowItem;
    window.openMetaFormModal = openMetaFormModal;
    window.closeMetaFormModal = closeMetaFormModal;
    window.saveMetaForm = saveMetaForm;
    window.openMetaCheckinModal = openMetaCheckinModal;
    window.closeMetaCheckinModal = closeMetaCheckinModal;
    window.saveMetaCheckin = saveMetaCheckin;
    window.openMetaEvidenceModal = openMetaEvidenceModal;
    window.closeMetaEvidenceModal = closeMetaEvidenceModal;
    window.saveMetaEvidence = saveMetaEvidence;
    window.overrideMetaEvidence = overrideMetaEvidence;
    window.openMetaFeedbackModal = openMetaFeedbackModal;
    window.closeMetaFeedbackModal = closeMetaFeedbackModal;
    window.saveMetaFeedback = saveMetaFeedback;
    window.openMetaDeleteModal = openMetaDeleteModal;
    window.closeMetaDeleteModal = closeMetaDeleteModal;
    window.confirmDeleteMeta = confirmDeleteMeta;
    window.saveMetaCalibration = saveMetaCalibration;
    window.exportMetasWorkdayCSV = exportMetasWorkdayCSV;
    window.printMetasWorkdayReport = printMetasWorkdayReport;
"""
