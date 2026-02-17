"""
Outil de diagnostic — Dragon City Ad Closer Bot
================================================
Vérifie que tout est bien configuré avant de lancer le bot.

Usage :
    python check_setup.py
"""

import subprocess
import sys
import os
import importlib.util


def check(label: str, ok: bool, detail: str = ""):
    status = "✅" if ok else "❌"
    msg = f"  {status}  {label}"
    if detail:
        msg += f" — {detail}"
    print(msg)
    return ok


def main():
    print("=" * 55)
    print("  Dragon City Bot — Vérification de l'installation")
    print("=" * 55)
    all_ok = True

    # ── Python ───────────────────────────────────────────────────
    print("\n[1] Python & dépendances")
    py_ok = sys.version_info >= (3, 10)
    all_ok &= check("Python >= 3.10", py_ok, f"version actuelle : {sys.version.split()[0]}")

    for pkg in ["cv2", "numpy"]:
        spec = importlib.util.find_spec(pkg)
        pkg_ok = spec is not None
        all_ok &= check(f"Package '{pkg}'", pkg_ok,
                        "installé" if pkg_ok else "pip install opencv-python numpy")

    # ── ADB ──────────────────────────────────────────────────────
    print("\n[2] ADB")
    try:
        result = subprocess.run(["adb", "version"], capture_output=True, text=True, timeout=5)
        adb_installed = result.returncode == 0
        version_line = result.stdout.split("\n")[0] if adb_installed else ""
        all_ok &= check("ADB installé", adb_installed, version_line)
    except FileNotFoundError:
        all_ok &= check("ADB installé", False, "adb non trouvé dans le PATH")
        print("       → Télécharge Android Platform Tools :")
        print("         https://developer.android.com/studio/releases/platform-tools")

    # ── BlueStacks ───────────────────────────────────────────────
    print("\n[3] BlueStacks / ADB Devices")
    ports = ["5555", "5556", "5565", "5575"]
    connected_port = None

    for port in ports:
        host = f"127.0.0.1:{port}"
        result = subprocess.run(["adb", "connect", host], capture_output=True, text=True, timeout=5)
        if "connected" in result.stdout.lower() or "already" in result.stdout.lower():
            connected_port = port
            break

    all_ok &= check("BlueStacks joignable", connected_port is not None,
                    f"port {connected_port}" if connected_port else f"ports testés : {ports}")

    if connected_port:
        # Test screenshot rapide
        try:
            data = subprocess.check_output(
                ["adb", "-s", f"127.0.0.1:{connected_port}", "exec-out", "screencap", "-p"],
                timeout=10
            )
            import numpy as np
            import cv2
            arr = np.frombuffer(data, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            scr_ok = img is not None
            detail = f"{img.shape[1]}x{img.shape[0]} px" if scr_ok else "image invalide"
            all_ok &= check("Screenshot ADB", scr_ok, detail)
        except Exception as e:
            all_ok &= check("Screenshot ADB", False, str(e))

    # ── Templates ────────────────────────────────────────────────
    print("\n[4] Templates")
    templates_dir = "templates"
    if os.path.isdir(templates_dir):
        files = [f for f in os.listdir(templates_dir) if f.endswith(".png")]
        has_templates = len(files) > 0
        all_ok &= check("Dossier templates/", True, f"{len(files)} fichier(s) PNG trouvé(s)")
        for f in files:
            path = os.path.join(templates_dir, f)
            import cv2
            img = cv2.imread(path)
            valid = img is not None
            check(f"  {f}", valid,
                  f"{img.shape[1]}x{img.shape[0]} px" if valid else "fichier invalide ou corrompu")
    else:
        all_ok &= check("Dossier templates/", False,
                        "manquant — lance capture_template.py pour créer des templates")

    # ── Config ───────────────────────────────────────────────────
    print("\n[5] Configuration")
    try:
        from config import Config
        check("config.py", True, f"host={Config.ADB_HOST}, threshold={Config.THRESHOLD}")
        if connected_port and f":{connected_port}" not in Config.ADB_HOST:
            print(f"  ⚠️  Le port actif ({connected_port}) diffère de config.py ({Config.ADB_HOST})")
            print(f"      → Mets à jour ADB_HOST = '127.0.0.1:{connected_port}' dans config.py")
    except ImportError:
        all_ok &= check("config.py", False, "fichier manquant")

    # ── Résumé ───────────────────────────────────────────────────
    print("\n" + "=" * 55)
    if all_ok:
        print("  ✅ Tout est prêt ! Lance le bot avec : python main.py")
    else:
        print("  ❌ Des problèmes ont été détectés. Suis les indications ci-dessus.")
    print("=" * 55)


if __name__ == "__main__":
    main()
