"""
Configuration du Dragon City Ad Closer Bot
Modifie ce fichier selon ton environnement BlueStacks.
"""

import glob 

def _load_templates() -> list[str]:
    """
    Scanne le dossier templates/ au démarrage et retourne la liste complète.
    Appelé une seule fois à l'import du module.
    """
    return (
        glob.glob("templates/skip*.png") +
        ["templates/nextAdd.png", "templates/finish.png"]
    )


class Config:
    # ── Sequence de démarrage ────────────────────────────────────────────
    # temps d'attente pour que le jeu se lance en secondes 
    STARTUP_WAIT = 30.0

    # nombre de retour en arrière
    BACK_PRESS_COUNT = 5

    # temps d'attente entre chaque retour en arrière
    BACK_PRESS_INTERVAL = 2.0

    

    # ── Connexion ADB ────────────────────────────────────────────
    # Port par défaut de BlueStacks 5. Autres ports courants : 5556, 5565, 5575
    ADB_HOST = "127.0.0.1:5555"

    # Liste des ports à essayer si le port par défaut échoue
    BLUESTACKS_PORTS = ["5555", "5556", "5565", "5575", "5585"]

    # ── Templates (boutons de fermeture de pub) ──────────────────
    # Chargé automatiquement depuis le dossier templates/ au démarrage.
    TEMPLATES: list[str] = _load_templates()

    # template pour ouvrir le menu de pubs
    OPEN_MENU_TEMPLATE = ["templates/cross.png"]

    # ── Détection ────────────────────────────────────────────────
    # Seuil de confiance pour valider une détection (0.0 à 1.0)
    # 0.8 = bonne valeur par défaut. Baisse à 0.70 si des boutons sont ratés.
    # Monte à 0.90 si tu as des faux positifs.
    THRESHOLD = 0.80


    # Facteurs d'échelle testés lors de la recherche multi-résolution
    # Utile si la résolution de BlueStacks est différente de quand tu as capturé les templates
    SCALES = [0.8, 0.9, 1.0, 1.1, 1.2]

    # ── Timing ───────────────────────────────────────────────────
    # Intervalle entre chaque scan de l'écran (en secondes)
    CHECK_INTERVAL = 2.0

    # Temps d'attente après avoir cliqué sur un bouton de fermeture
    # Laisse le temps à l'animation de fin de pub de se terminer
    CLOSE_WAIT = 1.0

    # ── Auto-save templates ───────────────────────────────────────
    # En dessous de ce score, le bot sauvegarde automatiquement un
    # nouveau template pour enrichir sa base de données.
    # 0.95 = sauvegarde uniquement si confiance < 95% 
    AUTO_SAVE_THRESHOLD = 0.95

    # Taille du rognage autour du bouton détecté (en pixels)
    # 15 = zone de 30x30 px centrée sur le bouton détecté
    AUTO_SAVE_MARGIN = 15

    # ── Package Android ──────────────────────────────────────────
    # Nom du package Android de Dragon City (ne pas modifier)
    DRAGON_CITY_PACKAGE = "es.socialpoint.DragonCity"

    # ── Debug ─────────────────────────────────────────────────────
    # Si True, sauvegarde un screenshot dans /debug/ à chaque pub détectée
    DEBUG_MODE = False

    @staticmethod
    def update_templates():
        """
        Rescanne le dossier templates/ et met à jour la liste en mémoire.
        Utile si tu ajoutes des fichiers manuellement pendant que le bot tourne.
        """
        Config.TEMPLATES = _load_templates()
        print(f"[CONFIG] Templates rechargés : {len(Config.TEMPLATES)} fichier(s)")