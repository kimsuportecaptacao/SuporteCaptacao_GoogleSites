# -*- coding: utf-8 -*-
"""
Sincroniza documentos Word (.docx/.doc), PowerPoint (.pptx/.ppt) e PDF (.pdf não-relatórios)
do SharePoint para o Google Drive corporativo (@ibope.com) via Apps Script (upload_drive_file),
preservando a hierarquia exata de pastas (driveName/folderPath) e atualizando
config/google_drive_links.json para abertura direta com salvamento automático no diretório.
"""
import argparse
import base64
import json
import os
import sys
import time
import requests

sys.path.insert(0, r"E:\desenvolvimento\Monitor_Esportes")
from modules.sharepoint_reporter import SharePointReporter

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_PATH = os.path.join(ROOT_DIR, "config", "sharepoint_portal_master_data.json")
LINKS_PATH = os.path.join(ROOT_DIR, "config", "google_drive_links.json")
GAS_URL = "https://script.google.com/macros/s/AKfycbwrnpbwpaD7vE9diI18AEHjSxgbruP7jJKV4sh2D88ooFsKMUN35h1WORrAf_pOZflw/exec"
REPORT_DRIVES = {"Relatorios_de_Jogos", "Relatorio Jogos Youtube", "Relatorios_de_Jogos_NBA"}

MIME_BY_EXT = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "ppt": "application/vnd.ms-powerpoint",
    "pdf": "application/pdf",
}

MAX_SIZE_BYTES = 7 * 1024 * 1024  # 7 MB safe limit for Apps Script JSON base64 POST


def build_open_url(file_id: str, ext: str, fallback_url: str) -> str:
    if ext in ("docx", "doc"):
        return f"https://docs.google.com/document/d/{file_id}/edit"
    if ext in ("pptx", "ppt"):
        return f"https://docs.google.com/presentation/d/{file_id}/edit"
    if ext == "pdf":
        return f"https://drive.google.com/file/d/{file_id}/view"
    return fallback_url or f"https://drive.google.com/file/d/{file_id}/view"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="Max files to upload (0 = all)")
    parser.add_argument("--drives", type=str, default="", help="Comma-separated drive names filter")
    args = parser.parse_args()

    filter_drives = {x.strip() for x in args.drives.split(",") if x.strip()} if args.drives else None

    with open(MASTER_PATH, "r", encoding="utf-8") as f:
        md = json.load(f)
    with open(LINKS_PATH, "r", encoding="utf-8") as f:
        links = json.load(f)

    links_low = {k.lower() for k in links}

    # Collect unlinked Word/PPT/PDF items
    queue = []
    for dk, dobj in sorted((md.get("drives") or {}).items()):
        if dk in REPORT_DRIVES or not isinstance(dobj, dict):
            continue
        if filter_drives and dk not in filter_drives:
            continue
        did = dobj.get("drive_id") or dobj.get("id")
        if not did:
            continue

        def walk(arr, folder_path=""):
            for it in (arr or []):
                if it.get("type") == "folder":
                    nm = it.get("name", "")
                    walk(it.get("children") or [], f"{folder_path}/{nm}" if folder_path else nm)
                else:
                    nm = str(it.get("name") or "").strip()
                    ext = (it.get("extension") or (nm.rsplit(".", 1)[-1] if "." in nm else "")).lower()
                    if ext not in MIME_BY_EXT:
                        continue
                    sz = int(it.get("size") or 0)
                    if sz <= 0 or sz > MAX_SIZE_BYTES:
                        continue
                    if nm.lower() in links_low or nm.replace(" ", "_").lower() in links_low:
                        continue
                    if not it.get("id"):
                        continue
                    # Priority: 2026/2025 & Procedimentos first!
                    full_l = f"{dk}/{folder_path}/{nm}".lower()
                    yr_prio = 0 if "2026" in full_l else (1 if "2025" in full_l else (2 if dk in ("Procedimentos", "SLA") else 3))
                    prio = (yr_prio, 0 if dk in ("Metas", "Procedimentos", "Documentos Técnicos", "SLA", "Ficha de Capacitação") else 1)
                    queue.append((prio, dk, did, folder_path, it, ext))

        walk(dobj.get("items"))

    queue.sort(key=lambda x: (x[0], x[1], x[3], x[4].get("name", "")))
    print(f"Found {len(queue)} unlinked Word/PPT/PDF files (<=7MB) to sync.", flush=True)
    if args.limit > 0:
        queue = queue[: args.limit]

    if not queue:
        return

    sp = SharePointReporter()
    token = sp.obter_token_graph()
    assert token, "Falha ao obter token Graph"
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}"})

    uploaded = 0
    failed = 0
    for idx, (_prio, dk, did, folder_path, it, ext) in enumerate(queue, 1):
        nm = it["name"]
        item_id = it["id"]
        url_dl = f"https://graph.microsoft.com/v1.0/drives/{did}/items/{item_id}/content"
        content = None
        for attempt in range(5):
            try:
                r = sess.get(url_dl, timeout=40)
            except requests.RequestException as exc:
                wait = 3 * (attempt + 1)
                print(f"  [SP CONN] {exc}; aguardando {wait}s...", flush=True)
                time.sleep(wait)
                continue
            if r.status_code == 200:
                content = r.content
                break
            if r.status_code == 401:
                token = sp.obter_token_graph()
                if token:
                    sess.headers.update({"Authorization": f"Bearer {token}"})
                    continue
            if r.status_code in (429, 503, 504):
                wait = min(int(r.headers.get("Retry-After", 10)), 45)
                print(f"  [SP 429] aguardando {wait}s...", flush=True)
                time.sleep(wait)
                continue
            print(f"  [WARN] SP download {r.status_code} for {dk}/{folder_path}/{nm}", flush=True)
            break
        if not content:
            failed += 1
            continue

        b64 = base64.b64encode(content).decode("ascii")
        payload = {
            "action": "upload_drive_file",
            "driveName": dk,
            "folderPath": folder_path,
            "fileName": nm,
            "mimeType": MIME_BY_EXT[ext],
            "base64Data": b64,
            "replaceExisting": True,
            "uploadedBy": "Sync Automático SharePoint",
        }
        try:
            resp = requests.post(GAS_URL, json=payload, timeout=90)
            j = resp.json()
            if j.get("status") == "success" and j.get("fileId"):
                fid = j["fileId"]
                open_url = build_open_url(fid, ext, j.get("url", ""))
                entry = {
                    "id": fid,
                    "url": open_url,
                    "name": nm,
                    "mimeType": MIME_BY_EXT[ext],
                    "driveName": dk,
                    "folderPath": folder_path,
                }
                stem = nm.rsplit(".", 1)[0] if "." in nm else nm
                for alias in {nm, nm.replace(" ", "_"), nm.replace("_", " "), stem}:
                    if alias and alias not in links:
                        links[alias] = entry
                links[nm] = entry
                links_low.add(nm.lower())
                uploaded += 1
                print(f"[{idx}/{len(queue)}] OK: {dk}/{folder_path}/{nm} -> {open_url}", flush=True)
                if uploaded % 1 == 0 or idx == len(queue):
                    with open(LINKS_PATH, "w", encoding="utf-8") as fout:
                        json.dump(links, fout, indent=2, ensure_ascii=False)
            else:
                failed += 1
                print(f"[{idx}/{len(queue)}] FAIL GAS: {nm} -> {str(j)[:200]}", flush=True)
        except Exception as exc:
            failed += 1
            print(f"[{idx}/{len(queue)}] ERR GAS: {nm} -> {exc}", flush=True)
        time.sleep(0.3)

    with open(LINKS_PATH, "w", encoding="utf-8") as fout:
        json.dump(links, fout, indent=2, ensure_ascii=False)
    print(f"\nDONE! Uploaded={uploaded}, Failed={failed}, Total links={len(links)}", flush=True)


if __name__ == "__main__":
    main()
