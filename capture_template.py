"""
Outil de capture de templates pour le Dragon City Ad Closer Bot
================================================================
Lance ce script PENDANT qu'une pub est affichée dans Dragon City.
Il prend un screenshot, l'affiche, et tu cliques pour sélectionner
la zone du bouton de fermeture.

Usage :
    python capture_template.py
    python capture_template.py --name skip_ad
"""

import subprocess
import argparse
import os
import sys
import cv2
import numpy as np

# Variables globales pour la sélection de zone
drawing = False
start_x, start_y = -1, -1
end_x, end_y = -1, -1
selection_done = False


def take_screenshot(adb_host: str) -> np.ndarray | None:
    """Capture l'écran de BlueStacks."""
    print("[CAPTURE] Screenshot en cours...")
    try:
        data = subprocess.check_output(
            ["adb", "-s", adb_host, "exec-out", "screencap", "-p"],
            timeout=10
        )
        arr = np.frombuffer(data, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        print(f"[CAPTURE] Screenshot OK — résolution : {img.shape[1]}x{img.shape[0]}")
        return img
    except Exception as e:
        print(f"[CAPTURE] ❌ Erreur screenshot : {e}")
        return None


def mouse_callback(event, x, y, flags, param):
    """Callback souris pour dessiner le rectangle de sélection."""
    global drawing, start_x, start_y, end_x, end_y, selection_done, screen_copy

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        start_x, start_y = x, y
        end_x, end_y = x, y

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        end_x, end_y = x, y
        # Redessine le rectangle en temps réel
        temp = screen_copy.copy()
        cv2.rectangle(temp, (start_x, start_y), (end_x, end_y), (0, 255, 0), 2)
        cv2.imshow("Dragon City - Sélectionne le bouton de fermeture", temp)

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        end_x, end_y = x, y
        selection_done = True
        temp = screen_copy.copy()
        cv2.rectangle(temp, (start_x, start_y), (end_x, end_y), (0, 255, 0), 2)
        cv2.putText(temp, "Appuie sur ENTREE pour valider, R pour recommencer",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.imshow("Dragon City - Sélectionne le bouton de fermeture", temp)


def select_region(screen: np.ndarray) -> tuple[int, int, int, int] | None:
    """Affiche l'image et laisse l'utilisateur sélectionner une zone."""
    global screen_copy, selection_done, start_x, start_y, end_x, end_y

    screen_copy = screen.copy()
    selection_done = False

    window_name = "Dragon City - Sélectionne le bouton de fermeture"
    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, mouse_callback)

    # Instructions sur l'image
    instructions = screen_copy.copy()
    cv2.putText(instructions, "Clique et glisse pour sélectionner le bouton X",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    cv2.imshow(window_name, instructions)

    print("\n[INFO] Fenêtre ouverte.")
    print("       → Clique et glisse pour entourer le bouton de fermeture")
    print("       → Appuie sur ENTRÉE pour valider")
    print("       → Appuie sur R pour recommencer la sélection")
    print("       → Appuie sur Q pour quitter\n")

    while True:
        key = cv2.waitKey(1) & 0xFF

        if key == 13 and selection_done:  # ENTRÉE
            cv2.destroyAllWindows()
            x1, y1 = min(start_x, end_x), min(start_y, end_y)
            x2, y2 = max(start_x, end_x), max(start_y, end_y)
            if x2 - x1 < 5 or y2 - y1 < 5:
                print("[WARN] Sélection trop petite, recommence.")
                return None
            return x1, y1, x2, y2

        elif key == ord('r'):  # R = recommencer
            selection_done = False
            cv2.imshow(window_name, screen_copy)

        elif key == ord('q'):  # Q = quitter
            cv2.destroyAllWindows()
            return None


def main():
    parser = argparse.ArgumentParser(description="Capture de template pour le bot Dragon City")
    parser.add_argument("--name", type=str, default=None,
                        help="Nom du template (ex: close_x, skip_ad)")
    parser.add_argument("--host", type=str, default="127.0.0.1:5555",
                        help="Host ADB de BlueStacks (défaut: 127.0.0.1:5555)")
    args = parser.parse_args()

    # Connexion ADB
    print(f"[ADB] Connexion à {args.host}...")
    subprocess.run(["adb", "connect", args.host], capture_output=True)

    # Screenshot
    screen = take_screenshot(args.host)
    if screen is None:
        print("[ERREUR] Impossible de prendre un screenshot. BlueStacks est-il ouvert ?")
        sys.exit(1)

    # Sélection de la zone
    region = select_region(screen)
    if region is None:
        print("[INFO] Capture annulée.")
        sys.exit(0)

    x1, y1, x2, y2 = region
    cropped = screen[y1:y2, x1:x2]

    print(f"\n[CAPTURE] Zone sélectionnée : ({x1},{y1}) → ({x2},{y2})")
    print(f"[CAPTURE] Taille du template : {cropped.shape[1]}x{cropped.shape[0]} px")

    # Affiche un aperçu du template capturé
    cv2.imshow("Template capturé — appuie sur une touche pour continuer", cropped)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    # Nom du fichier
    if args.name:
        filename = args.name if args.name.endswith(".png") else f"{args.name}.png"
    else:
        # Liste les templates existants pour suggérer un nom
        existing = [f for f in os.listdir("templates") if f.endswith(".png")] if os.path.exists("templates") else []
        print("\n[INFO] Templates existants :", existing if existing else "aucun")
        filename = input("[INFO] Nom du fichier (sans .png) : ").strip()
        if not filename:
            filename = f"template_{len(existing) + 1}"
        filename = filename + ".png"

    # Sauvegarde
    os.makedirs("templates", exist_ok=True)
    output_path = os.path.join("templates", filename)
    cv2.imwrite(output_path, cropped)
    print(f"\n[OK] ✅ Template sauvegardé : {output_path}")
    print(f"[INFO] Ajoute '{output_path}' dans TEMPLATES dans config.py si ce n'est pas déjà fait.")


if __name__ == "__main__":
    main()
