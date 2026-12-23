/**
 * GOOGLE APPS SCRIPT - PORTAL WEB & SINCRONIZAÇÃO EM PARALELO
 * Lista Oficial: 'Suporte Captação - Programação de eventos - Streaming'
 * 
 * Funcionalidades:
 * 1. doGet:
 *    - Se acessado pelo navegador (URL padrão): Renderiza um Portal Web interativo,
 *      moderno, responsivo com busca instantânea, filtros por canal, data e status.
 *    - Se chamado com '?format=json' ou '?api=1': Retorna JSON puro para integrações Python.
 * 2. doPost:
 *    - Recebe novos eventos enviados pelo Monitor de Esportes em tempo real e insere com desduplicação.
 */

function formatarDataBR(val, ss) {
  if (!val) return "";
  if (val instanceof Date) {
    return Utilities.formatDate(val, ss ? ss.getSpreadsheetTimeZone() : "America/Sao_Paulo", "dd/MM/yyyy");
  }
  const s = String(val).trim();
  if (s.includes("T")) {
    const dOnly = s.split("T")[0];
    const p = dOnly.split("-");
    if (p.length === 3) return p[2] + "/" + p[1] + "/" + p[0];
  }
  return s;
}

/**
 * MENU SUPERIOR NO GOOGLE SHEETS
 * Aparece automaticamente ao abrir a planilha
 */
function onOpen() {
  try {
    SpreadsheetApp.getUi()
      .createMenu("⚡ Suporte Captação")
      .addItem("🎨 Formatar Toda a Planilha (890+ Linhas)", "formatarTodaPlanilha")
      .addItem("🛡️ Ativar Formatação Condicional Automática", "configurarFormatacaoCondicional")
      .addSeparator()
      .addItem("📢 Enviar Agenda de Transmissões para o Google Chat", "menuEnviarAgendaGoogleChat")
      .addItem("⏰ Configurar Disparo Diário Automático (09:00)", "configurarDisparoDiarioAgenda")
      .addSeparator()
      .addItem("☁️ Sincronizar Permissões Reais no Google Drive", "sincronizarPermissoesGoogleDrive")
      .addToUi();
  } catch (e) {
    // Modo headless / sem UI
  }
}

/**
 * FORMATA 100% DA PLANILHA EM ALTA PERFORMANCE (OPERAÇÕES MATRICIAIS)
 * Aplica badges de cores idênticos ao SharePoint em todas as linhas existentes
 */
function formatarTodaPlanilha() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Programação de eventos - Stream") || ss.getActiveSheet();
  const lastRow = sheet.getLastRow();
  if (lastRow < 2) return 0;

  const numRows = lastRow - 1;
  const numCols = 11;
  const range = sheet.getRange(2, 1, numRows, numCols);
  const values = range.getValues();

  const backgrounds = [];
  const fontColors = [];
  const fontWeights = [];
  const alignments = [];

  for (let i = 0; i < numRows; i++) {
    const rowVal = values[i];
    const rBg = [];
    const rFont = [];
    const rWeight = [];
    const rAlign = [];

    const canalStr = String(rowVal[7] || "").toLowerCase().trim();
    const pvidStr = String(rowVal[8] || "").trim();
    const statusStr = String(rowVal[9] || "").toLowerCase().trim();
    const progStr = String(rowVal[10] || "").toLowerCase().trim();

    // Cor de fundo suave padrão da linha (Warm Beige como no SharePoint)
    const baseBg = "#FFFBEB";
    const baseText = "#0F172A";

    for (let j = 0; j < numCols; j++) {
      let cellBg = baseBg;
      let cellFont = baseText;
      let cellWeight = "normal";
      let cellAlign = "center";

      if (j === 0) { // Anexos
        cellAlign = "center";
      } else if (j === 1) { // Mês
        cellAlign = "center";
      } else if (j === 2) { // Data
        cellAlign = "center";
      } else if (j === 3) { // Horário
        cellAlign = "center";
      } else if (j === 4) { // Campeonato
        cellAlign = "left";
      } else if (j === 5) { // Partida (Verde escuro negrito)
        cellAlign = "left";
        cellFont = "#166534";
        cellWeight = "bold";
      } else if (j === 6) { // Responsavel gravação
        cellAlign = "left";
      } else if (j === 7) { // Canal de Transmissão (Badge oficial)
        cellAlign = "center";
        cellWeight = "bold";
        if (canalStr.includes("cazé") || canalStr.includes("caze")) {
          cellBg = "#DCFCE7"; cellFont = "#166534";
        } else if (canalStr.includes("prime") || canalStr.includes("amazon")) {
          cellBg = "#00509E"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("netflix")) {
          cellBg = "#7F4F24"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("tnt") || canalStr.includes("max") || canalStr.includes("hbo")) {
          cellBg = "#6B21A8"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("dazn")) {
          cellBg = "#0F172A"; cellFont = "#F8FAFC";
        } else if (canalStr.includes("record")) {
          cellBg = "#1E40AF"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("sport") || canalStr.includes("premiere")) {
          cellBg = "#1E3A8A"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("disney")) {
          cellBg = "#1E293B"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("paramount")) {
          cellBg = "#0284C7"; cellFont = "#FFFFFF";
        } else if (canalStr.includes("globo") || canalStr.includes("ge")) {
          cellBg = "#E11D48"; cellFont = "#FFFFFF";
        } else if (canalStr && canalStr !== "nenhuma") {
          cellBg = "#334155"; cellFont = "#FFFFFF";
        }
      } else if (j === 8) { // PVID TV BOX (Badge Verde Petróleo)
        cellAlign = "center";
        if (pvidStr) {
          cellBg = "#0D5C75"; cellFont = "#FFFFFF"; cellWeight = "bold";
        }
      } else if (j === 9) { // Status de Entrega
        cellAlign = "center";
        cellWeight = "bold";
        if (statusStr.includes("exibido") && !statusStr.includes("não") && !statusStr.includes("nao")) {
          cellBg = "#DCFCE7"; cellFont = "#166534";
        } else if (statusStr.includes("não") || statusStr.includes("nao") || statusStr.includes("cancel")) {
          cellBg = "#FEE2E2"; cellFont = "#991B1B";
        } else {
          cellBg = "#FEF3C7"; cellFont = "#92400E"; // Pendente
        }
      } else if (j === 10) { // Programado
        cellAlign = "center";
        cellWeight = "bold";
        if (progStr.includes("sim")) {
          cellBg = "#DCFCE7"; cellFont = "#166534";
        } else {
          cellBg = "#F1F5F9"; cellFont = "#475569";
        }
      }

      rBg.push(cellBg);
      rFont.push(cellFont);
      rWeight.push(cellWeight);
      rAlign.push(cellAlign);
    }

    backgrounds.push(rBg);
    fontColors.push(rFont);
    fontWeights.push(rWeight);
    alignments.push(rAlign);
  }

  // Aplica as formatações em lote único ultrarrápido
  range.setBackgrounds(backgrounds);
  range.setFontColors(fontColors);
  range.setFontWeights(fontWeights);
  range.setHorizontalAlignments(alignments);
  range.setVerticalAlignment("middle");
  range.setFontFamily("Segoe UI");
  range.setFontSize(10);
  range.setBorder(true, true, true, true, true, true, "#E2E8F0", SpreadsheetApp.BorderStyle.SOLID);

  // Altura padronizada de 24px em todas as linhas de dados
  sheet.setRowHeights(2, numRows, 24);

  // Cabeçalho Oficial
  const headRange = sheet.getRange(1, 1, 1, 11);
  headRange.setBackground("#F8FAFC");
  headRange.setFontColor("#1E293B");
  headRange.setFontWeight("bold");
  headRange.setFontFamily("Segoe UI");
  headRange.setFontSize(10);
  headRange.setVerticalAlignment("middle");
  headRange.setBorder(true, true, true, true, true, true, "#CBD5E1", SpreadsheetApp.BorderStyle.SOLID);
  sheet.setRowHeight(1, 28);
  sheet.setFrozenRows(1);

  return numRows;
}

/**
 * FORMATAÇÃO CONDICIONAL AUTOMÁTICA NATIVA
 * Garante que qualquer linha nova adicionada no futuro seja colorida automaticamente!
 */
function configurarFormatacaoCondicional() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Programação de eventos - Stream") || ss.getActiveSheet();
  sheet.clearConditionalFormatRules();

  const rules = [];
  const canalRange = sheet.getRange("H2:H5000");
  const pvidRange = sheet.getRange("I2:I5000");
  const statusRange = sheet.getRange("J2:J5000");
  const progRange = sheet.getRange("K2:K5000");

  // Regras de Canais
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Cazé").setBackground("#DCFCE7").setFontColor("#166534").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Prime").setBackground("#00509E").setFontColor("#FFFFFF").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Netflix").setBackground("#7F4F24").setFontColor("#FFFFFF").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("TNT").setBackground("#6B21A8").setFontColor("#FFFFFF").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Max").setBackground("#6B21A8").setFontColor("#FFFFFF").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("dazn").setBackground("#0F172A").setFontColor("#F8FAFC").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Record").setBackground("#1E40AF").setFontColor("#FFFFFF").setBold(true).setRanges([canalRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Sport").setBackground("#1E3A8A").setFontColor("#FFFFFF").setBold(true).setRanges([canalRange]).build());

  // Regra de PVID (Qualquer texto não vazio)
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenCellNotEmpty().setBackground("#0D5C75").setFontColor("#FFFFFF").setBold(true).setRanges([pvidRange]).build());

  // Regras de Status
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Exibido").setBackground("#DCFCE7").setFontColor("#166534").setBold(true).setRanges([statusRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Não").setBackground("#FEE2E2").setFontColor("#991B1B").setBold(true).setRanges([statusRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("Pendente").setBackground("#FEF3C7").setFontColor("#92400E").setBold(true).setRanges([statusRange]).build());

  // Regras de Programado
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("SIM").setBackground("#DCFCE7").setFontColor("#166534").setBold(true).setRanges([progRange]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextContains("NÃO").setBackground("#F1F5F9").setFontColor("#475569").setBold(true).setRanges([progRange]).build());

  sheet.setConditionalFormatRules(rules);
}

const REDMINE_HEADERS_47 = [
  "Indicadores de Prazos e Etapa", "Praca", "Veiculo", "Redmine", "DataInicio", "DataFim",
  "LiderHoraAlocacao", "TituloTarefa", "RedmineStatus", "AreaRequisitante", "DataPrevisao",
  "TecnicoResponsavel", "Autor", "EnvioEquipamento", "Atualizacao", "TarefaReaberta",
  "DataEncerramento", "HorasUteis", "TarefasRelacionadas", "Projeto", "HorasSegundaFase",
  "Logo", "TempoLider", "TempoTotalTratativa", "DiasCorridos", "FinaisSemana", "DiasUteis",
  "HorasPrimeiraFase", "Prazo24h", "Trigger", "MesReferencia", "AnoReferencia",
  "ViolacaoSLA48h", "StatusPrazo48h", "PrazoSLA24h", "UltimaInteracaoTecnico",
  "DataEntradaPendente", "StatusPrazoPendente", "ViolacaoSLAPendente", "DataSaidaPendente",
  "TempoPendente", "Match", "AtualizacaoDataAuxiliar", "Modificado", "Criado",
  "Criado por", "Modificado por"
];

function getOrCreateRedmineSheet(ss) {
  let sheetRed = ss.getSheetByName("Redmine");
  if (!sheetRed) {
    sheetRed = ss.insertSheet("Redmine");
    sheetRed.appendRow(REDMINE_HEADERS_47);
    sheetRed.getRange(1, 1, 1, REDMINE_HEADERS_47.length)
      .setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
    sheetRed.setFrozenRows(1);
  }
  return sheetRed;
}

const PERMISSIONS_HEADERS = ["id", "name", "type", "email", "sp_role", "google_role", "scope", "cargo", "scope_map_json", "updated_at"];
const ACCESS_REQ_HEADERS = ["id", "requesterName", "requesterEmail", "requesterCurrentRole", "scopeId", "scopeLabel", "requestedLevel", "reason", "status", "createdAt", "reviewedBy", "reviewedAt"];
const SITE_CONFIG_HEADERS = ["key", "config_json", "updated_at", "updated_by"];
const DRIVE_UPLOADS_HEADERS = ["id", "driveName", "folderPath", "fileName", "extension", "size", "url", "uploadedBy", "uploadedAt"];
const GENERIC_LISTS_HEADERS = ["listName", "itemId", "itemJson", "updatedBy", "updatedAt", "deleted"];
const AUDIT_LOG_HEADERS = ["id", "timestamp", "actor", "actorEmail", "action", "target", "details"];
const RECYCLE_BIN_HEADERS = ["id", "sourceType", "sourceName", "itemId", "itemName", "itemJson", "deletedBy", "deletedAt", "restored"];

function getOrCreateSheetWithHeaders_(ss, sheetName, headers) {
  let sheet = ss.getSheetByName(sheetName);
  if (!sheet) {
    sheet = ss.insertSheet(sheetName);
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
    sheet.getRange(1, 1, 1, headers.length).setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function logPortalAudit_(ss, actor, actorEmail, action, target, details) {
  try {
    const sh = getOrCreateSheetWithHeaders_(ss, "Auditoria_Portal", AUDIT_LOG_HEADERS);
    sh.appendRow([
      "aud_" + Date.now() + "_" + Math.floor(Math.random() * 1000),
      new Date().toISOString(),
      String(actor || "Sistema"),
      String(actorEmail || "-"),
      String(action || ""),
      String(target || ""),
      String(details || "")
    ]);
  } catch (e) {}
}

function handleCreateDriveFolder_(data, ss) {
  const folderName = String(data.folderName || "").trim();
  const driveName = String(data.driveName || "Documentos").trim();
  const folderPath = String(data.folderPath || "").trim();
  const createdBy = String(data.createdBy || "Equipe Captação").trim();
  if (!folderName) return { status: "error", message: "Nome da pasta obrigatório." };

  const cfg = loadPortalFlowConfig(ss);
  const rootFolderId = extractDriveId_(cfg.sheetsFolderId || DEFAULT_DRIVE_SHEETS_FOLDER_ID);
  let targetFolder = getOrCreateSubfolder_(DriveApp.getFolderById(rootFolderId), driveName);
  if (folderPath) {
    folderPath.split("/").forEach(seg => { if (seg && seg.trim()) targetFolder = getOrCreateSubfolder_(targetFolder, seg.trim()); });
  }
  const newFolder = getOrCreateSubfolder_(targetFolder, folderName);
  const nowIso = new Date().toISOString();
  const sheetUp = getOrCreateDriveUploadsSheet(ss);
  sheetUp.appendRow([newFolder.getId(), driveName, folderPath, folderName, "folder", 0, newFolder.getUrl(), createdBy, nowIso]);
  logPortalAudit_(ss, createdBy, data.actorEmail || "-", "create_folder", driveName + (folderPath ? "/" + folderPath : ""), folderName);
  return { status: "success", folderId: newFolder.getId(), url: newFolder.getUrl(), folderName: folderName };
}

function handleRenameDriveItem_(data, ss) {
  const itemId = String(data.itemId || "").trim();
  const oldName = String(data.oldName || "").trim();
  const newName = String(data.newName || "").trim();
  const driveName = String(data.driveName || "").trim();
  const actor = String(data.updatedBy || "Equipe Captação").trim();
  if (!newName) return { status: "error", message: "Novo nome obrigatório." };

  let driveRenamed = false;
  if (itemId && itemId.length >= 15 && !itemId.startsWith("up_") && !itemId.startsWith("fld_")) {
    try {
      DriveApp.getFileById(itemId).setName(newName);
      driveRenamed = true;
    } catch (e1) {
      try {
        DriveApp.getFolderById(itemId).setName(newName);
        driveRenamed = true;
      } catch (e2) {}
    }
  }
  const sheetUp = getOrCreateDriveUploadsSheet(ss);
  const lr = sheetUp.getLastRow();
  if (lr > 1) {
    const vals = sheetUp.getRange(2, 1, lr - 1, 4).getValues();
    for (let r = 0; r < vals.length; r++) {
      if ((itemId && String(vals[r][0]) === itemId) || (oldName && String(vals[r][3]).toLowerCase() === oldName.toLowerCase() && String(vals[r][1]) === driveName)) {
        sheetUp.getRange(r + 2, 4).setValue(newName);
        break;
      }
    }
  }
  logPortalAudit_(ss, actor, data.actorEmail || "-", "rename_item", driveName || "Biblioteca", `${oldName} -> ${newName}`);
  return { status: "success", itemId: itemId, oldName: oldName, newName: newName, driveRenamed: driveRenamed };
}

function handleUploadListAttachment_(data, ss) {
  const listName = String(data.listName || "Lista").trim();
  const itemId = String(data.itemId || "").trim();
  const fileName = String(data.fileName || "anexo").trim();
  const mimeType = String(data.mimeType || "application/octet-stream").trim();
  const base64Data = String(data.base64Data || "").trim();
  const uploadedBy = String(data.uploadedBy || "Equipe Captação").trim();
  if (!base64Data) return { status: "error", message: "Conteúdo base64 ausente." };

  const cfg = loadPortalFlowConfig(ss);
  const rootFolderId = extractDriveId_(cfg.sheetsFolderId || DEFAULT_DRIVE_SHEETS_FOLDER_ID);
  const attachRoot = getOrCreateSubfolder_(DriveApp.getFolderById(rootFolderId), "Anexos_Listas");
  const listFolder = getOrCreateSubfolder_(attachRoot, listName);
  const bytes = Utilities.base64Decode(base64Data);
  const file = listFolder.createFile(Utilities.newBlob(bytes, mimeType, fileName));
  logPortalAudit_(ss, uploadedBy, data.actorEmail || "-", "upload_attachment", `${listName} #${itemId}`, fileName);
  return { status: "success", fileId: file.getId(), url: file.getUrl(), fileName: fileName, size: bytes.length };
}

function getOrCreateDriveUploadsSheet(ss) {
  let sheet = ss.getSheetByName("Drive_Uploads");
  if (!sheet) {
    sheet = ss.insertSheet("Drive_Uploads");
    sheet.getRange(1, 1, 1, DRIVE_UPLOADS_HEADERS.length).setValues([DRIVE_UPLOADS_HEADERS]);
    sheet.getRange(1, 1, 1, DRIVE_UPLOADS_HEADERS.length).setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function getOrCreateSubfolder_(parentFolder, name) {
  const clean = String(name || "").trim().replace(/[\\/:*?"<>|]/g, "_");
  if (!clean) return parentFolder;
  const it = parentFolder.getFoldersByName(clean);
  if (it.hasNext()) return it.next();
  return parentFolder.createFolder(clean);
}

function handleUploadDriveFile_(data, ss) {
  const fileName = String(data.fileName || "arquivo_sem_nome").trim();
  const mimeType = String(data.mimeType || "application/octet-stream").trim();
  const base64Data = String(data.base64Data || "").trim();
  const driveName = String(data.driveName || "Documentos").trim();
  const folderPath = String(data.folderPath || "").trim();
  const replaceExisting = data.replaceExisting !== false;
  const uploadedBy = String(data.uploadedBy || "Equipe Captação").trim();

  if (!base64Data) {
    return { status: "error", message: "Conteúdo base64 do arquivo não fornecido." };
  }

  const cfg = loadPortalFlowConfig(ss);
  const rootFolderId = extractDriveId_(cfg.sheetsFolderId || DEFAULT_DRIVE_SHEETS_FOLDER_ID);
  const rootFolder = DriveApp.getFolderById(rootFolderId);
  let targetFolder = getOrCreateSubfolder_(rootFolder, driveName);
  if (folderPath) {
    folderPath.split("/").forEach(seg => {
      if (seg && seg.trim()) targetFolder = getOrCreateSubfolder_(targetFolder, seg.trim());
    });
  }

  let replaced = false;
  if (replaceExisting) {
    const existingIt = targetFolder.getFilesByName(fileName);
    while (existingIt.hasNext()) {
      existingIt.next().setTrashed(true);
      replaced = true;
    }
  }

  const rawBytes = Utilities.base64Decode(base64Data);
  const blob = Utilities.newBlob(rawBytes, mimeType, fileName);
  const createdFile = targetFolder.createFile(blob);
  const fileId = createdFile.getId();
  const ext = fileName.includes(".") ? fileName.split(".").pop().toLowerCase() : "";
  let fileUrl = createdFile.getUrl();
  if (["xlsx", "xls", "xlsm", "ods", "csv"].indexOf(ext) >= 0) {
    fileUrl = "https://docs.google.com/spreadsheets/d/" + fileId + "/edit";
  } else if (["docx", "doc", "odt", "rtf"].indexOf(ext) >= 0) {
    fileUrl = "https://docs.google.com/document/d/" + fileId + "/edit";
  } else if (["pptx", "ppt", "odp"].indexOf(ext) >= 0) {
    fileUrl = "https://docs.google.com/presentation/d/" + fileId + "/edit";
  } else if (ext === "pdf") {
    fileUrl = "https://drive.google.com/file/d/" + fileId + "/view";
  }
  const nowIso = new Date().toISOString();

  const sheetUp = getOrCreateDriveUploadsSheet(ss);
  const lastR = sheetUp.getLastRow();
  let updatedRow = null;
  if (replaceExisting && lastR > 1) {
    const rows = sheetUp.getRange(2, 1, lastR - 1, 4).getValues();
    for (let r = 0; r < rows.length; r++) {
      if (String(rows[r][1]) === driveName && String(rows[r][2]) === folderPath && String(rows[r][3]).toLowerCase() === fileName.toLowerCase()) {
        updatedRow = r + 2;
        break;
      }
    }
  }
  const rowArr = [fileId, driveName, folderPath, fileName, ext, rawBytes.length, fileUrl, uploadedBy, nowIso];
  if (updatedRow) {
    sheetUp.getRange(updatedRow, 1, 1, DRIVE_UPLOADS_HEADERS.length).setValues([rowArr]);
  } else {
    sheetUp.appendRow(rowArr);
  }

  return {
    status: "success",
    fileId: fileId,
    url: fileUrl,
    fileName: fileName,
    extension: ext,
    size: rawBytes.length,
    driveName: driveName,
    folderPath: folderPath,
    replaced: replaced,
    uploadedAt: nowIso
  };
}

const DEFAULT_DRIVE_SHEETS_FOLDER_ID = "1WoK1c2PqHGPTl-HFXn0AapMJVmBfQoo4";
const DEFAULT_DRIVE_LEGACY_FOLDER_ID = "1o9cDh9tl17dBod7Tq1T_vk_c40pLxA91";
const DEFAULT_ESCALA_SHEET_ID = "1VOIcgEBtHdtMvd2nS-RzVjNE1BBCgiZGqlSohCk4eIY";
const DRIVE_SCOPE_IDS = [
  "procedimentos", "documentos", "capacitacao", "tratativa", "doctecnicos",
  "drive_escala", "metas", "contratos", "fornecedores", "projetos",
  "sla", "dashboard", "notificacoes", "backup", "analisedados", "falhas",
  "hospedeiros", "antenistas", "remoto", "remoto_latam", "mapacampeonatos"
];

function extractDriveId_(val) {
  const s = String(val || "").trim();
  if (!s) return "";
  const m = s.match(/\/(?:d|folders)\/([a-zA-Z0-9_-]{15,})/);
  if (m) return m[1];
  return s;
}

function applyDriveAccessToEntity_(entity, email, targetRole) {
  const cleanEmail = String(email || "").trim().toLowerCase();
  if (!entity || !cleanEmail || !cleanEmail.includes("@")) {
    return { ok: false, action: "skipped", reason: "invalid_entity_or_email" };
  }
  try {
    const owner = entity.getOwner();
    if (owner && String(owner.getEmail() || "").trim().toLowerCase() === cleanEmail) {
      return { ok: true, action: "owner_unchanged" };
    }
  } catch (eOwner) {}

  try {
    const editors = entity.getEditors().map(u => String(u.getEmail() || "").trim().toLowerCase());
    const viewers = entity.getViewers().map(u => String(u.getEmail() || "").trim().toLowerCase());
    const isEd = editors.indexOf(cleanEmail) >= 0;
    const isVw = viewers.indexOf(cleanEmail) >= 0;

    if (targetRole === "editor") {
      if (!isEd) {
        entity.addEditor(cleanEmail);
        return { ok: true, action: "added_editor" };
      }
      return { ok: true, action: "already_editor" };
    }
    if (targetRole === "viewer") {
      if (isEd) {
        try { entity.removeEditor(cleanEmail); } catch (eRem) {}
      }
      if (!isVw) {
        entity.addViewer(cleanEmail);
        return { ok: true, action: isEd ? "downgraded_to_viewer" : "added_viewer" };
      }
      return { ok: true, action: "already_viewer" };
    }
    // targetRole === "none"
    let removed = false;
    if (isEd) { try { entity.removeEditor(cleanEmail); removed = true; } catch (e1) {} }
    if (isVw) { try { entity.removeViewer(cleanEmail); removed = true; } catch (e2) {} }
    return { ok: true, action: removed ? "removed_access" : "already_none" };
  } catch (err) {
    return { ok: false, action: "error", error: String(err) };
  }
}

const PORTAL_SCOPE_LABELS_PT = {
  procedimentos: "Procedimentos N1", documentos: "Documentos Compartilhados", capacitacao: "Ficha de Capacitação",
  tratativa: "Tratativa de Problemas de Captação", doctecnicos: "Documentos Técnicos (PayTV)",
  escala: "Escala de Trabalho 2026", "sobreaviso-gen": "Gerador de Sobreaviso RH", drive_escala: "Arquivos da Escala (Drive)", "metas-gestao": "Gerenciamento de Metas (Workday)", metas: "Metas & OKRs da Equipe",
  contratos: "Controle de Contratos Parceiros", fornecedores: "Avaliação Técnica de Fornecedores",
  solicitacoes: "Solicitações de Acesso", projetos: "Projetos & Iniciativas",
  redmine: "Redmine (Chamados & Demandas)", sla: "SLA de Atendimento", dashboard: "Dashboard & Indicadores",
  notificacoes: "Análise de Notificações", backup: "Validação de Backup", analisedados: "Análise de Dados",
  falhas: "Confirmação de Falhas", hospedeiros: "Contato Técnico de Hospedeiros", antenistas: "Contatos de Antenistas",
  contatos_captacao: "Contatos do Suporte Captação", equipe: "Equipe do Suporte Captação",
  automacoes: "Repositório de Automações", redmine_json: "Redmine JSON (Sync)", hosts: "Cadastro de Hosts",
  cidades: "Mapeamento de Cidades e Emissoras", pvs_unificado: "Base Unificada PVs / Cidade",
  emissoras_base: "Base de Emissoras", relatorio_tecnico: "Relatório Técnico & Arquitetura NOC",
  ocorrencias: "Painel de Ocorrências", streaming: "Programação Streaming",
  gestaoservicos: "Painel de Gestão de Serviços dos CS", monitoramentocanais: "Monitoramento de Canais CS",
  streaming_cgd: "Mapeamento de Streaming CGD", redescs: "Configurações de Rede do CS",
  redepcd: "Mapeamento de Rede do CPD", remoto_latam: "Acesso Remoto América Central",
  remoto: "Acesso Remoto & América Central", relatorios_futebol: "Relatórios de Jogos (Futebol)",
  relatorios_youtube: "Relatório Jogos Youtube", relatorios_nba: "Relatórios de Jogos NBA",
  mapacampeonatos: "Mapa Campeonatos 2026 SAM", links: "Diretório de Sistemas & Ferramentas",
  links_parceiros: "Links de Internet dos Parceiros", permissoes: "Administração de Permissões",
  config_site: "Configurações do Site"
};

function enviarEmailNotificacaoPermissao_(item, driveResult) {
  const email = String((item && item.email) || "").trim().toLowerCase();
  if (!email || !email.includes("@") || email === "-") {
    return { sent: false, reason: "no_valid_email" };
  }
  const typeLow = String((item && item.type) || "").toLowerCase();
  if (typeLow.includes("grupo") || typeLow === "group") {
    return { sent: false, reason: "group_record" };
  }

  let scopeMap = (item && item.scope_map) || {};
  if (typeof scopeMap === "string") {
    try { scopeMap = JSON.parse(scopeMap || "{}"); } catch (e) { scopeMap = {}; }
  }

  const ownerList = [];
  const writeList = [];
  const readList = [];
  Object.keys(scopeMap).forEach(k => {
    const lvl = String(scopeMap[k] || "none").toLowerCase();
    const label = PORTAL_SCOPE_LABELS_PT[k] || k;
    if (lvl === "owner") ownerList.push(label);
    else if (lvl === "write") writeList.push(label);
    else if (lvl === "read") readList.push(label);
  });

  const userName = String((item && item.name) || email).trim();
  const googleRole = String((item && item.google_role) || "Leitor").trim();
  const groupName = String((item && item.groupName) || "").trim();
  const portalUrl = "https://kimsuportecaptacao.github.io/SuporteCaptacao_GoogleSites/?user=" + encodeURIComponent(email);
  const driveStatus = (driveResult && driveResult.folderRole)
    ? (driveResult.folderRole === "editor" ? "Editor (Planilhas e Documentos)" : (driveResult.folderRole === "viewer" ? "Leitor (Visualização)" : "Sem acesso"))
    : "Sincronizado";

  const makeSectionHtml = (title, color, bg, arr) => {
    if (!arr.length) return "";
    const bullets = arr.map(x => `<li style="margin:2px 0;">${x}</li>`).join("");
    return `<div style="background:${bg};border-left:4px solid ${color};border-radius:6px;padding:10px 14px;margin:10px 0;">
      <div style="font-weight:700;color:${color};margin-bottom:4px;">${title} (${arr.length})</div>
      <ul style="margin:0;padding-left:18px;font-size:12.5px;color:#1E293B;">${bullets}</ul>
    </div>`;
  };

  const hasAny = ownerList.length + writeList.length + readList.length > 0;
  const sectionsHtml = hasAny
    ? (
      makeSectionHtml("👑 Proprietário / Administrador", "#5B21B6", "#F5F3FF", ownerList) +
      makeSectionHtml("✏️ Permissão de Escrita / Edição", "#166534", "#F0FDF4", writeList) +
      makeSectionHtml("👁️ Permissão de Leitura / Consulta", "#0369A1", "#F0F9FF", readList)
    )
    : `<div style="background:#FEF2F2;border-left:4px solid #DC2626;border-radius:6px;padding:10px 14px;margin:10px 0;color:#991B1B;font-size:12.5px;">
        Seus acessos no Portal Suporte Captação foram atualizados para <b>Sem Acesso</b> no momento. Caso precise de liberação, contate a equipe de Administradores.
      </div>`;

  const htmlBody = `
    <div style="font-family:'Segoe UI',Arial,sans-serif;max-width:640px;margin:0 auto;border:1px solid #E2E8F0;border-radius:10px;overflow:hidden;color:#0F172A;">
      <div style="background:linear-gradient(135deg,#0078D4,#1E3A8A);color:#FFFFFF;padding:18px 22px;">
        <h2 style="margin:0;font-size:17px;">🔐 Suporte Captação — Atualização de Permissões</h2>
        <div style="font-size:12px;opacity:0.9;margin-top:4px;">Portal Corporativo Google Sites &amp; Google Workspace (IBOPE)</div>
      </div>
      <div style="padding:18px 22px;font-size:13.5px;line-height:1.5;">
        <p style="margin-top:0;">Olá, <b>${userName}</b>!</p>
        <p>Suas permissões de acesso no <b>Portal Suporte Captação</b> foram atualizadas pelos Administradores:</p>
        <div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:6px;padding:10px 14px;margin:10px 0;font-size:12.5px;">
          <b>Perfil Geral:</b> ${googleRole}${groupName ? ` &bull; <b>Grupo:</b> ${groupName}` : ""}<br>
          <b>Google Drive / Sheets:</b> ${driveStatus}
        </div>
        ${sectionsHtml}
        <div style="margin-top:18px;text-align:center;">
          <a href="${portalUrl}" style="display:inline-block;background:#0078D4;color:#FFFFFF;text-decoration:none;font-weight:700;padding:10px 20px;border-radius:6px;font-size:13px;">🌐 Acessar Portal Suporte Captação</a>
        </div>
        <p style="font-size:11px;color:#64748B;margin-top:16px;text-align:center;">E-mail automático enviado pelo Portal Suporte Captação (IBOPE).</p>
      </div>
    </div>
  `;

  const plainBody = `Olá, ${userName}!\n\nSuas permissões no Portal Suporte Captação foram atualizadas (${googleRole}${groupName ? " - Grupo: " + groupName : ""}).\n` +
    (ownerList.length ? `\nProprietário (${ownerList.length}): ${ownerList.join(", ")}` : "") +
    (writeList.length ? `\nEscrita (${writeList.length}): ${writeList.join(", ")}` : "") +
    (readList.length ? `\nLeitura (${readList.length}): ${readList.join(", ")}` : "") +
    `\n\nAcesse o portal: ${portalUrl}`;

  try {
    MailApp.sendEmail({
      to: email,
      subject: `[Suporte Captação] Suas permissões de acesso foram atualizadas (${googleRole})`,
      body: plainBody,
      htmlBody: htmlBody
    });
    return { sent: true, email: email };
  } catch (err) {
    return { sent: false, email: email, error: String(err) };
  }
}

function formatOcorrenciaDateBR_(rawVal, ss) {
  if (!rawVal) return "-";
  const s = String(rawVal).trim();
  if (!s || s === "-") return "-";
  if (/^\d{2}\/\d{2}\/\d{4}/.test(s)) return s;
  try {
    const dt = new Date(s);
    if (!isNaN(dt.getTime())) {
      const tz = (ss && ss.getSpreadsheetTimeZone()) || "America/Sao_Paulo";
      return Utilities.formatDate(dt, tz, "dd/MM/yyyy HH:mm");
    }
  } catch (e) {}
  return s;
}

function enviarEmailNovaOcorrencia_(item, ss, cfg, explicitRecipients, eventType) {
  const evKind = String(eventType || "created").toLowerCase().trim();
  const host = String(item.Host || item.HostName || "-").trim();
  const veiculo = String(item.Veiculo || "Todos").trim();
  const status = String(item.Status || "Em andamento").trim();
  const actorLabel = evKind === "created" ? "Criado por" : (evKind === "closed" ? "Encerrado por" : "Atualizado por");
  const actorName = String(item.ModificadoPor || item.CriadoPor || "Equipe Captação").trim();
  const tipo = String(item.TipoProblema || "Sem sinal").trim();
  const emRecup = String(item.EmRecuperacao || "Não").trim();
  const gravStream = String(item.GravacaoStreaming || "Não").trim();
  const resp = String(item.AreaResponsavel || "N1").trim();
  const rawRed = String(item.Redmine || "0").replace(/\.0$/, "").replace(/^#/, "").trim();
  const redmineNum = /^\d+$/.test(rawRed) ? rawRed : "0";
  const previsao = formatOcorrenciaDateBR_(item.PrevisaoResolucao || item.Previs_x00e3_o_x0020_de_x0020_Re || "", ss);
  const acoes = String(item.AcoesExecutadas || "-").trim();

  // Resolver destinatários: 1) explícitos / Portal_Config; 2) lista RBAC (@ibope.com); 3) fallback ownerEmails
  const rawList = String(explicitRecipients || (cfg && cfg.ocoEmailRecipients) || "").trim();
  let emailSet = {};
  if (rawList) {
    rawList.split(/[,;\n]+/).forEach(e => {
      const clean = String(e || "").trim().toLowerCase();
      if (clean && clean.includes("@")) emailSet[clean] = true;
    });
  } else {
    try {
      const shPerm = ss.getSheetByName("Permissoes_RBAC");
      if (shPerm && shPerm.getLastRow() > 1) {
        const vals = shPerm.getRange(2, 1, shPerm.getLastRow() - 1, 3).getValues();
        vals.forEach(r => {
          const em = String(r[2] || "").trim().toLowerCase();
          if (em && em.includes("@") && !em.includes("grupo")) emailSet[em] = true;
        });
      }
    } catch (e) {}
    const owners = String((cfg && cfg.ownerEmails) || "cleber.goncalves@ibope.com, cassio.esteves@ibope.com, vinicius.dantas@ibope.com").split(/[,;]+/);
    owners.forEach(e => {
      const clean = String(e || "").trim().toLowerCase();
      if (clean && clean.includes("@")) emailSet[clean] = true;
    });
  }

  const allEmails = Object.keys(emailSet);
  if (allEmails.length === 0) {
    return { sent: false, reason: "no_recipients" };
  }

  const esc = s => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const statusBg = status.toLowerCase().includes("conclu") ? "#166534" : (status.toLowerCase().includes("feedback") ? "#6D28D9" : "#856404");
  const statusTxt = status.toLowerCase().includes("conclu") ? "#DCFCE7" : (status.toLowerCase().includes("feedback") ? "#EDE9FE" : "#FEF3C7");
  const portalUrl = "https://kimsuportecaptacao.github.io/SuporteCaptacao_GoogleSites/";
  const redmineUrl = redmineNum !== "0" ? ("http://10.1.0.39/redmine/issues/" + encodeURIComponent(redmineNum)) : portalUrl;

  const headerBg = evKind === "closed" ? "#166534" : (evKind === "updated" ? "#0078D4" : "#0B7A0B");
  const headerTitle = evKind === "closed" ? "Ocorrência Encerrada (Concluído)" : (evKind === "updated" ? "Ocorrência Atualizada" : "Nova Ocorrência Criada");
  const subjPrefix = evKind === "closed" ? "Encerramento de Ocorrência" : (evKind === "updated" ? "Atualização de Ocorrência" : "Ocorrência");
  const subject = `${subjPrefix} - ${host} - Veículo (${veiculo}) [${status}]`;
  const htmlBody = `
    <div style="font-family:'Segoe UI',Arial,sans-serif;max-width:640px;margin:0 auto;background:#1E1E1E;color:#F1F5F9;border-radius:10px;overflow:hidden;border:1px solid #334155;">
      <div style="background:${headerBg};color:#FFFFFF;padding:16px 22px;font-size:18px;font-weight:700;">
        ${headerTitle}
      </div>
      <div style="padding:20px 22px;">
        <div style="font-size:16px;font-weight:700;color:#FFFFFF;margin-bottom:10px;">
          📺 ${esc(host)} | ${esc(veiculo)}
        </div>
        <div style="margin-bottom:12px;">
          <span style="display:inline-block;background:${statusBg};color:${statusTxt};padding:4px 12px;border-radius:999px;font-size:12px;font-weight:700;">
            ${esc(status)}
          </span>
        </div>
        <div style="font-size:13px;color:#CBD5E1;margin-bottom:16px;">
          ${actorLabel} <b style="color:#FFFFFF;">${esc(actorName)}</b>
        </div>

        <div style="background:#3B4A41;color:#E2E8F0;padding:8px 12px;font-weight:700;font-size:13.5px;border-radius:4px 4px 0 0;">
          📌 Informações do Incidente
        </div>
        <table style="width:100%;border-collapse:collapse;font-size:13.5px;margin-bottom:18px;background:#262626;">
          <tr style="border-bottom:1px solid #3F3F46;">
            <td style="padding:9px 12px;color:#CBD5E1;width:44%;">Tipo do problema</td>
            <td style="padding:9px 12px;color:#FFFFFF;font-weight:600;">${esc(tipo)}</td>
          </tr>
          <tr style="border-bottom:1px solid #3F3F46;">
            <td style="padding:9px 12px;color:#CBD5E1;">Em recuperação</td>
            <td style="padding:9px 12px;color:#FFFFFF;font-weight:600;">${esc(emRecup)}</td>
          </tr>
          <tr style="border-bottom:1px solid #3F3F46;">
            <td style="padding:9px 12px;color:#CBD5E1;">Gravação por streaming</td>
            <td style="padding:9px 12px;color:#FFFFFF;font-weight:600;">${esc(gravStream)}</td>
          </tr>
          <tr style="border-bottom:1px solid #3F3F46;">
            <td style="padding:9px 12px;color:#CBD5E1;">Responsável</td>
            <td style="padding:9px 12px;color:#FFFFFF;font-weight:600;">${esc(resp)}</td>
          </tr>
          <tr style="border-bottom:1px solid #3F3F46;">
            <td style="padding:9px 12px;color:#CBD5E1;">Redmine</td>
            <td style="padding:9px 12px;"><a href="${redmineUrl}" style="color:#A78BFA;font-weight:700;text-decoration:none;">🔗 #${esc(redmineNum)}</a></td>
          </tr>
          <tr>
            <td style="padding:9px 12px;color:#CBD5E1;">Previsão de resolução</td>
            <td style="padding:9px 12px;color:#FFFFFF;font-weight:700;">🕒 ${esc(previsao)}</td>
          </tr>
        </table>

        <div style="background:#333F38;border:1px solid #4D6B53;border-radius:8px;padding:14px 16px;">
          <div style="font-weight:700;color:#FFFFFF;margin-bottom:8px;font-size:13.5px;">🛠️ Ações executadas</div>
          <div style="color:#E2E8F0;font-size:13.5px;line-height:1.5;white-space:pre-line;">${esc(acoes)}</div>
        </div>

        <div style="margin-top:16px;text-align:right;font-size:11.5px;color:#94A3B8;">
          <a href="${portalUrl}" style="color:#60A5FA;text-decoration:none;">Abrir Portal Suporte Captação (Google Sites)</a>
        </div>
      </div>
    </div>
  `;

  const plainBody = `${headerTitle}\n${host} | ${veiculo} [${status}]\n${actorLabel}: ${actorName}\n\n` +
    `Tipo do problema: ${tipo}\nEm recuperação: ${emRecup}\nGravação por streaming: ${gravStream}\n` +
    `Responsável: ${resp}\nRedmine: #${redmineNum}\nPrevisão de resolução: ${previsao}\n\n` +
    `Ações executadas:\n${acoes}\n\nPortal: ${portalUrl}`;

  try {
    const toAddr = allEmails[0];
    const bccList = allEmails.slice(1, 50); // Google MailApp safety cap per single send
    const mailOpts = {
      to: toAddr,
      subject: subject,
      body: plainBody,
      htmlBody: htmlBody
    };
    if (bccList.length > 0) mailOpts.bcc = bccList.join(",");
    MailApp.sendEmail(mailOpts);
    return { sent: true, count: Math.min(allEmails.length, 50), to: toAddr };
  } catch (err) {
    return { sent: false, error: String(err) };
  }
}

function syncUserGoogleDrivePermissions(item, driveSyncHint, ssOverride) {
  const email = String((item && item.email) || (driveSyncHint && driveSyncHint.email) || "").trim().toLowerCase();
  if (!email || !email.includes("@") || email === "-") {
    return { synced: false, email: email, reason: "no_valid_email" };
  }

  const ss = ssOverride || SpreadsheetApp.getActiveSpreadsheet();
  const cfg = loadPortalFlowConfig(ss);
  const sheetsFolderId = extractDriveId_((driveSyncHint && driveSyncHint.folder_id) || cfg.sheetsFolderId || DEFAULT_DRIVE_SHEETS_FOLDER_ID);
  const legacyFolderId = extractDriveId_(cfg.legacyFolderId || DEFAULT_DRIVE_LEGACY_FOLDER_ID);
  const escalaSheetId = extractDriveId_((driveSyncHint && driveSyncHint.escala_id) || cfg.escalaSheetId || DEFAULT_ESCALA_SHEET_ID);

  let scopeMap = (item && item.scope_map) || {};
  if (typeof scopeMap === "string") {
    try { scopeMap = JSON.parse(scopeMap || "{}"); } catch (e) { scopeMap = {}; }
  }

  const spRoleLow = String((item && item.sp_role) || "").toLowerCase();
  const gRoleLow = String((item && item.google_role) || "").toLowerCase();
  const isOwner = gRoleLow.includes("admin") || spRoleLow.includes("propriet") || Object.keys(scopeMap).some(k => scopeMap[k] === "owner");

  const writeScopes = DRIVE_SCOPE_IDS.filter(k => scopeMap[k] === "write" || scopeMap[k] === "owner");
  const readScopes = DRIVE_SCOPE_IDS.filter(k => scopeMap[k] === "read");

  let folderRole = "none";
  if (isOwner || writeScopes.length >= 2) {
    folderRole = "editor";
  } else if (writeScopes.length === 1) {
    const hintIds = (driveSyncHint && Array.isArray(driveSyncHint.write_file_ids)) ? driveSyncHint.write_file_ids : [];
    folderRole = (hintIds.length > 0 && hintIds.length <= 40) ? "viewer" : "editor";
  } else if (readScopes.length > 0 || gRoleLow.includes("leitor") || gRoleLow.includes("operador")) {
    folderRole = "viewer";
  }

  const escalaLvl = scopeMap.escala || (isOwner ? "owner" : (gRoleLow.includes("operador") ? "write" : "read"));
  const escalaRole = (escalaLvl === "owner" || escalaLvl === "write") ? "editor" : (escalaLvl === "read" ? "viewer" : "none");

  const report = {
    synced: true,
    email: email,
    folderRole: folderRole,
    escalaRole: escalaRole,
    folderResult: null,
    legacyResult: null,
    escalaResult: null,
    filesUpdated: 0,
    errors: []
  };

  // 1. Pasta principal de planilhas editáveis (propaga automaticamente para as 295 planilhas filhas)
  if (sheetsFolderId) {
    try {
      const folder = DriveApp.getFolderById(sheetsFolderId);
      report.folderResult = applyDriveAccessToEntity_(folder, email, folderRole);
      if (!report.folderResult.ok) report.errors.push("folder:" + (report.folderResult.error || report.folderResult.reason));
    } catch (eF) {
      report.errors.push("folder_open:" + String(eF));
    }
  }

  // 2. Pasta pai Legacy (garante navegação sem bloqueio quando usuário tem qualquer acesso)
  if (legacyFolderId && folderRole !== "none") {
    try {
      const legacyFolder = DriveApp.getFolderById(legacyFolderId);
      report.legacyResult = applyDriveAccessToEntity_(legacyFolder, email, isOwner ? "editor" : "viewer");
    } catch (eL) {
      report.errors.push("legacy_open:" + String(eL));
    }
  }

  // 3. Planilha Escala de Trabalho 2026 (controle independente via scope_map.escala)
  if (escalaSheetId) {
    try {
      const escalaFile = DriveApp.getFileById(escalaSheetId);
      report.escalaResult = applyDriveAccessToEntity_(escalaFile, email, escalaRole);
      if (!report.escalaResult.ok) report.errors.push("escala:" + (report.escalaResult.error || report.escalaResult.reason));
    } catch (eE) {
      report.errors.push("escala_open:" + String(eE));
    }
  }

  // 4. Arquivos específicos (quando usuário tem escrita apenas em 1 escopo específico ou arquivos avulsos)
  const writeFileIds = (driveSyncHint && Array.isArray(driveSyncHint.write_file_ids)) ? driveSyncHint.write_file_ids : [];
  if (folderRole !== "editor" && writeFileIds.length > 0) {
    const capped = writeFileIds.slice(0, 40);
    capped.forEach(rawId => {
      const fid = extractDriveId_(rawId);
      if (!fid || fid === escalaSheetId) return;
      try {
        const f = DriveApp.getFileById(fid);
        const r = applyDriveAccessToEntity_(f, email, "editor");
        if (r.ok) report.filesUpdated++;
        else report.errors.push("file_" + fid + ":" + (r.error || r.reason));
      } catch (eFile) {
        report.errors.push("file_open_" + fid + ":" + String(eFile));
      }
    });
  }

  report.synced = report.errors.length === 0;
  return report;
}

function syncAllUsersGoogleDrivePermissions(emailFilter) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheetPerm = getOrCreatePermissionsSheet(ss);
  const lastR = sheetPerm.getLastRow();
  if (lastR < 2) {
    return { status: "success", total: 0, results: [] };
  }
  const vals = sheetPerm.getRange(2, 1, lastR - 1, PERMISSIONS_HEADERS.length).getValues();
  const filterLow = String(emailFilter || "").trim().toLowerCase();
  const results = [];

  vals.forEach(r => {
    const email = String(r[3] || "").trim().toLowerCase();
    if (!email || !email.includes("@")) return;
    if (filterLow && email !== filterLow) return;
    let parsedMap = {};
    try { parsedMap = JSON.parse(r[8] || "{}"); } catch (e) {}
    const item = {
      id: String(r[0] || ""),
      name: String(r[1] || ""),
      type: String(r[2] || "Usuário"),
      email: email,
      sp_role: String(r[4] || ""),
      google_role: String(r[5] || ""),
      scope_map: parsedMap
    };
    results.push(syncUserGoogleDrivePermissions(item, null, ss));
  });

  return {
    status: "success",
    total: results.length,
    syncedCount: results.filter(x => x.synced).length,
    results: results
  };
}

function sincronizarPermissoesGoogleDrive() {
  const res = syncAllUsersGoogleDrivePermissions();
  try {
    SpreadsheetApp.getUi().alert(
      "☁️ Google Drive Sincronizado",
      `Permissões reais aplicadas no Google Drive para ${res.syncedCount}/${res.total} usuário(s) cadastrados em Permissoes_RBAC.`,
      SpreadsheetApp.getUi().ButtonSet.OK
    );
  } catch (e) {}
  return res;
}

function getOrCreateSiteConfigSheet(ss) {
  let sheet = ss.getSheetByName("Config_Portal");
  if (!sheet) {
    sheet = ss.insertSheet("Config_Portal");
    sheet.getRange(1, 1, 1, SITE_CONFIG_HEADERS.length).setValues([SITE_CONFIG_HEADERS]);
    sheet.getRange(1, 1, 1, SITE_CONFIG_HEADERS.length).setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function loadPortalFlowConfig(ss) {
  const defaults = {
    slaEngineEnabled: true,
    sla24hLimit: 24,
    sla48hLimit: 48,
    slaPendenteDaysLimit: 5,
    slaWorkStartHour: 8,
    slaWorkEndHour: 18,
    slaHolidays2026: "2026-01-01,2026-02-16,2026-02-17,2026-04-03,2026-04-21,2026-05-01,2026-06-04,2026-09-07,2026-10-12,2026-11-02,2026-11-15,2026-11-20,2026-12-25",
    slaChatWebhookUrl: "",
    slaTeamsWebhookUrl: "",
    indicadoresSheetId: "1qvHsScn-6Qh4ekcVcQa_kxnUYyjAl7UGXtwGlaZzJ9U",
    indicadoresChatWebhookUrl: "",
    indicadoresTeamsWebhookUrl: "",
    streamingChatWebhookUrl: "",
    customFlows: []
  };
  try {
    const sheetCfg = ss.getSheetByName("Config_Portal");
    if (sheetCfg && sheetCfg.getLastRow() >= 2) {
      const parsed = JSON.parse(sheetCfg.getRange(2, 2).getValue() || "{}");
      return Object.assign(defaults, parsed || {});
    }
  } catch (e) {}
  return defaults;
}

function parseSlaDate(val) {
  if (!val) return null;
  if (val instanceof Date && !isNaN(val.getTime())) return val;
  const s = String(val).trim();
  if (!s) return null;
  const br = s.match(/^(\d{2})\/(\d{2})\/(\d{4})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?/);
  if (br) {
    return new Date(Number(br[3]), Number(br[2]) - 1, Number(br[1]), Number(br[4] || 0), Number(br[5] || 0), Number(br[6] || 0));
  }
  const d = new Date(s);
  return isNaN(d.getTime()) ? null : d;
}

function calcBusinessHoursBetween(startDt, endDt, startHr, endHr, holidaySet) {
  if (!startDt || !endDt || endDt <= startDt) return 0;
  const startH = Number(startHr || 8);
  const endH = Number(endHr || 18);
  let cur = new Date(startDt.getTime());
  let totalMin = 0;
  let guard = 0;
  while (cur < endDt && guard < 40000) {
    guard++;
    const dow = cur.getDay();
    const ymd = Utilities.formatDate(cur, "America/Sao_Paulo", "yyyy-MM-dd");
    const hr = cur.getHours() + cur.getMinutes() / 60;
    if (dow !== 0 && dow !== 6 && !holidaySet[ymd] && hr >= startH && hr < endH) {
      totalMin += 15;
    }
    cur = new Date(cur.getTime() + 15 * 60 * 1000);
  }
  return Math.round((totalMin / 60) * 100) / 100;
}

function recalcularSLAsRedmine(configOverride) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const cfg = Object.assign(loadPortalFlowConfig(ss), configOverride || {});
  if (cfg.slaEngineEnabled === false) {
    return { status: "skipped", reason: "slaEngineEnabled=false", updated: 0 };
  }
  const sheetRed = getOrCreateRedmineSheet(ss);
  const lastR = sheetRed.getLastRow();
  if (lastR < 2) return { status: "success", updated: 0, breaches: 0 };

  const holidaySet = {};
  String(cfg.slaHolidays2026 || "").split(/[\s,;]+/).forEach(d => { if (d) holidaySet[d.trim()] = true; });
  const vals = sheetRed.getRange(2, 1, lastR - 1, REDMINE_HEADERS_47.length).getValues();
  const colIdx = {};
  REDMINE_HEADERS_47.forEach((h, i) => { colIdx[h] = i; });

  const now = new Date();
  let updatedCount = 0;
  let newBreaches = [];

  for (let r = 0; r < vals.length; r++) {
    const row = vals[r];
    let dirty = false;
    const status = String(row[colIdx["RedmineStatus"]] || "").trim();
    const dtInicio = parseSlaDate(row[colIdx["DataInicio"]]);
    const dtAloc = parseSlaDate(row[colIdx["LiderHoraAlocacao"]]);
    const dtEnc = parseSlaDate(row[colIdx["DataEncerramento"]]);
    const dtAtu = parseSlaDate(row[colIdx["Atualizacao"]]);
    const dtPend = parseSlaDate(row[colIdx["DataEntradaPendente"]]);
    const dtInt = parseSlaDate(row[colIdx["UltimaInteracaoTecnico"]]);

    // 1. HorasUteis (substitui Redmine_SLA_HorasUteis)
    if (dtAloc && dtEnc && !row[colIdx["HorasUteis"]]) {
      row[colIdx["HorasUteis"]] = calcBusinessHoursBetween(dtAloc, dtEnc, cfg.slaWorkStartHour, cfg.slaWorkEndHour, holidaySet);
      dirty = true;
    }

    // 2. HorasSegundaFase (substitui Redmine_SLA_HorasSegundaFase)
    if (dtAloc && (dtEnc || dtAtu) && !row[colIdx["HorasSegundaFase"]]) {
      const refEnd = dtEnc || dtAtu;
      row[colIdx["HorasSegundaFase"]] = calcBusinessHoursBetween(dtAloc, refEnd, cfg.slaWorkStartHour, cfg.slaWorkEndHour, holidaySet);
      dirty = true;
    }

    // 3. PrazoSLA24h (substitui Redmine_CalculoPrazoSLA24h + Agendado)
    if (dtInicio && dtAloc && !row[colIdx["PrazoSLA24h"]]) {
      const h24 = calcBusinessHoursBetween(dtInicio, dtAloc, cfg.slaWorkStartHour, cfg.slaWorkEndHour, holidaySet);
      row[colIdx["PrazoSLA24h"]] = h24 > Number(cfg.sla24hLimit || 24) ? "🔴 Fora do Prazo (24h)" : "🟢 No Prazo (24h)";
      dirty = true;
    }

    // 4. ViolacaoSLA48h / StatusPrazo48h (substitui Redmine_SLA_Violacao48h_Andamento + Resolvido)
    if ((status === "Em andamento" || status === "Aguardando FeedBack" || status === "Resolvido") && (dtAtu || dtAloc)) {
      const refStart = dtAtu || dtAloc;
      const refEnd = (status === "Resolvido" && dtEnc) ? dtEnc : now;
      const h48 = calcBusinessHoursBetween(refStart, refEnd, cfg.slaWorkStartHour, cfg.slaWorkEndHour, holidaySet);
      const estourado = h48 > Number(cfg.sla48hLimit || 48);
      const novoStatus48 = estourado ? "🔴 SLA Estourado" : "🟢 Dentro do Prazo";
      const novaViol48 = estourado ? "Sim" : "Não";
      if (row[colIdx["StatusPrazo48h"]] !== novoStatus48 || row[colIdx["ViolacaoSLA48h"]] !== novaViol48) {
        row[colIdx["StatusPrazo48h"]] = novoStatus48;
        row[colIdx["ViolacaoSLA48h"]] = novaViol48;
        dirty = true;
        if (estourado) newBreaches.push(`#${row[colIdx["Redmine"]] || r + 2} (48h)`);
      }
    }

    // 5. StatusPrazoPendente / ViolacaoSLAPendente (substitui Redmine_SLA_StatusPrazoPendente_Pendente)
    if (status === "Pendente" && dtPend) {
      const refEndPend = dtInt || now;
      const hPend = calcBusinessHoursBetween(dtPend, refEndPend, cfg.slaWorkStartHour, cfg.slaWorkEndHour, holidaySet);
      const limitPendHrs = Number(cfg.slaPendenteDaysLimit || 5) * (Number(cfg.slaWorkEndHour || 18) - Number(cfg.slaWorkStartHour || 8));
      const estPend = hPend > limitPendHrs;
      const novoStPend = estPend ? "🔴 SLA Estourado" : "🟢 Dentro do Prazo";
      const novaViolPend = estPend ? "Sim" : "Não";
      if (row[colIdx["StatusPrazoPendente"]] !== novoStPend || row[colIdx["ViolacaoSLAPendente"]] !== novaViolPend) {
        row[colIdx["StatusPrazoPendente"]] = novoStPend;
        row[colIdx["ViolacaoSLAPendente"]] = novaViolPend;
        dirty = true;
        if (estPend) newBreaches.push(`#${row[colIdx["Redmine"]] || r + 2} (Pendente)`);
      }
    }

    if (dirty) updatedCount++;
  }

  if (updatedCount > 0) {
    sheetRed.getRange(2, 1, vals.length, REDMINE_HEADERS_47.length).setValues(vals);
  }

  if (newBreaches.length > 0 && cfg.slaChatWebhookUrl) {
    try {
      UrlFetchApp.fetch(cfg.slaChatWebhookUrl, {
        method: "post",
        contentType: "application/json",
        payload: JSON.stringify({
          text: `🚨 *Alerta Automático SLA Redmine (${newBreaches.length} chamado(s))*\n${newBreaches.slice(0, 15).join(", ")}`
        }),
        muteHttpExceptions: true
      });
    } catch (e) {}
  }

  if (newBreaches.length > 0 && cfg.slaTeamsWebhookUrl) {
    try {
      const teamsCard = {
        type: "message",
        attachments: [{
          contentType: "application/vnd.microsoft.card.adaptive",
          content: {
            $schema: "http://adaptivecards.io/schemas/adaptive-card.json",
            type: "AdaptiveCard",
            version: "1.4",
            body: [
              { type: "TextBlock", text: `🚨 Alerta Automático SLA Redmine (${newBreaches.length} chamado(s))`, weight: "Bolder", size: "Medium", color: "Attention" },
              { type: "TextBlock", text: newBreaches.slice(0, 15).join(", "), wrap: true }
            ]
          }
        }]
      };
      UrlFetchApp.fetch(cfg.slaTeamsWebhookUrl, {
        method: "post",
        contentType: "application/json",
        payload: JSON.stringify(teamsCard),
        muteHttpExceptions: true
      });
    } catch (e) {}
  }

  return { status: "success", updated: updatedCount, breaches: newBreaches.length };
}

function configurarGatilhoSlaRedmine15Min() {
  ScriptApp.getProjectTriggers().forEach(t => {
    if (t.getHandlerFunction() === "recalcularSLAsRedmine" || t.getHandlerFunction() === "executarFluxosCustomizadosAgendados") {
      ScriptApp.deleteTrigger(t);
    }
  });
  ScriptApp.newTrigger("recalcularSLAsRedmine").timeBased().everyMinutes(15).create();
  ScriptApp.newTrigger("executarFluxosCustomizadosAgendados").timeBased().everyMinutes(15).create();
}

function loadSourceRecordsForFlow_(source, ss, cfg, sheetIdOverride) {
  const src = String(source || "redmine").toLowerCase().trim();
  if (src === "redmine") {
    const sh = getOrCreateRedmineSheet(ss);
    const lr = sh.getLastRow();
    if (lr < 2) return [];
    const vals = sh.getRange(2, 1, lr - 1, REDMINE_HEADERS_47.length).getValues();
    return vals.map(r => {
      const obj = {};
      REDMINE_HEADERS_47.forEach((h, i) => { obj[h] = r[i]; });
      return obj;
    }).filter(o => o.Redmine || o.TituloTarefa);
  }
  if (src === "ocorrencias") {
    const sh = ss.getSheetByName("Painel de Ocorrências");
    if (!sh || sh.getLastRow() < 2) return [];
    const cols = ["ID", "Status", "Criado", "Host", "CS", "Veiculo", "Equipamento", "TipoProblema", "EmRecuperacao", "GravacaoStreaming", "InformarOperacao", "AcoesExecutadas", "AreaResponsavel", "Redmine"];
    const vals = sh.getRange(2, 1, sh.getLastRow() - 1, cols.length).getValues();
    return vals.map(r => {
      const obj = {};
      cols.forEach((h, i) => { obj[h] = r[i]; });
      return obj;
    }).filter(o => o.ID || o.Host);
  }
  if (src === "streaming") {
    const sh = ss.getSheetByName("Programação de eventos - Stream") || ss.getActiveSheet();
    if (!sh || sh.getLastRow() < 2) return [];
    const vals = sh.getRange(2, 1, sh.getLastRow() - 1, 11).getValues();
    return vals.map(r => ({
      Anexos: r[0], Mes: r[1], Data: formatarDataBR(r[2], ss), Horario: r[3],
      Campeonato: r[4], Partida: r[5], Responsavel: r[6], Canal: r[7],
      PVID: r[8], StatusEntrega: r[9], Programado: r[10]
    })).filter(o => o.Partida);
  }
  if (src === "access_requests") {
    const sh = getOrCreateAccessRequestsSheet(ss);
    if (sh.getLastRow() < 2) return [];
    const vals = sh.getRange(2, 1, sh.getLastRow() - 1, ACCESS_REQ_HEADERS.length).getValues();
    return vals.map(r => {
      const obj = {};
      ACCESS_REQ_HEADERS.forEach((h, i) => { obj[h] = r[i]; });
      return obj;
    }).filter(o => o.id);
  }
  if (src === "indicadores") {
    try {
      const sid = extractDriveId_(sheetIdOverride || cfg.indicadoresSheetId || "1qvHsScn-6Qh4ekcVcQa_kxnUYyjAl7UGXtwGlaZzJ9U");
      const indSs = SpreadsheetApp.openById(sid);
      const sh = indSs.getSheets()[0];
      if (!sh || sh.getLastRow() < 3) return [];
      const rows = sh.getRange(3, 1, sh.getLastRow() - 2, 4).getValues();
      const out = [];
      for (let i = 0; i < rows.length; i++) {
        const a = String(rows[i][0] || "").trim();
        if (a.toLowerCase().includes("total geral")) break;
        if (a || rows[i][1]) out.push({ Praca: a, Emissora: String(rows[i][1] || ""), Horas: String(rows[i][2] || ""), Classificacao: String(rows[i][3] || "") });
      }
      return out;
    } catch (e) { return []; }
  }
  return [];
}

function matchesFlowCondition_(row, field, op, expected) {
  const operator = String(op || "always").toLowerCase().trim();
  if (operator === "always" || !field) return true;
  let rawVal = row[field];
  if (rawVal === undefined) {
    const fLow = String(field).toLowerCase().trim();
    const key = Object.keys(row).find(k => k.toLowerCase() === fLow);
    if (key) rawVal = row[key];
  }
  const actual = String(rawVal === undefined || rawVal === null ? "" : rawVal).trim();
  const target = String(expected === undefined || expected === null ? "" : expected).trim();
  if (operator === "equals") return actual.toLowerCase() === target.toLowerCase();
  if (operator === "not_equals") return actual.toLowerCase() !== target.toLowerCase();
  if (operator === "contains") return actual.toLowerCase().includes(target.toLowerCase());
  if (operator === "gt") {
    const na = parseFloat(actual.replace(",", "."));
    const nt = parseFloat(target.replace(",", "."));
    return !isNaN(na) && !isNaN(nt) && na > nt;
  }
  return true;
}

function formatFlowItemLine_(row, source) {
  const src = String(source || "").toLowerCase();
  if (src === "redmine") return `• #${row.Redmine || "-"} | ${row.Praca || "-"} (${row.Veiculo || "-"}) — ${row.TituloTarefa || "-"} [${row.RedmineStatus || "-"}]`;
  if (src === "ocorrencias") return `• #${row.ID || "-"} | ${row.Host || "-"} (${row.Veiculo || "-"}) — ${row.TipoProblema || "-"} [${row.Status || "-"}]`;
  if (src === "streaming") return `• ${row.Data || "-"} ${row.Horario || ""} | ${row.Partida || "-"} (${row.Canal || "-"}) [${row.StatusEntrega || "-"}]`;
  if (src === "access_requests") return `• ${row.requesterName || "-"} (${row.requesterEmail || "-"}) → ${row.scopeLabel || row.scopeId || "-"} [${row.status || "-"}]`;
  if (src === "indicadores") return `• ${row.Praca || "-"} (${row.Emissora || "-"}) — ${row.Horas || "-"} [${row.Classificacao || "-"}]`;
  return "• " + Object.keys(row).slice(0, 4).map(k => `${k}: ${row[k]}`).join(" | ");
}

function executarFluxoCustomizado(flowObj, ssOverride) {
  if (!flowObj || typeof flowObj !== "object") {
    return { status: "error", message: "Objeto de fluxo inválido." };
  }
  const ss = ssOverride || SpreadsheetApp.getActiveSpreadsheet();
  const cfg = loadPortalFlowConfig(ss);
  const flowName = String(flowObj.name || "Fluxo Personalizado").trim();
  const source = String(flowObj.source || "redmine").toLowerCase().trim();
  const rows = loadSourceRecordsForFlow_(source, ss, cfg, flowObj.sheetId);
  const matched = rows.filter(r => matchesFlowCondition_(r, flowObj.conditionField, flowObj.conditionOp, flowObj.conditionValue));

  if (matched.length === 0 && flowObj.sendIfEmpty !== true) {
    return {
      status: "skipped",
      flowId: flowObj.id || "",
      flowName: flowName,
      source: source,
      totalScanned: rows.length,
      matchedCount: 0,
      reason: "no_matching_records"
    };
  }

  const nowStr = Utilities.formatDate(new Date(), ss.getSpreadsheetTimeZone() || "America/Sao_Paulo", "dd/MM/yyyy HH:mm");
  const itemsBlock = matched.slice(0, 20).map(r => formatFlowItemLine_(r, source)).join("\n") || "(Nenhum registro correspondente)";
  let msgText = String(flowObj.messageTemplate || "").trim();
  if (!msgText) {
    msgText = `⚡ *${flowName}*\n📅 ${nowStr} • Fonte: ${source} • Registros: ${matched.length}\n\n${itemsBlock}`;
  } else {
    msgText = msgText
      .replace(/\{\{count\}\}|\{\{total\}\}/gi, String(matched.length))
      .replace(/\{\{flowName\}\}|\{\{titulo\}\}/gi, flowName)
      .replace(/\{\{source\}\}/gi, source)
      .replace(/\{\{timestamp\}\}|\{\{data\}\}/gi, nowStr)
      .replace(/\{\{items\}\}/gi, itemsBlock);
  }

  const actionType = String(flowObj.actionType || "google_chat").toLowerCase().trim();
  const chatUrl = String(flowObj.chatWebhookUrl || flowObj.webhookUrl || cfg.slaChatWebhookUrl || "").trim();
  const teamsUrl = String(flowObj.teamsWebhookUrl || cfg.slaTeamsWebhookUrl || "").trim();
  const emailTo = String(flowObj.emailTo || "").trim();
  const emailSubject = String(flowObj.emailSubject || `[Suporte Captação] ${flowName} (${matched.length} registros)`).trim();

  let chatSent = false;
  let teamsSent = false;
  let emailSent = false;
  const errors = [];

  if ((actionType === "google_chat" || actionType === "chat_and_email") && chatUrl) {
    try {
      const resp = UrlFetchApp.fetch(chatUrl, {
        method: "post",
        contentType: "application/json",
        payload: JSON.stringify({ text: msgText }),
        muteHttpExceptions: true
      });
      chatSent = resp.getResponseCode() >= 200 && resp.getResponseCode() < 300;
      if (!chatSent) errors.push("google_chat_http_" + resp.getResponseCode());
    } catch (eC) {
      errors.push("google_chat:" + String(eC));
    }
  }

  if (actionType === "teams" && teamsUrl) {
    try {
      const card = {
        type: "message",
        attachments: [{
          contentType: "application/vnd.microsoft.card.adaptive",
          content: {
            $schema: "http://adaptivecards.io/schemas/adaptive-card.json",
            type: "AdaptiveCard",
            version: "1.4",
            body: [
              { type: "TextBlock", text: `⚡ ${flowName} (${matched.length} registros)`, weight: "Bolder", size: "Medium" },
              { type: "TextBlock", text: msgText, wrap: true }
            ]
          }
        }]
      };
      const respT = UrlFetchApp.fetch(teamsUrl, {
        method: "post",
        contentType: "application/json",
        payload: JSON.stringify(card),
        muteHttpExceptions: true
      });
      teamsSent = respT.getResponseCode() >= 200 && respT.getResponseCode() < 300;
      if (!teamsSent) errors.push("teams_http_" + respT.getResponseCode());
    } catch (eT) {
      errors.push("teams:" + String(eT));
    }
  }

  if ((actionType === "email" || actionType === "chat_and_email") && emailTo) {
    try {
      MailApp.sendEmail({
        to: emailTo,
        subject: emailSubject,
        body: msgText,
        htmlBody: `<div style="font-family:Segoe UI,Arial,sans-serif;font-size:13px;color:#0F172A;line-height:1.5;">${msgText.replace(/\n/g, "<br>")}</div>`
      });
      emailSent = true;
    } catch (eM) {
      errors.push("email:" + String(eM));
    }
  }

  return {
    status: errors.length === 0 ? "success" : "partial",
    flowId: flowObj.id || "",
    flowName: flowName,
    source: source,
    totalScanned: rows.length,
    matchedCount: matched.length,
    actionType: actionType,
    chatSent: chatSent,
    teamsSent: teamsSent,
    emailSent: emailSent,
    errors: errors,
    preview: msgText.slice(0, 400)
  };
}

function executarFluxosCustomizadosAgendados() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const cfg = loadPortalFlowConfig(ss);
  const flows = Array.isArray(cfg.customFlows) ? cfg.customFlows : [];
  const results = [];
  flows.forEach(f => {
    if (f && f.enabled !== false && f.schedule && f.schedule !== "manual") {
      results.push(executarFluxoCustomizado(f, ss));
    }
  });
  return { status: "success", executed: results.length, results: results };
}

function enviarRelatorioIndicadoresPerdasGoogleChat(webhookUrlOverride, sheetIdOverride, teamsWebhookOverride) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const cfg = loadPortalFlowConfig(ss);
  const targetSheetId = String(sheetIdOverride || cfg.indicadoresSheetId || "1qvHsScn-6Qh4ekcVcQa_kxnUYyjAl7UGXtwGlaZzJ9U").trim();
  const webhookUrl = String(webhookUrlOverride || cfg.indicadoresChatWebhookUrl || cfg.slaChatWebhookUrl || "").trim();
  const teamsWebhookUrl = String(teamsWebhookOverride || cfg.indicadoresTeamsWebhookUrl || cfg.slaTeamsWebhookUrl || "").trim();

  const indSs = SpreadsheetApp.openById(targetSheetId);
  const sheet = indSs.getSheets()[0];
  const lastR = sheet.getLastRow();
  if (lastR < 3) {
    return { status: "error", message: "Planilha de Indicadores sem dados a partir da linha 3." };
  }

  const titulo = String(sheet.getRange(1, 1).getValue() || "Indicadores de Perdas de Gravação").trim();
  const allRows = sheet.getRange(3, 1, lastR - 2, 4).getValues();
  const items = [];
  const totalsByEmissora = [];
  let inTable2 = false;

  allRows.forEach(r => {
    const colA = String(r[0] || "").trim();
    const colB = String(r[1] || "").trim();
    const colC = String(r[2] || "").trim();
    const colD = String(r[3] || "").trim();

    if (colA.toLowerCase().includes("total geral")) {
      inTable2 = true;
      return;
    }
    if (inTable2) {
      if (!colA || colA.toLowerCase() === "emissora") return;
      totalsByEmissora.push({ emissora: colA, totalHoras: colB });
      return;
    }
    if (colA || colB) {
      items.push({ praca: colA, emissora: colB, horas: colC, classif: colD });
    }
  });

  const naoAceitaveis = items.filter(it => it.classif.toLowerCase().includes("não") || it.classif.toLowerCase().includes("nao"));
  const lines = items.map((it, idx) => {
    const cLow = it.classif.toLowerCase();
    const icon = (cLow.includes("não") || cLow.includes("nao")) ? "🔴" : (cLow.includes("log") ? "🟡" : "🟢");
    return `${idx + 1}. ${icon} *${it.praca}* (${it.emissora}) — *${it.horas}* [${it.classif}]`;
  });

  const table2Lines = totalsByEmissora.map(t => `• *${t.emissora}:* ${t.totalHoras}h`);
  const legendaLines = [
    "🔴 *Não aceitável* - Ocorreu demora e/ou falta de proatividade",
    "🟢 *Aceitável* - Depende de fatores climaticos ou de terceiros",
    "🟡 *Problemas logísticos* - Atraso na entrega dos materiais e/ou problema administrativo"
  ];

  const msgParts = [
    `📊 *Indicadores de Perdas de Gravação*`,
    `📍 *${titulo}* (${items.length} registros | ${naoAceitaveis.length} Não Aceitáveis)`,
    "",
    lines.join("\n")
  ];
  if (table2Lines.length > 0) {
    msgParts.push("", "📺 *Total Geral / Perda por Emissora*", table2Lines.join("\n"));
  }
  msgParts.push("", "*Legenda de Classificação:*", legendaLines.join("\n"), "", `🔗 https://docs.google.com/spreadsheets/d/${targetSheetId}/edit`);

  let chatSent = false;
  if (webhookUrl) {
    const resp = UrlFetchApp.fetch(webhookUrl, {
      method: "post",
      contentType: "application/json",
      payload: JSON.stringify({ text: msgParts.join("\n") }),
      muteHttpExceptions: true
    });
    chatSent = resp.getResponseCode() >= 200 && resp.getResponseCode() < 300;
  }

  let teamsSent = false;
  if (teamsWebhookUrl) {
    const rowsT1 = items.map(it => ({
      type: "ColumnSet",
      columns: [
        { type: "Column", width: "stretch", items: [{ type: "TextBlock", text: it.praca, wrap: true }] },
        { type: "Column", width: "auto", items: [{ type: "TextBlock", text: it.emissora }] },
        { type: "Column", width: "auto", items: [{ type: "TextBlock", text: it.horas }] },
        { type: "Column", width: "auto", items: [{ type: "TextBlock", text: it.classif, color: it.classif.toLowerCase().includes("não") ? "Attention" : "Good" }] }
      ]
    }));
    const rowsT2 = totalsByEmissora.map(t => ({
      type: "ColumnSet",
      columns: [
        { type: "Column", width: "stretch", items: [{ type: "TextBlock", text: t.emissora }] },
        { type: "Column", width: "auto", items: [{ type: "TextBlock", text: String(t.totalHoras), weight: "Bolder" }] }
      ]
    }));
    const adaptiveCard = {
      type: "message",
      attachments: [{
        contentType: "application/vnd.microsoft.card.adaptive",
        content: {
          $schema: "http://adaptivecards.io/schemas/adaptive-card.json",
          type: "AdaptiveCard",
          version: "1.4",
          body: [
            { type: "TextBlock", text: "📊 Indicadores de Perdas de Gravação", size: "Large", weight: "Bolder" },
            { type: "TextBlock", text: `📍 ${titulo}`, size: "Medium", weight: "Bolder" },
            {
              type: "ColumnSet",
              style: "emphasis",
              columns: [
                { type: "Column", width: "stretch", items: [{ type: "TextBlock", text: "Praça", weight: "Bolder" }] },
                { type: "Column", width: "auto", items: [{ type: "TextBlock", text: "Emissora", weight: "Bolder" }] },
                { type: "Column", width: "auto", items: [{ type: "TextBlock", text: "Horas/Perdas", weight: "Bolder" }] },
                { type: "Column", width: "auto", items: [{ type: "TextBlock", text: "Classificação", weight: "Bolder" }] }
              ]
            },
            ...rowsT1,
            { type: "TextBlock", text: "📺 Total Geral / Perda por Emissora", size: "Medium", weight: "Bolder", spacing: "Medium" },
            {
              type: "ColumnSet",
              style: "emphasis",
              columns: [
                { type: "Column", width: "stretch", items: [{ type: "TextBlock", text: "Emissora", weight: "Bolder" }] },
                { type: "Column", width: "auto", items: [{ type: "TextBlock", text: "Horas/Perdas", weight: "Bolder" }] }
              ]
            },
            ...rowsT2,
            { type: "TextBlock", text: "Legenda de Classificação", size: "Small", isSubtle: true, separator: true, spacing: "Medium" },
            { type: "TextBlock", text: "■ Não aceitável - Ocorreu demora e/ou falta de proatividade", size: "Small", color: "Attention", wrap: true },
            { type: "TextBlock", text: "■ Aceitável - Depende de fatores climaticos ou de terceiros", size: "Small", color: "Good", wrap: true },
            { type: "TextBlock", text: "■ Problemas logísticos - Atraso na entrega dos materiais e/ou problema administrativo", size: "Small", color: "Warning", wrap: true }
          ]
        }
      }]
    };
    const respT = UrlFetchApp.fetch(teamsWebhookUrl, {
      method: "post",
      contentType: "application/json",
      payload: JSON.stringify(adaptiveCard),
      muteHttpExceptions: true
    });
    teamsSent = respT.getResponseCode() >= 200 && respT.getResponseCode() < 300;
  }

  return {
    status: "success",
    title: titulo,
    total: items.length,
    totalsEmissoraCount: totalsByEmissora.length,
    naoAceitaveis: naoAceitaveis.length,
    chatSent: chatSent,
    teamsSent: teamsSent,
    items: items,
    totalsByEmissora: totalsByEmissora
  };
}

function getOrCreatePermissionsSheet(ss) {
  let sheet = ss.getSheetByName("Permissoes_RBAC");
  if (!sheet) {
    sheet = ss.insertSheet("Permissoes_RBAC");
    sheet.getRange(1, 1, 1, PERMISSIONS_HEADERS.length).setValues([PERMISSIONS_HEADERS]);
    sheet.getRange(1, 1, 1, PERMISSIONS_HEADERS.length).setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function getOrCreateAccessRequestsSheet(ss) {
  let sheet = ss.getSheetByName("Solicitacoes_Acesso");
  if (!sheet) {
    sheet = ss.insertSheet("Solicitacoes_Acesso");
    sheet.getRange(1, 1, 1, ACCESS_REQ_HEADERS.length).setValues([ACCESS_REQ_HEADERS]);
    sheet.getRange(1, 1, 1, ACCESS_REQ_HEADERS.length).setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function buildRedmineRowArray(item) {
  return REDMINE_HEADERS_47.map(col => {
    if (col === "Indicadores de Prazos e Etapa") return item["Indicadores de Prazos e Etapa"] || item.IndicadoresDePrazosEEtapa || item.Title || "Timeline de Tarefas";
    if (col === "Criado por") return item["Criado por"] || item.CriadoPor || item.Autor || "";
    if (col === "Modificado por") return item["Modificado por"] || item.ModificadoPor || item.Autor || "";
    if (col === "Logo") return item.Logo || item.Veiculo || "";
    const v = item[col];
    return (v === undefined || v === null) ? "" : v;
  });
}

function doPost(e) {
  try {
    const data = JSON.parse(e.postData.contents);
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    // -1. Manipulação de Permissões RBAC na Nuvem (Portal Web)
    if (data.resource === "permissions") {
      const sheetPerm = getOrCreatePermissionsSheet(ss);
      const itemsList = Array.isArray(data.items) ? data.items : [data.item || data];
      const lastR = sheetPerm.getLastRow();
      const rowByKey = {};
      if (lastR > 1) {
        const existingRows = sheetPerm.getRange(2, 1, lastR - 1, 4).getValues();
        for (let r = 0; r < existingRows.length; r++) {
          const idKey = String(existingRows[r][0] || "").toLowerCase().trim();
          const emailKey = String(existingRows[r][3] || "").toLowerCase().trim();
          if (idKey) rowByKey[idKey] = r + 2;
          if (emailKey && emailKey !== "-") rowByKey[emailKey] = r + 2;
        }
      }
      const nowIso = new Date().toISOString();
      const driveSyncResults = [];
      itemsList.forEach(item => {
        const keyId = String(item.id || item.email || item.name || "").trim();
        const emailVal = String(item.email || "-").trim();
        const rowArr = [
          keyId,
          String(item.name || ""),
          String(item.type || "Usuário"),
          emailVal,
          String(item.sp_role || "Visitante (read)"),
          String(item.google_role || "Leitor"),
          String(item.scope || ""),
          String(item.cargo || item.scope || ""),
          JSON.stringify(item.scope_map || {}),
          nowIso
        ];
        const targetRow = rowByKey[keyId.toLowerCase()] || rowByKey[emailVal.toLowerCase()];
        if (targetRow) {
          sheetPerm.getRange(targetRow, 1, 1, PERMISSIONS_HEADERS.length).setValues([rowArr]);
        } else {
          sheetPerm.appendRow(rowArr);
          rowByKey[keyId.toLowerCase()] = sheetPerm.getLastRow();
        }
        let driveRes = null;
        if (data.skip_drive_sync !== true && emailVal && emailVal.includes("@")) {
          try {
            driveRes = syncUserGoogleDrivePermissions(item, data.drive_sync || null, ss);
            driveSyncResults.push(driveRes);
          } catch (eDrive) {
            driveSyncResults.push({ synced: false, email: emailVal, errors: [String(eDrive)] });
          }
        }
        if (data.notify_email !== false && emailVal && emailVal.includes("@")) {
          try {
            const mailRes = enviarEmailNotificacaoPermissao_(item, driveRes);
            if (driveRes) driveRes.emailNotified = mailRes.sent;
          } catch (eMail) {}
        }
      });
      return ContentService.createTextOutput(JSON.stringify({
        status: "success",
        resource: "permissions",
        total: itemsList.length,
        drive_sync: driveSyncResults
      })).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.8. Sincronização Sob Demanda de Permissões Reais no Google Drive (Pasta + Planilhas)
    if (data.action === "sync_drive_permissions") {
      const resDrive = syncAllUsersGoogleDrivePermissions(data.email || "");
      return ContentService.createTextOutput(JSON.stringify(resDrive)).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.7. Upload Real de Arquivos em Bibliotecas de Documentos (com substituição opcional)
    if (data.action === "upload_drive_file" || data.resource === "drive_uploads") {
      const resUp = handleUploadDriveFile_(data, ss);
      logPortalAudit_(ss, data.uploadedBy || "Equipe", data.actorEmail || "-", data.replaceExisting ? "replace_file" : "upload_file", data.driveName || "Drive", data.fileName || "");
      return ContentService.createTextOutput(JSON.stringify(resUp)).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.68. Criar Nova Pasta / Renomear / Anexo de Lista
    if (data.action === "create_drive_folder") {
      return ContentService.createTextOutput(JSON.stringify(handleCreateDriveFolder_(data, ss))).setMimeType(ContentService.MimeType.JSON);
    }
    if (data.action === "rename_drive_item") {
      return ContentService.createTextOutput(JSON.stringify(handleRenameDriveItem_(data, ss))).setMimeType(ContentService.MimeType.JSON);
    }
    if (data.action === "upload_list_attachment") {
      return ContentService.createTextOutput(JSON.stringify(handleUploadListAttachment_(data, ss))).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.65. Persistência na Nuvem para TODAS as 46 Listas Genéricas
    if (data.resource === "generic_list") {
      const shGen = getOrCreateSheetWithHeaders_(ss, "Listas_Genericas_Sync", GENERIC_LISTS_HEADERS);
      const listName = String(data.listName || "").trim();
      const itemsList = Array.isArray(data.items) ? data.items : [data.item || data];
      const updatedBy = String(data.updatedBy || "Equipe Captação").trim();
      const nowIso = new Date().toISOString();
      const lr = shGen.getLastRow();
      const rowByKey = {};
      if (lr > 1) {
        const existing = shGen.getRange(2, 1, lr - 1, 2).getValues();
        for (let r = 0; r < existing.length; r++) {
          rowByKey[String(existing[r][0]) + "::" + String(existing[r][1])] = r + 2;
        }
      }
      itemsList.forEach(it => {
        const lName = String(it.listName || listName).trim();
        const itemId = String(it.id || it.itemId || ("item_" + Date.now())).trim();
        if (!lName || !itemId) return;
        const rowArr = [lName, itemId, JSON.stringify(it), updatedBy, nowIso, it._deleted ? "SIM" : "NÃO"];
        const k = lName + "::" + itemId;
        if (rowByKey[k]) {
          shGen.getRange(rowByKey[k], 1, 1, GENERIC_LISTS_HEADERS.length).setValues([rowArr]);
        } else {
          shGen.appendRow(rowArr);
          rowByKey[k] = shGen.getLastRow();
        }
      });
      logPortalAudit_(ss, updatedBy, data.actorEmail || "-", "edit_list", listName || "Lista", `${itemsList.length} item(ns) salvo(s)`);
      return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "generic_list", listName: listName, total: itemsList.length })).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.62. Log de Auditoria na Nuvem
    if (data.resource === "audit_log") {
      logPortalAudit_(ss, data.actor || "Admin", data.actorEmail || "-", data.actionType || data.action || "event", data.target || "", data.details || "");
      return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "audit_log" })).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.60. Lixeira Centralizada na Nuvem
    if (data.resource === "recycle_bin") {
      const shBin = getOrCreateSheetWithHeaders_(ss, "Lixeira_Portal", RECYCLE_BIN_HEADERS);
      const binAction = String(data.action || "add").toLowerCase();
      if (binAction === "clear") {
        if (shBin.getLastRow() > 1) shBin.getRange(2, 1, shBin.getLastRow() - 1, RECYCLE_BIN_HEADERS.length).clearContent();
        logPortalAudit_(ss, data.actor || "Admin", data.actorEmail || "-", "empty_recycle_bin", "Lixeira", "Lixeira esvaziada");
        return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "recycle_bin", action: "clear" })).setMimeType(ContentService.MimeType.JSON);
      }
      if (binAction === "restore" && data.id) {
        const lr = shBin.getLastRow();
        if (lr > 1) {
          const ids = shBin.getRange(2, 1, lr - 1, 1).getValues();
          for (let r = 0; r < ids.length; r++) {
            if (String(ids[r][0]) === String(data.id)) {
              shBin.getRange(r + 2, 9).setValue("SIM");
              break;
            }
          }
        }
        logPortalAudit_(ss, data.actor || "Admin", data.actorEmail || "-", "restore_item", "Lixeira", String(data.itemName || data.id));
        return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "recycle_bin", action: "restore", id: data.id })).setMimeType(ContentService.MimeType.JSON);
      }
      const item = data.item || data;
      const binId = String(item.id || ("bin_" + Date.now()));
      shBin.appendRow([
        binId,
        String(item.sourceType || "drive"),
        String(item.sourceName || ""),
        String(item.itemId || ""),
        String(item.itemName || ""),
        JSON.stringify(item.itemData || {}),
        String(item.deletedBy || "Equipe Captação"),
        String(item.deletedAt || new Date().toISOString()),
        "NÃO"
      ]);
      logPortalAudit_(ss, item.deletedBy || "Equipe", data.actorEmail || "-", "delete_item", String(item.sourceName || "Portal"), String(item.itemName || item.itemId || ""));
      return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "recycle_bin", id: binId })).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.5. Manipulação de Solicitações de Acesso na Nuvem (Portal Web)
    if (data.resource === "access_requests") {
      const sheetReq = getOrCreateAccessRequestsSheet(ss);
      const itemsList = Array.isArray(data.items) ? data.items : [data.item || data];
      const lastR = sheetReq.getLastRow();
      const rowById = {};
      if (lastR > 1) {
        const existingIds = sheetReq.getRange(2, 1, lastR - 1, 1).getValues();
        for (let r = 0; r < existingIds.length; r++) {
          const idKey = String(existingIds[r][0] || "").trim();
          if (idKey) rowById[idKey] = r + 2;
        }
      }
      itemsList.forEach(req => {
        const reqId = String(req.id || ("req_" + Date.now())).trim();
        const rowArr = [
          reqId,
          String(req.requesterName || ""),
          String(req.requesterEmail || ""),
          String(req.requesterCurrentRole || ""),
          String(req.scopeId || ""),
          String(req.scopeLabel || ""),
          String(req.requestedLevel || "write"),
          String(req.reason || ""),
          String(req.status || "pending"),
          String(req.createdAt || new Date().toISOString()),
          String(req.reviewedBy || ""),
          String(req.reviewedAt || "")
        ];
        if (rowById[reqId]) {
          sheetReq.getRange(rowById[reqId], 1, 1, ACCESS_REQ_HEADERS.length).setValues([rowArr]);
        } else {
          sheetReq.appendRow(rowArr);
          rowById[reqId] = sheetReq.getLastRow();
        }
      });
      return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "access_requests", total: itemsList.length })).setMimeType(ContentService.MimeType.JSON);
    }

    // -0.2. Manipulação de Configurações do Portal na Nuvem (DEV -> Config. do Site)
    if (data.resource === "site_config") {
      const sheetCfg = getOrCreateSiteConfigSheet(ss);
      const cfgObj = data.config || data.item || {};
      const nowIso = new Date().toISOString();
      const rowArr = ["default", JSON.stringify(cfgObj), nowIso, String(data.updatedBy || "Admin")];
      if (sheetCfg.getLastRow() > 1) {
        sheetCfg.getRange(2, 1, 1, SITE_CONFIG_HEADERS.length).setValues([rowArr]);
      } else {
        sheetCfg.appendRow(rowArr);
      }
      return ContentService.createTextOutput(JSON.stringify({ status: "success", resource: "site_config" })).setMimeType(ContentService.MimeType.JSON);
    }

    // 0. Manipulação da Lista Redmine (API REST PascalCase para PowerShell / Cássio)
    if (data.resource === "redmine") {
      const sheetRed = getOrCreateRedmineSheet(ss);
      const action = String(data.action || "upsert").toLowerCase();
      const itemsList = Array.isArray(data.items) ? data.items : [data.item || data];

      if (action === "replace_all") {
        const lastR = sheetRed.getLastRow();
        if (lastR > 1) {
          sheetRed.getRange(2, 1, lastR - 1, REDMINE_HEADERS_47.length).clearContent();
        }
        if (itemsList.length > 0) {
          const rows = itemsList.map(buildRedmineRowArray);
          sheetRed.getRange(2, 1, rows.length, REDMINE_HEADERS_47.length).setValues(rows);
        }
        return ContentService.createTextOutput(JSON.stringify({
          status: "success",
          resource: "redmine",
          action: "replace_all",
          total: itemsList.length
        })).setMimeType(ContentService.MimeType.JSON);
      }

      const redmineColIdx = 4; // Coluna 4 = Redmine
      const lastR = sheetRed.getLastRow();
      const rowByRedmineId = {};
      if (lastR > 1) {
        const existingKeys = sheetRed.getRange(2, redmineColIdx, lastR - 1, 1).getValues();
        for (let r = 0; r < existingKeys.length; r++) {
          const key = String(existingKeys[r][0] || "").replace(/^#/, "").trim();
          if (key) rowByRedmineId[key] = r + 2;
        }
      }

      let inserted = 0;
      let updated = 0;
      itemsList.forEach(item => {
        const key = String(item.Redmine || "").replace(/^#/, "").trim();
        const rowArr = buildRedmineRowArray(item);
        if (key && rowByRedmineId[key]) {
          sheetRed.getRange(rowByRedmineId[key], 1, 1, REDMINE_HEADERS_47.length).setValues([rowArr]);
          updated++;
        } else {
          sheetRed.appendRow(rowArr);
          inserted++;
        }
      });

      const slaSummary = recalcularSLAsRedmine();

      return ContentService.createTextOutput(JSON.stringify({
        status: "success",
        resource: "redmine",
        action: action,
        inserted: inserted,
        updated: updated,
        slaRecalc: slaSummary
      })).setMimeType(ContentService.MimeType.JSON);
    }

    if (data.action === "recalcular_slas_redmine" || data.resource === "redmine_sla_recalc") {
      const resSla = recalcularSLAsRedmine(data.config || null);
      return ContentService.createTextOutput(JSON.stringify(resSla)).setMimeType(ContentService.MimeType.JSON);
    }

    if (data.action === "send_indicadores_perdas") {
      const resInd = enviarRelatorioIndicadoresPerdasGoogleChat(data.webhook_url, data.sheet_id, data.teams_webhook_url);
      return ContentService.createTextOutput(JSON.stringify(resInd)).setMimeType(ContentService.MimeType.JSON);
    }

    if (data.action === "run_custom_flow") {
      let flowObj = data.flow || null;
      if (!flowObj && data.flow_id) {
        const cfgFlow = loadPortalFlowConfig(ss);
        flowObj = (cfgFlow.customFlows || []).find(f => String(f.id) === String(data.flow_id)) || null;
      }
      const resFlow = flowObj ? executarFluxoCustomizado(flowObj, ss) : { status: "error", message: "Fluxo não encontrado." };
      return ContentService.createTextOutput(JSON.stringify(resFlow)).setMimeType(ContentService.MimeType.JSON);
    }

    // 1. Ação Especial: Disparo da Agenda de Streaming para o Google Chat
    if (data.action === "send_chat_agenda") {
      const resChat = enviarAgendaGoogleChat(data.webhook_url);
      return ContentService.createTextOutput(JSON.stringify(resChat))
        .setMimeType(ContentService.MimeType.JSON);
    }

    // 2. Manipulação da Lista de Ocorrências (API REST + E-mail Automático 1:1 SharePoint)
    if (data.resource === "ocorrencias") {
      let sheetOc = ss.getSheetByName("Painel de Ocorrências");
      if (!sheetOc) {
        sheetOc = ss.insertSheet("Painel de Ocorrências");
        sheetOc.appendRow([
          "ID", "Status", "Criado Em", "Host", "CS", "Veículo",
          "Equipamento", "Tipo de Problema", "Em Recuperação",
          "Gravação Streaming", "Informar Operação", "Ações Executadas",
          "Área Responsável", "Redmine", "Previsão de Resolução", "Criado Por"
        ]);
        sheetOc.getRange(1, 1, 1, 16).setBackground("#0F172A").setFontColor("#FFFFFF").setFontWeight("bold");
        sheetOc.setFrozenRows(1);
      }

      if (data.action === "test_ocorrencia_email") {
        const cfg = loadPortalFlowConfig(ss);
        const mailRes = enviarEmailNovaOcorrencia_(data.item || data, ss, cfg, data.recipients || "");
        return ContentService.createTextOutput(JSON.stringify({
          status: mailRes.sent ? "success" : "warning",
          action: "test_ocorrencia_email",
          email: mailRes
        })).setMimeType(ContentService.MimeType.JSON);
      }

      if (data.action === "insert") {
        const item = data.item || data;
        const newId = String(item.id || sheetOc.getLastRow());
        const criadoEm = item.Criado || formatarDataBR(new Date(), ss);
        const prevRes = item.PrevisaoResolucao || item.Previs_x00e3_o_x0020_de_x0020_Re || "";
        const criadoPor = item.CriadoPor || data.actorName || "Equipe Captação";
        sheetOc.appendRow([
          newId,
          item.Status || "Em andamento",
          criadoEm,
          item.Host || item.HostName || "-",
          item.CS || "01",
          item.Veiculo || "Todos",
          item.Equipamento || "ATRIA",
          item.TipoProblema || "Sem sinal",
          item.EmRecuperacao || "Não",
          item.GravacaoStreaming || "Não",
          item.InformarOperacao ? "SIM" : "NÃO",
          item.AcoesExecutadas || "-",
          item.AreaResponsavel || "N1",
          item.Redmine || "",
          prevRes,
          criadoPor
        ]);
        let mailRes = { sent: false, reason: "disabled" };
        if (data.sendEmail !== false) {
          const cfg = loadPortalFlowConfig(ss);
          if (cfg.ocoEmailEnabled !== false) {
            mailRes = enviarEmailNovaOcorrencia_(
              Object.assign({}, item, { CriadoPor: criadoPor, PrevisaoResolucao: prevRes }),
              ss,
              cfg,
              data.recipients || ""
            );
          }
        }
        return ContentService.createTextOutput(JSON.stringify({
          status: "success",
          action: "insert",
          id: newId,
          email: mailRes,
          message: "Ocorrência inserida com sucesso no Painel de Ocorrências do Google."
        })).setMimeType(ContentService.MimeType.JSON);
      }

      if (data.action === "update" && data.id) {
        const lastR = sheetOc.getLastRow();
        let updated = false;
        const itemUp = data.item || {};
        if (lastR > 1) {
          const ids = sheetOc.getRange(2, 1, lastR - 1, 1).getValues();
          for (let rowIdx = 0; rowIdx < ids.length; rowIdx++) {
            if (String(ids[rowIdx][0]) === String(data.id)) {
              const actualRow = rowIdx + 2;
              if (itemUp.Status) sheetOc.getRange(actualRow, 2).setValue(itemUp.Status);
              if (itemUp.AcoesExecutadas) sheetOc.getRange(actualRow, 12).setValue(itemUp.AcoesExecutadas);
              if (itemUp.AreaResponsavel) sheetOc.getRange(actualRow, 13).setValue(itemUp.AreaResponsavel);
              if (itemUp.Redmine) sheetOc.getRange(actualRow, 14).setValue(itemUp.Redmine);
              if (itemUp.PrevisaoResolucao) sheetOc.getRange(actualRow, 15).setValue(itemUp.PrevisaoResolucao);
              updated = true;
              break;
            }
          }
        }
        let mailRes = { sent: false, reason: "disabled" };
        if (data.sendEmail !== false) {
          const cfg = loadPortalFlowConfig(ss);
          if (cfg.ocoEmailEnabled !== false) {
            const evType = data.eventType || (String(itemUp.Status || "").toLowerCase().includes("conclu") ? "closed" : "updated");
            mailRes = enviarEmailNovaOcorrencia_(
              Object.assign({}, itemUp, { ModificadoPor: itemUp.ModificadoPor || data.actorName || "Equipe Captação" }),
              ss,
              cfg,
              data.recipients || "",
              evType
            );
          }
        }
        return ContentService.createTextOutput(JSON.stringify({
          status: updated ? "success" : "not_found",
          id: data.id,
          updated: updated,
          email: mailRes
        })).setMimeType(ContentService.MimeType.JSON);
      }
    }

    const sheet = ss.getSheetByName("Programação de eventos - Stream") || ss.getActiveSheet();
    
    // Ação: Formatar toda a planilha imediatamente
    if (data.action === "format_all") {
      const formatadas = formatarTodaPlanilha();
      configurarFormatacaoCondicional();
      return ContentService.createTextOutput(JSON.stringify({
        status: "success",
        action: "format_all",
        linhas_formatadas: formatadas
      })).setMimeType(ContentService.MimeType.JSON);
    }
    
    // Suporte para substituição completa em bloco (batch rápido)
    if (data.action === "replace_all" && Array.isArray(data.events)) {
      const lastR = sheet.getLastRow();
      if (lastR > 1) {
        sheet.getRange(2, 1, lastR - 1, 11).clearContent();
      }
      if (data.events.length > 0) {
        const rows = data.events.map(ev => [
          ev.anexos || "",
          ev.mes || "Novembro",
          ev.data || "",
          ev.horario || ev.hora || "",
          ev.campeonato || "CBF - Brasileirão Série A",
          ev.partida || "",
          ev.responsavel || "Cleber BL01 e Backup",
          ev.canal || "Amazon Prime",
          ev.pvid || "",
          ev.status || ev.status_entrega || "Pendente",
          ev.programado || "NÃO"
        ]);
        sheet.getRange(2, 1, rows.length, 11).setValues(rows);
        formatarTodaPlanilha();
        configurarFormatacaoCondicional();
      }
      return ContentService.createTextOutput(JSON.stringify({
        status: "success",
        action: "replace_all",
        total: data.events.length
      })).setMimeType(ContentService.MimeType.JSON);
    }

    const events = data.events || (Array.isArray(data) ? data : [data]);
    let inseridos = 0;
    
    // Obter dados existentes para evitar duplicatas por Partida + Data + Horário + Canal
    const lastRow = sheet.getLastRow();
    const chavesExistentes = new Set();
    if (lastRow > 1) {
      const rows = sheet.getRange(2, 1, lastRow - 1, 11).getValues();
      rows.forEach(r => {
        const dStr = formatarDataBR(r[2], ss).replace(/[^0-9]/g, '');
        const pStr = String(r[5] || "").toLowerCase().replace(/[^a-z0-9]/g, '');
        const hStr = String(r[3] || "").toLowerCase().replace(/[^a-z0-9]/g, '');
        const cStr = String(r[7] || "").toLowerCase().replace(/[^a-z0-9]/g, '');
        const k = `${pStr}_${dStr}_${hStr}_${cStr}`;
        if (k) chavesExistentes.add(k);
      });
    }
    
    const meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
    
    events.forEach(ev => {
      const partida = ev.partida || "";
      const dataStr = formatarDataBR(ev.data || "", ss);
      const horaStr = ev.hora || ev.horario || "";
      const canalStr = ev.canal || "Amazon Prime";
      
      const dClean = dataStr.replace(/[^0-9]/g, '');
      const pClean = String(partida).toLowerCase().replace(/[^a-z0-9]/g, '');
      const hClean = String(horaStr).toLowerCase().replace(/[^a-z0-9]/g, '');
      const cClean = String(canalStr).toLowerCase().replace(/[^a-z0-9]/g, '');
      const chave = `${pClean}_${dClean}_${hClean}_${cClean}`;
      
      if (chavesExistentes.has(chave)) {
        return; // Pula duplicata
      }
      
      let mesStr = ev.mes || "";
      if (!mesStr && dataStr.includes("/")) {
        const partes = dataStr.split("/");
        if (partes.length >= 2) {
          const mIdx = parseInt(partes[1], 10) - 1;
          if (mIdx >= 0 && mIdx < 12) mesStr = meses[mIdx];
        }
      }
      
      let pvidStr = ev.pvid || "";
      if (!pvidStr) {
        const cLow = canalStr.toLowerCase();
        if (cLow.includes("cazé") || cLow.includes("caze")) pvidStr = "CAZETV - PV3623";
        else if (cLow.includes("prime") || cLow.includes("amazon")) pvidStr = "Prime Video - PV3687";
        else if (cLow.includes("netflix")) pvidStr = "Netflix - PV3679";
        else if (cLow.includes("tnt") || cLow.includes("max")) pvidStr = "TNT - 316";
        else pvidStr = `${canalStr} - PVBOX`;
      }
      
      sheet.appendRow([
        "", // 1. Anexos
        mesStr || "Novembro", // 2. Mês
        dataStr, // 3. Data
        horaStr, // 4. Horário
        ev.campeonato || "CBF - Brasileirão Série A", // 5. Campeonato
        partida, // 6. Partida
        ev.responsavel || "Cleber BL01 e Backup", // 7. Responsavel gravação
        canalStr, // 8. Canal de Transmissão
        pvidStr, // 9. PVID TV BOX
        ev.status || ev.status_entrega || "Pendente", // 10. Status de Entrega
        ev.programado || "NÃO" // 11. Programado
      ]);
      
      chavesExistentes.add(chave);
      inseridos++;
    });

    // Se houve novos itens inseridos, reaplica formatação visual completa
    if (inseridos > 0) {
      formatarTodaPlanilha();
    }
    
    return ContentService.createTextOutput(JSON.stringify({
      status: "success",
      total_processados: events.length,
      inseridos: inseridos
    })).setMimeType(ContentService.MimeType.JSON);
    
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({
      status: "error",
      message: err.toString()
    })).setMimeType(ContentService.MimeType.JSON);
  }
}

/**
 * FUNÇÕES DE DISPARO DA AGENDA PARA O GOOGLE CHAT
 * Substitui o antigo fluxo do Power Automate / Teams
 */

function menuEnviarAgendaGoogleChat() {
  const ui = SpreadsheetApp.getUi();
  const props = PropertiesService.getScriptProperties();
  let webhook = props.getProperty("GOOGLE_CHAT_WEBHOOK_URL");

  if (!webhook) {
    const prompt = ui.prompt(
      "Configuração do Google Chat",
      "Cole a URL do Webhook do espaço 'Streaming - Gravações':",
      ui.ButtonSet.OK_CANCEL
    );
    if (prompt.getSelectedButton() === ui.Button.OK) {
      webhook = prompt.getResponseText().trim();
      if (webhook) {
        props.setProperty("GOOGLE_CHAT_WEBHOOK_URL", webhook);
      } else {
        ui.alert("Operação cancelada: Webhook não fornecido.");
        return;
      }
    } else {
      return;
    }
  }

  const res = enviarAgendaGoogleChat(webhook);
  if (res.status === "success") {
    ui.alert("✅ Sucesso!", "A agenda foi postada no grupo 'Streaming - Gravações' do Google Chat!\nHoje: " + res.hoje + " jogo(s)\nAmanhã: " + res.amanha + " jogo(s)", ui.ButtonSet.OK);
  } else {
    ui.alert("❌ Erro", "Falha ao disparar para o Google Chat: " + (res.body || res.message), ui.ButtonSet.OK);
  }
}

function configurarDisparoDiarioAgenda() {
  const triggers = ScriptApp.getProjectTriggers();
  triggers.forEach(t => {
    if (t.getHandlerFunction() === "enviarAgendaGoogleChat") {
      ScriptApp.deleteTrigger(t);
    }
  });

  ScriptApp.newTrigger("enviarAgendaGoogleChat")
    .timeBased()
    .everyDays(1)
    .atHour(9)
    .create();

  try {
    SpreadsheetApp.getUi().alert("⏰ Gatilho Ativado", "O disparo diário automático da Agenda de Transmissões foi agendado para rodar todos os dias às 09:00 no Google Chat!", SpreadsheetApp.getUi().ButtonSet.OK);
  } catch(e) {}
}

function enviarAgendaGoogleChat(webhookUrl) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Programação de eventos - Stream") || ss.getActiveSheet();
  const lastRow = sheet.getLastRow();
  if (lastRow < 2) {
    return { status: "empty", message: "Nenhum evento na planilha." };
  }

  const tz = ss.getSpreadsheetTimeZone() || "America/Sao_Paulo";
  const hoje = new Date();
  const amanha = new Date(hoje.getTime() + 24 * 60 * 60 * 1000);

  const hojeStr = Utilities.formatDate(hoje, tz, "dd/MM/yyyy");
  const amanhaStr = Utilities.formatDate(amanha, tz, "dd/MM/yyyy");

  const values = sheet.getRange(2, 1, lastRow - 1, 11).getValues();
  const jogosHoje = [];
  const jogosAmanha = [];

  for (let i = 0; i < values.length; i++) {
    const row = values[i];
    const dataCell = formatarDataBR(row[2], ss);
    const ev = {
      partida: String(row[5] || "").trim(),
      horario: String(row[3] || "").trim(),
      responsavel: String(row[6] || "Marcos BL01 e Backup").trim(),
      canal: String(row[7] || "").trim(),
      pvid: String(row[8] || (row[7] ? row[7] + " - TV BOX" : "")).trim()
    };
    if (dataCell === hojeStr) {
      jogosHoje.push(ev);
    } else if (dataCell === amanhaStr) {
      jogosAmanha.push(ev);
    }
  }

  const url = webhookUrl || PropertiesService.getScriptProperties().getProperty("GOOGLE_CHAT_WEBHOOK_URL");
  if (!url) {
    return { status: "missing_webhook", message: "Webhook do Google Chat não configurado." };
  }

  const payload = montarCardAgendaGoogleChat(hojeStr, jogosHoje, amanhaStr, jogosAmanha);
  const options = {
    method: "post",
    contentType: "application/json; charset=UTF-8",
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  };

  const response = UrlFetchApp.fetch(url, options);
  return {
    status: response.getResponseCode() === 200 ? "success" : "error",
    code: response.getResponseCode(),
    body: response.getContentText(),
    hoje: jogosHoje.length,
    amanha: jogosAmanha.length
  };
}

function montarCardAgendaGoogleChat(hojeStr, jogosHoje, amanhaStr, jogosAmanha) {
  const sections = [];

  // Seção Hoje
  const widgetsHoje = [];
  if (jogosHoje.length === 0) {
    widgetsHoje.push({
      decoratedText: {
        text: "<i>Nenhuma transmissão programada para hoje.</i>"
      }
    });
  } else {
    jogosHoje.forEach(j => {
      widgetsHoje.push({
        decoratedText: {
          topLabel: (j.horario || "--:--") + " • " + j.responsavel,
          text: "<b>" + j.partida + "</b>",
          bottomLabel: "📺 " + j.pvid,
          wrapText: true
        }
      });
    });
  }
  sections.push({
    header: "Hoje - " + hojeStr,
    widgets: widgetsHoje
  });

  // Seção Amanhã
  const widgetsAmanha = [];
  if (jogosAmanha.length === 0) {
    widgetsAmanha.push({
      decoratedText: {
        text: "<i>Nenhuma transmissão programada para amanhã.</i>"
      }
    });
  } else {
    jogosAmanha.forEach(j => {
      widgetsAmanha.push({
        decoratedText: {
          topLabel: (j.horario || "--:--") + " • " + j.responsavel,
          text: "<b>" + j.partida + "</b>",
          bottomLabel: "📺 " + j.pvid,
          wrapText: true
        }
      });
    });
  }
  sections.push({
    header: "Amanhã - " + amanhaStr,
    widgets: widgetsAmanha
  });

  return {
    cardsV2: [
      {
        cardId: "agenda-streaming-" + hojeStr.replace(/\//g, "-"),
        card: {
          header: {
            title: "Agenda de Transmissões",
            subtitle: "Programação de jogos de hoje e amanhã",
            imageUrl: "https://fonts.gstatic.com/s/i/short-term/release/googlestyles/sports_soccer/default/48px.png",
            imageType: "CIRCLE"
          },
          sections: sections
        }
      }
    ]
  };
}

function doGet(e) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();

  // 0.5. Consulta de Permissões RBAC na Nuvem
  if (e && e.parameter && e.parameter.resource === "permissions") {
    const sheetPerm = getOrCreatePermissionsSheet(ss);
    const lastPermRow = sheetPerm.getLastRow();
    if (lastPermRow < 2) {
      return ContentService.createTextOutput(JSON.stringify({ status: "success", items: [] })).setMimeType(ContentService.MimeType.JSON);
    }
    const valsPerm = sheetPerm.getRange(2, 1, lastPermRow - 1, PERMISSIONS_HEADERS.length).getValues();
    const permItems = valsPerm.map(r => {
      let parsedMap = {};
      try { parsedMap = JSON.parse(r[8] || "{}"); } catch (err) {}
      return {
        id: String(r[0] || ""),
        name: String(r[1] || ""),
        type: String(r[2] || "Usuário"),
        email: String(r[3] || "-"),
        sp_role: String(r[4] || "Visitante (read)"),
        google_role: String(r[5] || "Leitor"),
        scope: String(r[6] || ""),
        cargo: String(r[7] || ""),
        scope_map: parsedMap,
        updated_at: String(r[9] || "")
      };
    }).filter(p => p.id || p.name);
    return ContentService.createTextOutput(JSON.stringify({ status: "success", items: permItems })).setMimeType(ContentService.MimeType.JSON);
  }

  // 0.6. Consulta de Solicitações de Acesso na Nuvem
  if (e && e.parameter && e.parameter.resource === "access_requests") {
    const sheetReq = getOrCreateAccessRequestsSheet(ss);
    const lastReqRow = sheetReq.getLastRow();
    if (lastReqRow < 2) {
      return ContentService.createTextOutput(JSON.stringify({ status: "success", items: [] })).setMimeType(ContentService.MimeType.JSON);
    }
    const valsReq = sheetReq.getRange(2, 1, lastReqRow - 1, ACCESS_REQ_HEADERS.length).getValues();
    const reqItems = valsReq.map(r => ({
      id: String(r[0] || ""),
      requesterName: String(r[1] || ""),
      requesterEmail: String(r[2] || ""),
      requesterCurrentRole: String(r[3] || ""),
      scopeId: String(r[4] || ""),
      scopeLabel: String(r[5] || ""),
      requestedLevel: String(r[6] || "write"),
      reason: String(r[7] || ""),
      status: String(r[8] || "pending"),
      createdAt: String(r[9] || ""),
      reviewedBy: String(r[10] || ""),
      reviewedAt: String(r[11] || "")
    })).filter(r => r.id);
    return ContentService.createTextOutput(JSON.stringify({ status: "success", items: reqItems })).setMimeType(ContentService.MimeType.JSON);
  }

  // 0.7. Consulta de Configurações do Portal na Nuvem
  if (e && e.parameter && e.parameter.resource === "site_config") {
    const sheetCfg = getOrCreateSiteConfigSheet(ss);
    if (sheetCfg.getLastRow() < 2) {
      return ContentService.createTextOutput(JSON.stringify({ status: "success", config: null })).setMimeType(ContentService.MimeType.JSON);
    }
    const rawJson = sheetCfg.getRange(2, 2).getValue();
    let cfg = null;
    try { cfg = JSON.parse(rawJson || "{}"); } catch (err) {}
    return ContentService.createTextOutput(JSON.stringify({ status: "success", config: cfg })).setMimeType(ContentService.MimeType.JSON);
  }

  // 0.8. Consulta de Arquivos Enviados via Upload nas Bibliotecas de Documentos
  if (e && e.parameter && e.parameter.resource === "drive_uploads") {
    const sheetUp = getOrCreateDriveUploadsSheet(ss);
    const lastUpRow = sheetUp.getLastRow();
    if (lastUpRow < 2) {
      return ContentService.createTextOutput(JSON.stringify({ status: "success", items: [] })).setMimeType(ContentService.MimeType.JSON);
    }
    const valsUp = sheetUp.getRange(2, 1, lastUpRow - 1, DRIVE_UPLOADS_HEADERS.length).getValues();
    const upItems = valsUp.map(r => ({
      id: String(r[0] || ""),
      driveName: String(r[1] || ""),
      folderPath: String(r[2] || ""),
      name: String(r[3] || ""),
      extension: String(r[4] || ""),
      size: Number(r[5] || 0),
      webUrl: String(r[6] || ""),
      lastModifiedBy: String(r[7] || "Equipe Captação"),
      lastModifiedDateTime: String(r[8] || "")
    })).filter(it => it.name);
    return ContentService.createTextOutput(JSON.stringify({ status: "success", items: upItems })).setMimeType(ContentService.MimeType.JSON);
  }

  // 0.85. Consulta de Todas as 46 Listas Genéricas Salvas na Nuvem
  if (e && e.parameter && e.parameter.resource === "generic_list") {
    const shGen = getOrCreateSheetWithHeaders_(ss, "Listas_Genericas_Sync", GENERIC_LISTS_HEADERS);
    const lr = shGen.getLastRow();
    if (lr < 2) return ContentService.createTextOutput(JSON.stringify({ status: "success", items: [] })).setMimeType(ContentService.MimeType.JSON);
    const vals = shGen.getRange(2, 1, lr - 1, GENERIC_LISTS_HEADERS.length).getValues();
    const filterList = String(e.parameter.listName || "").trim();
    const out = [];
    vals.forEach(r => {
      const lName = String(r[0] || "").trim();
      if (!lName) return;
      if (filterList && lName !== filterList) return;
      let parsed = {};
      try { parsed = JSON.parse(r[2] || "{}"); } catch (err) {}
      out.push({ listName: lName, itemId: String(r[1] || ""), item: parsed, updatedBy: String(r[3] || ""), updatedAt: String(r[4] || ""), deleted: String(r[5] || "") === "SIM" });
    });
    return ContentService.createTextOutput(JSON.stringify({ status: "success", items: out })).setMimeType(ContentService.MimeType.JSON);
  }

  // 0.87. Consulta do Log de Auditoria na Nuvem
  if (e && e.parameter && e.parameter.resource === "audit_log") {
    const shAud = getOrCreateSheetWithHeaders_(ss, "Auditoria_Portal", AUDIT_LOG_HEADERS);
    const lr = shAud.getLastRow();
    if (lr < 2) return ContentService.createTextOutput(JSON.stringify({ status: "success", items: [] })).setMimeType(ContentService.MimeType.JSON);
    const startRow = Math.max(2, lr - 299);
    const vals = shAud.getRange(startRow, 1, lr - startRow + 1, AUDIT_LOG_HEADERS.length).getValues();
    const out = vals.map(r => ({
      id: String(r[0] || ""), timestamp: String(r[1] || ""), actor: String(r[2] || ""),
      actorEmail: String(r[3] || ""), action: String(r[4] || ""), target: String(r[5] || ""), details: String(r[6] || "")
    })).filter(x => x.id).reverse();
    return ContentService.createTextOutput(JSON.stringify({ status: "success", items: out })).setMimeType(ContentService.MimeType.JSON);
  }

  // 0.89. Consulta da Lixeira Centralizada na Nuvem
  if (e && e.parameter && e.parameter.resource === "recycle_bin") {
    const shBin = getOrCreateSheetWithHeaders_(ss, "Lixeira_Portal", RECYCLE_BIN_HEADERS);
    const lr = shBin.getLastRow();
    if (lr < 2) return ContentService.createTextOutput(JSON.stringify({ status: "success", items: [] })).setMimeType(ContentService.MimeType.JSON);
    const vals = shBin.getRange(2, 1, lr - 1, RECYCLE_BIN_HEADERS.length).getValues();
    const out = vals.map(r => {
      let dataObj = {};
      try { dataObj = JSON.parse(r[5] || "{}"); } catch (err) {}
      return {
        id: String(r[0] || ""), sourceType: String(r[1] || "drive"), sourceName: String(r[2] || ""),
        itemId: String(r[3] || ""), itemName: String(r[4] || ""), itemData: dataObj,
        deletedBy: String(r[6] || ""), deletedAt: String(r[7] || ""), restored: String(r[8] || "") === "SIM"
      };
    }).filter(x => x.id && !x.restored).reverse();
    return ContentService.createTextOutput(JSON.stringify({ status: "success", items: out })).setMimeType(ContentService.MimeType.JSON);
  }

  // 1. Ação Especial: Disparo ou consulta da Agenda do Google Chat via GET
  if (e && e.parameter && e.parameter.action === "send_chat_agenda") {
    const resChat = enviarAgendaGoogleChat(e.parameter.webhook_url);
    return ContentService.createTextOutput(JSON.stringify(resChat)).setMimeType(ContentService.MimeType.JSON);
  }

  // 1.2. Recálculo sob demanda dos SLAs do Redmine (substitui fluxos Power Automate)
  if (e && e.parameter && e.parameter.action === "recalcular_slas_redmine") {
    const resSla = recalcularSLAsRedmine();
    return ContentService.createTextOutput(JSON.stringify(resSla)).setMimeType(ContentService.MimeType.JSON);
  }

  // 1.3. Disparo manual do Relatório de Indicadores de Perdas de Gravação (substitui "Botão - Relatório Indicadores")
  if (e && e.parameter && e.parameter.action === "send_indicadores_perdas") {
    const resInd = enviarRelatorioIndicadoresPerdasGoogleChat(e.parameter.webhook_url, e.parameter.sheet_id, e.parameter.teams_webhook_url);
    return ContentService.createTextOutput(JSON.stringify(resInd)).setMimeType(ContentService.MimeType.JSON);
  }

  // 1.4. Sincronização sob demanda das Permissões Reais no Google Drive (via GET)
  if (e && e.parameter && e.parameter.action === "sync_drive_permissions") {
    const resDrive = syncAllUsersGoogleDrivePermissions(e.parameter.email || "");
    return ContentService.createTextOutput(JSON.stringify(resDrive)).setMimeType(ContentService.MimeType.JSON);
  }

  // 1.45. Execução sob demanda de Fluxo Customizado (via GET)
  if (e && e.parameter && e.parameter.action === "run_custom_flow") {
    let flowObj = null;
    if (e.parameter.flow_json) {
      try { flowObj = JSON.parse(e.parameter.flow_json); } catch (errF) {}
    } else if (e.parameter.flow_id) {
      const cfgFlow = loadPortalFlowConfig(ss);
      flowObj = (cfgFlow.customFlows || []).find(f => String(f.id) === String(e.parameter.flow_id)) || null;
    }
    const resFlow = flowObj ? executarFluxoCustomizado(flowObj, ss) : { status: "error", message: "Fluxo não encontrado." };
    return ContentService.createTextOutput(JSON.stringify(resFlow)).setMimeType(ContentService.MimeType.JSON);
  }

  // 1.5. Consulta da Lista Redmine (47 Colunas PascalCase - API REST PowerShell / Cássio)
  if (e && e.parameter && e.parameter.resource === "redmine") {
    const sheetRed = getOrCreateRedmineSheet(ss);
    const lastRedRow = sheetRed.getLastRow();
    if (lastRedRow < 2) {
      return ContentService.createTextOutput(JSON.stringify([])).setMimeType(ContentService.MimeType.JSON);
    }
    const valsRed = sheetRed.getRange(2, 1, lastRedRow - 1, REDMINE_HEADERS_47.length).getValues();
    let redItems = valsRed.map(r => {
      const obj = {};
      REDMINE_HEADERS_47.forEach((h, idx) => { obj[h] = r[idx]; });
      return obj;
    });
    if (e.parameter.redmine) {
      const targetId = String(e.parameter.redmine).replace(/^#/, "").trim();
      redItems = redItems.filter(it => String(it.Redmine || "").replace(/^#/, "").trim() === targetId);
    }
    if (e.parameter.status) {
      redItems = redItems.filter(it => String(it.RedmineStatus || "").toLowerCase().includes(e.parameter.status.toLowerCase()));
    }
    if (e.parameter.praca) {
      redItems = redItems.filter(it => String(it.Praca || "").toLowerCase().includes(e.parameter.praca.toLowerCase()));
    }
    if (e.parameter.mes) {
      redItems = redItems.filter(it => String(it.MesReferencia || "").toLowerCase() === e.parameter.mes.toLowerCase());
    }
    return ContentService.createTextOutput(JSON.stringify(redItems)).setMimeType(ContentService.MimeType.JSON);
  }

  // 2. Consulta de Ocorrências (API REST para PowerShell / Cássio)
  if (e && e.parameter && e.parameter.resource === "ocorrencias") {
    const sheetOc = ss.getSheetByName("Painel de Ocorrências");
    if (!sheetOc || sheetOc.getLastRow() < 2) {
      return ContentService.createTextOutput(JSON.stringify([])).setMimeType(ContentService.MimeType.JSON);
    }
    const vals = sheetOc.getRange(2, 1, sheetOc.getLastRow() - 1, 14).getValues();
    let ocs = vals.map(r => ({
      id: String(r[0]),
      Status: r[1],
      Criado: r[2],
      Host: r[3],
      CS: r[4],
      Veiculo: r[5],
      Equipamento: r[6],
      TipoProblema: r[7],
      EmRecuperacao: r[8],
      GravacaoStreaming: r[9],
      InformarOperacao: r[10] === "SIM",
      AcoesExecutadas: r[11],
      AreaResponsavel: r[12],
      Redmine: r[13]
    }));

    if (e.parameter.status) {
      ocs = ocs.filter(o => String(o.Status).toLowerCase() === e.parameter.status.toLowerCase());
    }
    if (e.parameter.host) {
      ocs = ocs.filter(o => String(o.Host).toLowerCase().includes(e.parameter.host.toLowerCase()));
    }
    return ContentService.createTextOutput(JSON.stringify(ocs)).setMimeType(ContentService.MimeType.JSON);
  }

  const sheet = ss.getSheetByName("Programação de eventos - Stream") || ss.getActiveSheet();
  const lastRow = sheet.getLastRow();
  
  let results = [];
  if (lastRow > 1) {
    const values = sheet.getRange(2, 1, lastRow - 1, 11).getValues();
    results = values.map(r => ({
      anexos: r[0],
      mes: r[1],
      data: formatarDataBR(r[2], ss),
      horario: r[3],
      campeonato: r[4],
      partida: r[5],
      responsavel: r[6],
      canal: r[7],
      pvid: r[8],
      status_entrega: r[9],
      programado: r[10]
    }));
  }
  
  // Se chamado com ?format=json ou ?api=1, retorna JSON puro para o Monitor_Esportes ou PowerShell
  if (e && e.parameter && (e.parameter.format === 'json' || e.parameter.api === '1' || e.parameter.resource === 'streaming')) {
    return ContentService.createTextOutput(JSON.stringify(results)).setMimeType(ContentService.MimeType.JSON);
  }
  
  // Caso contrário, gera a Página Web Oficial interativa
  const htmlContent = renderWebPage(results);
  return HtmlService.createHtmlOutput(htmlContent)
    .setTitle("Programação de Eventos - Streaming | Suporte Captação")
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL)
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function renderWebPage(events) {
  const jsonString = JSON.stringify(events);
  
  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <title>Programação de Eventos - Streaming</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Segoe+UI:wght@400;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --sp-header-bg: #F8FAFC;
      --sp-border: #E2E8F0;
      --sp-row-bg: #FFFBEB;
      --sp-text: #1E293B;
      --sp-caze-bg: #DCFCE7;
      --sp-caze-txt: #166534;
      --sp-prime-bg: #00509E;
      --sp-prime-txt: #FFFFFF;
      --sp-netflix-bg: #7F4F24;
      --sp-netflix-txt: #FFFFFF;
      --sp-tnt-bg: #6B21A8;
      --sp-tnt-txt: #FFFFFF;
      --sp-dazn-bg: #0F172A;
      --sp-dazn-txt: #F8FAFC;
      --sp-pvid-bg: #0D5C75;
      --sp-pvid-txt: #FFFFFF;
      --sp-pend-bg: #FEF3C7;
      --sp-pend-txt: #92400E;
      --sp-exib-bg: #DCFCE7;
      --sp-exib-txt: #166534;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif;
      background: #F1F5F9;
      color: var(--sp-text);
      padding: 16px;
    }
    .container {
      max-width: 1400px;
      margin: 0 auto;
      background: #FFFFFF;
      border-radius: 12px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.06);
      overflow: hidden;
      border: 1px solid var(--sp-border);
    }
    .header-bar {
      background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
      color: #FFFFFF;
      padding: 20px 24px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
    }
    .header-title h1 {
      font-size: 20px;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    .header-title p {
      font-size: 13px;
      color: #94A3B8;
      margin-top: 4px;
    }
    .stats-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .stat-pill {
      background: rgba(255,255,255,0.1);
      padding: 6px 14px;
      border-radius: 20px;
      font-size: 12px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .controls-bar {
      background: #FFFFFF;
      padding: 16px 24px;
      border-bottom: 1px solid var(--sp-border);
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
    }
    .search-box {
      flex: 1;
      min-width: 260px;
      position: relative;
    }
    .search-input {
      width: 100%;
      padding: 10px 16px 10px 38px;
      border-radius: 8px;
      border: 1px solid #CBD5E1;
      font-size: 14px;
      outline: none;
      transition: all 0.2s;
    }
    .search-input:focus {
      border-color: #2563EB;
      box-shadow: 0 0 0 3px rgba(37,99,235,0.15);
    }
    .search-icon {
      position: absolute;
      left: 12px;
      top: 50%;
      transform: translateY(-50%);
      color: #94A3B8;
      font-size: 15px;
    }
    .filter-group {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .filter-select {
      padding: 9px 14px;
      border-radius: 8px;
      border: 1px solid #CBD5E1;
      font-size: 13px;
      background: #FFFFFF;
      font-weight: 500;
      cursor: pointer;
      outline: none;
    }
    .btn-action {
      background: #0284C7;
      color: #FFFFFF;
      border: none;
      padding: 9px 16px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 0.2s;
    }
    .btn-action:hover { background: #0369A1; }
    .table-wrapper {
      overflow-x: auto;
      max-height: 75vh;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      text-align: left;
      font-size: 13px;
    }
    thead th {
      background: var(--sp-header-bg);
      color: #475569;
      font-weight: 700;
      padding: 12px 14px;
      border-bottom: 2px solid #CBD5E1;
      border-right: 1px solid var(--sp-border);
      position: sticky;
      top: 0;
      z-index: 10;
      white-space: nowrap;
    }
    tbody tr {
      background: var(--sp-row-bg);
      border-bottom: 1px solid var(--sp-border);
      transition: background 0.15s;
    }
    tbody tr:hover {
      background: #FEF3C7;
    }
    tbody td {
      padding: 10px 14px;
      border-right: 1px solid var(--sp-border);
      vertical-align: middle;
      white-space: nowrap;
    }
    .td-center { text-align: center; }
    .partida-cell {
      font-weight: 700;
      color: #166534;
      white-space: normal;
      min-width: 220px;
    }
    .badge {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 12px;
      font-size: 11px;
      font-weight: 700;
      text-align: center;
      letter-spacing: 0.02em;
    }
    .badge-caze { background: var(--sp-caze-bg); color: var(--sp-caze-txt); }
    .badge-prime { background: var(--sp-prime-bg); color: var(--sp-prime-txt); }
    .badge-netflix { background: var(--sp-netflix-bg); color: var(--sp-netflix-txt); }
    .badge-tnt { background: var(--sp-tnt-bg); color: var(--sp-tnt-txt); }
    .badge-dazn { background: var(--sp-dazn-bg); color: var(--sp-dazn-txt); }
    .badge-record { background: #1E40AF; color: #FFFFFF; }
    .badge-sportv { background: #1E3A8A; color: #FFFFFF; }
    .badge-disney { background: #1E293B; color: #FFFFFF; }
    .badge-paramount { background: #0284C7; color: #FFFFFF; }
    .badge-globo { background: #E11D48; color: #FFFFFF; }
    .badge-default { background: #334155; color: #FFFFFF; }
    .badge-pvid { background: var(--sp-pvid-bg); color: var(--sp-pvid-txt); font-family: monospace; font-size: 11px; }
    .badge-pendente { background: var(--sp-pend-bg); color: var(--sp-pend-txt); }
    .badge-exibido { background: var(--sp-exib-bg); color: var(--sp-exib-txt); }
    .badge-nao-exibido { background: #FEE2E2; color: #991B1B; }
    .footer-bar {
      padding: 12px 24px;
      background: #F8FAFC;
      border-top: 1px solid var(--sp-border);
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      color: #64748B;
      flex-wrap: wrap;
      gap: 8px;
    }
    @media (max-width: 768px) {
      body { padding: 8px; }
      .header-bar { padding: 14px 16px; }
      .controls-bar { padding: 12px 16px; }
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header-bar">
      <div class="header-title">
        <h1>⚽ Suporte Captação - Programação de Eventos (Streaming)</h1>
        <p>Espelho Web Oficial em Tempo Real | Sincronizado com SharePoint e Monitor de Esportes</p>
      </div>
      <div class="stats-bar">
        <div class="stat-pill">Total: <span id="count-total">0</span></div>
        <div class="stat-pill" style="background:#166534;">Cazé TV: <span id="count-caze">0</span></div>
        <div class="stat-pill" style="background:#00509E;">Amazon Prime: <span id="count-prime">0</span></div>
        <div class="stat-pill" style="background:#7F4F24;">Netflix: <span id="count-netflix">0</span></div>
      </div>
    </div>
    
    <div class="controls-bar">
      <div class="search-box">
        <span class="search-icon">🔍</span>
        <input type="text" id="search-input" class="search-input" placeholder="Pesquisar por time, partida, campeonato, canal ou data...">
      </div>
      <div class="filter-group">
        <select id="filter-canal" class="filter-select">
          <option value="">Todos os Canais</option>
          <option value="Cazé TV">Cazé TV</option>
          <option value="Amazon Prime">Amazon Prime</option>
          <option value="Netflix">Netflix</option>
          <option value="TNT">TNT / Max</option>
          <option value="dazn">DAZN</option>
        </select>
        <select id="filter-status" class="filter-select">
          <option value="">Todos os Status</option>
          <option value="Pendente">Pendente</option>
          <option value="Exibido">Exibido</option>
          <option value="Não Exibido">Não Exibido</option>
        </select>
        <button class="btn-action" onclick="window.print()">🖨️ Imprimir</button>
      </div>
    </div>
    
    <div class="table-wrapper">
      <table>
        <thead>
          <tr>
            <th class="td-center">#</th>
            <th class="td-center">Mês</th>
            <th class="td-center">Data</th>
            <th class="td-center">Horário</th>
            <th>Campeonato</th>
            <th>Partida</th>
            <th>Responsável Gravação</th>
            <th class="td-center">Canal de Transmissão</th>
            <th class="td-center">PVID TV BOX</th>
            <th class="td-center">Status de Entrega</th>
            <th class="td-center">Programado</th>
          </tr>
        </thead>
        <tbody id="table-body">
          <!-- Linhas renderizadas via Javascript -->
        </tbody>
      </table>
    </div>
    
    <div class="footer-bar">
      <div>Mostrando <b id="count-showing">0</b> eventos filtrados</div>
      <div>Atualização Automática Conectada via Google Apps Script & Monitor de Esportes</div>
    </div>
  </div>

  <script>
    const allEvents = ${jsonString};
    
    function getChannelBadge(canal) {
      const c = String(canal || "").toLowerCase();
      if (c.includes("cazé") || c.includes("caze")) return '<span class="badge badge-caze">' + canal + '</span>';
      if (c.includes("prime") || c.includes("amazon")) return '<span class="badge badge-prime">' + canal + '</span>';
      if (c.includes("netflix")) return '<span class="badge badge-netflix">' + canal + '</span>';
      if (c.includes("tnt") || c.includes("max") || c.includes("hbo")) return '<span class="badge badge-tnt">' + canal + '</span>';
      if (c.includes("dazn")) return '<span class="badge badge-dazn">' + canal + '</span>';
      if (c.includes("record")) return '<span class="badge badge-record">' + canal + '</span>';
      if (c.includes("sport") || c.includes("premiere")) return '<span class="badge badge-sportv">' + canal + '</span>';
      if (c.includes("disney")) return '<span class="badge badge-disney">' + canal + '</span>';
      if (c.includes("paramount")) return '<span class="badge badge-paramount">' + canal + '</span>';
      if (c.includes("globo") || c.includes("ge")) return '<span class="badge badge-globo">' + canal + '</span>';
      return '<span class="badge badge-default">' + (canal || "-") + '</span>';
    }

    function getStatusBadge(status) {
      const s = String(status || "").toLowerCase();
      if (s.includes("exibido") && !s.includes("não")) return '<span class="badge badge-exibido">' + status + '</span>';
      if (s.includes("não") || s.includes("nao") || s.includes("cancelado")) return '<span class="badge badge-nao-exibido">' + status + '</span>';
      return '<span class="badge badge-pendente">' + (status || "Pendente") + '</span>';
    }

    function renderTable() {
      const q = document.getElementById("search-input").value.toLowerCase();
      const fCanal = document.getElementById("filter-canal").value.toLowerCase();
      const fStatus = document.getElementById("filter-status").value.toLowerCase();
      
      const tbody = document.getElementById("table-body");
      tbody.innerHTML = "";
      
      let count = 0;
      let cazeCount = 0;
      let primeCount = 0;
      let netflixCount = 0;
      
      allEvents.forEach((ev, idx) => {
        const cStr = String(ev.canal || "").toLowerCase();
        if (cStr.includes("cazé") || cStr.includes("caze")) cazeCount++;
        if (cStr.includes("prime") || cStr.includes("amazon")) primeCount++;
        if (cStr.includes("netflix")) netflixCount++;
        
        // Filtros
        if (fCanal && !cStr.includes(fCanal)) return;
        if (fStatus && !String(ev.status_entrega || "").toLowerCase().includes(fStatus)) return;
        
        // Busca
        if (q) {
          const fullText = (
            ev.partida + " " + ev.campeonato + " " + ev.data + " " +
            ev.canal + " " + ev.responsavel + " " + ev.pvid
          ).toLowerCase();
          if (!fullText.includes(q)) return;
        }
        
        count++;
        const tr = document.createElement("tr");
        tr.innerHTML = \`
          <td class="td-center" style="color:#64748B; font-weight:600;">\${count}</td>
          <td class="td-center">\${ev.mes || '-'}</td>
          <td class="td-center" style="font-weight:600;">\${ev.data || '-'}</td>
          <td class="td-center">\${ev.horario || '-'}</td>
          <td>\${ev.campeonato || '-'}</td>
          <td class="partida-cell">\${ev.partida || '-'}</td>
          <td>\${ev.responsavel || '-'}</td>
          <td class="td-center">\${getChannelBadge(ev.canal)}</td>
          <td class="td-center"><span class="badge badge-pvid">\${ev.pvid || '-'}</span></td>
          <td class="td-center">\${getStatusBadge(ev.status_entrega)}</td>
          <td class="td-center">\${ev.programado || 'NÃO'}</td>
        \`;
        tbody.appendChild(tr);
      });
      
      document.getElementById("count-total").innerText = allEvents.length;
      document.getElementById("count-caze").innerText = cazeCount;
      document.getElementById("count-prime").innerText = primeCount;
      document.getElementById("count-netflix").innerText = netflixCount;
      document.getElementById("count-showing").innerText = count;
    }

    document.getElementById("search-input").addEventListener("input", renderTable);
    document.getElementById("filter-canal").addEventListener("change", renderTable);
    document.getElementById("filter-status").addEventListener("change", renderTable);

    renderTable();
  </script>
</body>
</html>`;
}
