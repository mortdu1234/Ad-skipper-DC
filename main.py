"""
Dragon City - Ad Closer Bot
============================
Ferme automatiquement les publicités dans Dragon City via ADB.
"""

import subprocess
import time
import os
import sys
import cv2
import numpy as np
from datetime import datetime
from config import Config


# ─────────────────────────────────────────────────
#  Connexion ADB
# ─────────────────────────────────────────────────

def connect_adb() -> bool:
    """Tente de se connecter à BlueStacks via ADB."""
    print(f"[ADB] Connexion à {Config.ADB_HOST}...")
    result = subprocess.run(
        ["adb", "connect", Config.ADB_HOST],
        capture_output=True, text=True
    )
    output = result.stdout.strip()
    print(f"[ADB] {output}")

    if "connected" in output.lower() or "already" in output.lower():
        print("[ADB] ✅ Connecté avec succès.")
        return True

    print("[ADB] ❌ Échec de connexion. Vérifie que BlueStacks est ouvert.")
    print(f"      Ports à essayer : {Config.BLUESTACKS_PORTS}")
    return False


def check_adb_device() -> bool:
    """Vérifie qu'un appareil ADB est bien disponible."""
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    lines = result.stdout.strip().split("\n")
    devices = [l for l in lines[1:] if "device" in l and "offline" not in l]
    return len(devices) > 0


# ─────────────────────────────────────────────────
#  Screenshot
# ─────────────────────────────────────────────────

def take_screenshot() -> np.ndarray | None:
    """
    Capture l'écran de BlueStacks via ADB exec-out.
    Plus rapide que screencap + pull car tout passe en mémoire.
    """
    try:
        data = subprocess.check_output(
            ["adb", "-s", Config.ADB_HOST, "exec-out", "screencap", "-p"],
            timeout=10
        )
        arr = np.frombuffer(data, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
    except subprocess.TimeoutExpired:
        print("[SCREENSHOT] ⚠️  Timeout lors du screenshot.")
        return None
    except Exception as e:
        print(f"[SCREENSHOT] ⚠️  Erreur : {e}")
        return None


# ─────────────────────────────────────────────────
#  Détection de template (OpenCV)
# ─────────────────────────────────────────────────

def find_template(screen: np.ndarray, template_path: str) -> tuple[bool, int, int, float]:
    """
    Recherche un template sur l'écran via template matching OpenCV.

    Retourne :
        (trouvé, x_centre, y_centre, score_confiance)
    """
    template = cv2.imread(template_path)
    if template is None:
        return False, 0, 0, 0.0

    # Recherche en couleur
    result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)

    if max_val >= Config.THRESHOLD:
        h, w = template.shape[:2]
        cx = max_loc[0] + w // 2
        cy = max_loc[1] + h // 2
        return True, cx, cy, max_val

    return False, 0, 0, max_val


def find_template_multiscale(screen: np.ndarray, template_path: str) -> tuple[bool, int, int, float]:
    """
    Variante multi-échelle : teste le template à plusieurs tailles.
    Utile si la résolution de BlueStacks change.
    """
    template = cv2.imread(template_path)
    if template is None:
        return False, 0, 0, 0.0

    best_val = 0
    best_loc = (0, 0)
    best_scale = 1.0
    best_template = template

    for scale in Config.SCALES:
        h_orig, w_orig = template.shape[:2]
        new_w = int(w_orig * scale)
        new_h = int(h_orig * scale)
        if new_w < 5 or new_h < 5:
            continue
        resized = cv2.resize(template, (new_w, new_h))
        result = cv2.matchTemplate(screen, resized, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)

        if max_val > best_val:
            best_val = max_val
            best_loc = max_loc
            best_scale = scale
            best_template = resized

    if best_val >= Config.THRESHOLD:
        h, w = best_template.shape[:2]
        cx = best_loc[0] + w // 2
        cy = best_loc[1] + h // 2
        return True, cx, cy, best_val

    return False, 0, 0, best_val


# ─────────────────────────────────────────────────
#  Actions ADB
# ─────────────────────────────────────────────────

def tap(x: int, y: int):
    """Simule un tap (clic) à la position (x, y) sur l'écran."""
    subprocess.run(
        ["adb", "-s", Config.ADB_HOST, "shell", "input", "tap", str(x), str(y)],
        capture_output=True
    )


def press_back():
    """Appuie sur le bouton Retour d'Android (utile si une pub bloque l'écran)."""
    subprocess.run(
        ["adb", "-s", Config.ADB_HOST, "shell", "input", "keyevent", "4"],
        capture_output=True
    )


def save_debug_screenshot(screen: np.ndarray, label: str = "debug"):
    """Sauvegarde un screenshot annoté pour aider au débogage."""
    os.makedirs("debug", exist_ok=True)
    timestamp = datetime.now().strftime("%H%M%S")
    path = f"debug/{label}_{timestamp}.png"
    cv2.imwrite(path, screen)
    print(f"[DEBUG] Screenshot sauvegardé : {path}")


def close_game():
    """Ferme Dragon City via ADB puis arrête le programme."""
    print("[BOT] 🏁 Image 'finish.png' détectée — fermeture du jeu...")
    subprocess.run(
        ["adb", "-s", Config.ADB_HOST, "shell",
         "am", "force-stop", Config.DRAGON_CITY_PACKAGE],
        capture_output=True
    )
    print(f"[BOT] ✅ Jeu fermé ({Config.DRAGON_CITY_PACKAGE}). Au revoir !")
    sys.exit(0)


def auto_save_template(screen: np.ndarray, cx: int, cy: int, base_name: str):
    """
    Rogne le screenshot autour du bouton détecté et le sauvegarde
    dans templates/ avec un nom incrémental (ex: skip1.png → skip2.png).

    Le rognage utilise une marge autour du centre du bouton détecté
    afin de capturer un contexte légèrement plus large que le template
    d'origine, ce qui enrichit la base de données.
    """
    margin = Config.AUTO_SAVE_MARGIN
    h, w = screen.shape[:2]

    x1 = max(0, cx - margin)
    y1 = max(0, cy - margin)
    x2 = min(w, cx + margin)
    y2 = min(h, cy + margin)

    cropped = screen[y1:y2, x1:x2]

    # Détermine le prochain numéro disponible pour ce nom de base
    # ex: base_name = "skip" → cherche skip1.png, skip2.png...
    i = 1
    while True:
        candidate = os.path.join("templates", f"{base_name}{i}.png")
        if not os.path.exists(candidate):
            break
        i += 1

    cv2.imwrite(candidate, cropped)
    print(f"[AUTO-SAVE] 📸 Nouveau template sauvegardé : {candidate} ({x2-x1}x{y2-y1} px)")

    # Recharge la liste des templates pour inclure le nouveau fichier
    Config.update_templates()


# ─────────────────────────────────────────────────
#  Séquence d'initialisation au démarrage
# ─────────────────────────────────────────────────

def startup_sequence():
    """
    Séquence exécutée une seule fois au lancement du bot :
      1. Ouvre Dragon City
      2. Appuie 5 fois sur Retour (pour fermer d'éventuels menus/pubs résiduels)
      3. Cherche le template du menu de pubs et clique dessus s'il est trouvé
      4. Clique sur la position fixe X:938 Y:958 (bouton d'accès aux pubs)
    """
    print("\n[INIT] ── Séquence de démarrage ──────────────────────")

    # ── Étape 1 : Ouvrir Dragon City ─────────────────────────────
    print(f"[INIT] 1/4 — Ouverture de Dragon City ({Config.DRAGON_CITY_PACKAGE})...")
    subprocess.run(
        [
            "adb", "-s", Config.ADB_HOST, "shell",
            "monkey", "-p", Config.DRAGON_CITY_PACKAGE,
            "-c", "android.intent.category.LAUNCHER", "1"
        ],
        capture_output=True
    )
    print("[INIT]      ✅ Commande de lancement envoyée.")
    print(f"[INIT]      ⏳ Attente du chargement du jeu ({Config.STARTUP_WAIT}s)...")
    time.sleep(Config.STARTUP_WAIT)

    # ── Étape 2 : 5 × touche Retour ──────────────────────────────
    print("[INIT] 2/4 — Appui sur Retour × 5...")
    for i in range(1, Config.BACK_PRESS_COUNT + 1):
        press_back()
        print(f"[INIT]      Retour {i}/{Config.BACK_PRESS_COUNT}")
        time.sleep(Config.BACK_PRESS_INTERVAL)
    print("[INIT]      ✅ Touches Retour envoyées.")
    time.sleep(Config.BACK_PRESS_INTERVAL)

    # ── Étape 3 : Recherche du template de menu ───────────────────
    print("[INIT] 3/4 — Recherche du template de menu de pubs...")
    screen = take_screenshot()

    menu_found = False
    if screen is not None:
        for template_path in Config.OPEN_MENU_TEMPLATE:
            if not os.path.exists(template_path):
                print(f"[INIT]      ⚠️  Template introuvable sur disque : {template_path}")
                continue

            found, cx, cy, score = find_template_multiscale(screen, template_path)
            if found:
                name = os.path.basename(template_path)
                print(f"[INIT]      ✅ Template [{name}] trouvé à ({cx},{cy}) — confiance: {score:.2f}")
                tap(cx, cy)
                menu_found = True
                time.sleep(1.0)
                break

        if not menu_found:
            print("[INIT]      ℹ️  Aucun template de menu détecté — étape ignorée.")
    else:
        print("[INIT]      ⚠️  Screenshot indisponible — étape ignorée.")

    # ── Étape 4 : Clic sur la position fixe (938, 958) ───────────
    print("[INIT] 4/4 — Clic sur la position fixe (938, 958)...")
    tap(938, 958)
    print("[INIT]      ✅ Clic envoyé.")
    time.sleep(2.0)

    print("[INIT] ── Séquence de démarrage terminée ─────────────\n")


# ─────────────────────────────────────────────────
#  Boucle principale
# ─────────────────────────────────────────────────

def scan_and_close_ads(screen: np.ndarray) -> bool:
    """
    Cherche tous les templates de fermeture de pub sur l'écran.
    - Si le template est 'finish.png' : ferme le jeu et quitte.
    - Si confiance < 1.00 : clique ET sauvegarde un nouveau template.
    - Si confiance == 1.00 : clique uniquement (correspondance parfaite).
    Retourne True si une action a été effectuée.
    """
    for template_path in Config.TEMPLATES:
        if not os.path.exists(template_path):
            continue

        found, cx, cy, score = find_template_multiscale(screen, template_path)

        if found:
            name = os.path.basename(template_path)

            # Cas spécial : image de fin → ferme le jeu
            if name == "finish.png":
                close_game()  # appelle sys.exit(), ne retourne pas

            tap(cx, cy)
            print(f"[BOT] ✅ Pub fermée via [{name}] à ({cx},{cy}) — confiance: {score:.2f}")

            # Confiance imparfaite → enrichit automatiquement les templates
            if score < Config.AUTO_SAVE_THRESHOLD:
                # Extrait le nom de base sans chiffres ni extension (ex: "skip1.png" → "skip")
                base = os.path.splitext(name)[0].rstrip("0123456789")
                auto_save_template(screen, cx, cy, base)

            return True

    return False


def run():
    """Boucle principale de surveillance."""
    print("=" * 55)
    print("  Dragon City — Ad Closer Bot")
    print("=" * 55)

    # Vérification des templates
    existing = [t for t in Config.TEMPLATES if os.path.exists(t)]
    missing  = [t for t in Config.TEMPLATES if not os.path.exists(t)]

    if not existing:
        print("\n[ERREUR] Aucun template trouvé dans le dossier 'templates/'.")
        print("         Consulte le README pour savoir comment capturer les templates.")
        sys.exit(1)

    print(f"\n[CONFIG] Templates chargés     : {len(existing)}")
    if missing:
        print(f"[CONFIG] Templates manquants   : {len(missing)}")
        for m in missing:
            print(f"         - {m}")

    print(f"[CONFIG] Intervalle de scan    : {Config.CHECK_INTERVAL}s")
    print(f"[CONFIG] Seuil de confiance    : {Config.THRESHOLD}")
    print(f"[CONFIG] Host ADB              : {Config.ADB_HOST}")

    # ── Séquence d'initialisation ─────────────────────────────────
    startup_sequence()

    print("\n[BOT] Surveillance active... (Ctrl+C pour arrêter)\n")

    stats = {"ads_closed": 0, "scans": 0, "errors": 0}
    start_time = time.time()

    while True:
        try:
            stats["scans"] += 1
            screen = take_screenshot()

            if screen is None:
                stats["errors"] += 1
                if stats["errors"] % 5 == 0:
                    print(f"[ADB] ⚠️  {stats['errors']} erreurs consécutives — reconnexion...")
                    connect_adb()
                time.sleep(Config.CHECK_INTERVAL)
                continue

            stats["errors"] = 0  # reset si screenshot OK

            closed = scan_and_close_ads(screen)

            if closed:
                stats["ads_closed"] += 1
                if Config.DEBUG_MODE:
                    save_debug_screenshot(screen, "ad_found")
                time.sleep(Config.CLOSE_WAIT)  # attendre que la pub disparaisse

            else:
                # Affiche des stats toutes les N secondes
                elapsed = int(time.time() - start_time)
                if stats["scans"] % 30 == 0:
                    print(f"[STATS] ⏱ {elapsed}s | Scans: {stats['scans']} | Pubs fermées: {stats['ads_closed']}")

            time.sleep(Config.CHECK_INTERVAL)

        except KeyboardInterrupt:
            elapsed = int(time.time() - start_time)
            print(f"\n[BOT] 🛑 Arrêt.")
            print(f"[STATS] Durée: {elapsed}s | Scans: {stats['scans']} | Pubs fermées: {stats['ads_closed']}")
            break

        except Exception as e:
            print(f"[BOT] ⚠️  Erreur inattendue : {e}")
            time.sleep(5)


if __name__ == "__main__":
    if not connect_adb():
        print("\n[AIDE] Essaie d'autres ports avec : python main.py --port 5556")
        sys.exit(1)

    run()