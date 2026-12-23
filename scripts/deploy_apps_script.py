# -*- coding: utf-8 -*-
"""
Sistema oficial de deploy, versionamento e verificação ao vivo do Google Apps Script
do Portal Suporte Captação (IBOPE).

Uso:
  python scripts/deploy_apps_script.py --verify              # Valida sintaxe JS + testa rotas HTTP ao vivo
  python scripts/deploy_apps_script.py --login               # Autentica clasp 1x com cleber.goncalves@ibope.com
  python scripts/deploy_apps_script.py --desc "Minha msg"    # Valida, faz push via clasp, publica nova versão na mesma URL e testa ao vivo
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_JS = ROOT_DIR / "scripts" / "google_apps_script_automation.js"
CLASP_DIR = ROOT_DIR / "apps_script_clasp"
TARGET_GS = CLASP_DIR / "Code.gs"
CLASPRC_PATH = Path.home() / ".clasprc.json"

SCRIPT_ID = "1RomrkwAgzuf0QSNr2aRXMyasmvKaWvXySaKcCv52neSVsiDRbN_Uo2Rr"
DEPLOYMENT_ID = "AKfycbwrnpbwpaD7vE9diI18AEHjSxgbruP7jJKV4sh2D88ooFsKMUN35h1WORrAf_pOZflw"
WEBAPP_URL = f"https://script.google.com/macros/s/{DEPLOYMENT_ID}/exec"


def run_cmd(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace")


def check_js_syntax() -> bool:
    if not SOURCE_JS.exists():
        print(f"[ERRO] Arquivo fonte não encontrado: {SOURCE_JS}", file=sys.stderr)
        return False
    res = run_cmd(["node", "-c", str(SOURCE_JS)])
    if res.returncode != 0:
        print(f"[ERRO] Sintaxe JS inválida em {SOURCE_JS}:\n{res.stderr}", file=sys.stderr)
        return False
    lines = len(SOURCE_JS.read_text(encoding="utf-8").splitlines())
    print(f"[OK] Sintaxe JS validada via node -c ({lines} linhas em {SOURCE_JS.name}).")
    return True


def sync_to_clasp_dir() -> None:
    CLASP_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE_JS, TARGET_GS)
    clasp_json = CLASP_DIR / ".clasp.json"
    if not clasp_json.exists():
        clasp_json.write_text(json.dumps({"scriptId": SCRIPT_ID, "rootDir": "."}, indent=2), encoding="utf-8")
    print(f"[OK] Code.gs sincronizado em {TARGET_GS}.")


def get_clasp_cmd() -> list[str]:
    clasp_bin = shutil.which("clasp")
    if clasp_bin:
        return [clasp_bin]
    npx_bin = shutil.which("npx") or shutil.which("npx.cmd")
    if npx_bin:
        return [npx_bin, "--yes", "@google/clasp"]
    raise RuntimeError("Nem 'clasp' nem 'npx' encontrados no PATH. Instale Node.js.")


def verify_live_endpoints() -> bool:
    checks = [
        ("Streaming (?format=json)", f"{WEBAPP_URL}?format=json&t={int(time.time())}"),
        ("Permissões RBAC (?resource=permissions)", f"{WEBAPP_URL}?resource=permissions&t={int(time.time())}"),
        ("Redmine Ao Vivo (?resource=redmine)", f"{WEBAPP_URL}?resource=redmine&t={int(time.time())}"),
    ]
    all_ok = True
    for label, url in checks:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SuporteCaptacao-DeployVerify/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                status = resp.getcode()
                body = resp.read().decode("utf-8", errors="replace")
                data = json.loads(body)
                if isinstance(data, list):
                    print(f"  [OK] {label}: HTTP {status} ({len(data)} registros)")
                elif isinstance(data, dict) and data.get("status") == "success":
                    cnt = len(data.get("items") or [])
                    print(f"  [OK] {label}: HTTP {status} (status=success, {cnt} itens)")
                else:
                    print(f"  [WARN] {label}: HTTP {status} resposta inesperada: {body[:160]}")
                    all_ok = False
        except Exception as exc:
            print(f"  [ERRO] {label}: {exc}", file=sys.stderr)
            all_ok = False
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy e validação automatizada do Google Apps Script")
    parser.add_argument("--login", action="store_true", help="Executa autenticação única do clasp (cleber.goncalves@ibope.com)")
    parser.add_argument("--verify", action="store_true", help="Apenas valida sintaxe local + endpoints HTTP ao vivo")
    parser.add_argument("--prepare-only", action="store_true", help="Apenas valida sintaxe e sincroniza apps_script_clasp/Code.gs")
    parser.add_argument("--desc", default="", help="Descrição da nova versão publicada no Apps Script")
    args = parser.parse_args()

    if args.login:
        cmd = get_clasp_cmd() + ["login"]
        print(f"Executando: {' '.join(cmd)}")
        return subprocess.call(cmd)

    if not check_js_syntax():
        return 1

    sync_to_clasp_dir()

    if args.prepare_only:
        return 0

    if args.verify:
        print("\n[VERIFY] Testando endpoints ao vivo do Web App...")
        return 0 if verify_live_endpoints() else 1

    if not CLASPRC_PATH.exists():
        print(
            "\n[INFO] ~/.clasprc.json não encontrado (clasp ainda não autenticado nesta máquina).\n"
            "  • Para deploy em 3s via CLI no futuro, rode 1x: python scripts/deploy_apps_script.py --login\n"
            "  • Alternativa autônoma imediata para o agente: usar o subagente de navegador com apps_script_clasp/Code.gs.",
            file=sys.stderr,
        )
        return 2

    clasp = get_clasp_cmd()
    print("\n[DEPLOY 1/2] Enviando Code.gs via clasp push --force...")
    r_push = run_cmd(clasp + ["push", "--force"], cwd=CLASP_DIR)
    print(r_push.stdout.strip())
    if r_push.returncode != 0:
        print(f"[ERRO] clasp push falhou:\n{r_push.stderr}", file=sys.stderr)
        return 1

    desc = args.desc.strip() or f"Auto-deploy {time.strftime('%Y-%m-%d %H:%M')}"
    print(f"\n[DEPLOY 2/2] Publicando nova versão no Deployment ID fixo ({DEPLOYMENT_ID})...")
    r_dep = run_cmd(clasp + ["deploy", "-i", DEPLOYMENT_ID, "-d", desc], cwd=CLASP_DIR)
    print(r_dep.stdout.strip())
    if r_dep.returncode != 0:
        print(f"[ERRO] clasp deploy falhou:\n{r_dep.stderr}", file=sys.stderr)
        return 1

    print("\n[VERIFY] Validando endpoints ao vivo pós-deploy...")
    return 0 if verify_live_endpoints() else 1


if __name__ == "__main__":
    raise SystemExit(main())
