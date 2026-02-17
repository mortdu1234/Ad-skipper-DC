# 🐉 Dragon City — Ad Closer Bot

Bot Python qui ferme automatiquement les publicités dans Dragon City via ADB et BlueStacks.

---

## 📋 Sommaire

- [Comment ça fonctionne](#-comment-ça-fonctionne)
- [Prérequis](#-prérequis)
- [Installation](#-installation)
- [Configurer BlueStacks](#-configurer-bluestacks)
- [Capturer les templates](#-capturer-les-templates)
- [Lancer le bot](#-lancer-le-bot)
- [Configuration avancée](#-configuration-avancée)
- [Dépannage](#-dépannage)
- [Structure du projet](#-structure-du-projet)

---

## ⚙️ Comment ça fonctionne

```
BlueStacks (Dragon City)
        │
        │  ADB (Android Debug Bridge)
        │  ← screenshot de l'écran
        ▼
   [main.py]
        │
        │  OpenCV Template Matching
        │  ← compare l'écran avec tes templates PNG
        ▼
   Bouton trouvé ?
   ├── OUI → ADB input tap (x, y)  →  pub fermée ✅
   └── NON → attendre 2s, recommencer
```

### Les étapes en détail

1. **Screenshot** : Le bot capture l'écran de BlueStacks en mémoire via ADB, sans écrire de fichier (méthode `exec-out`, rapide).

2. **Template Matching** : OpenCV compare chaque template (image PNG du bouton de fermeture) avec le screenshot. Il teste plusieurs tailles pour s'adapter à n'importe quelle résolution.

3. **Score de confiance** : Si la ressemblance dépasse le seuil (par défaut 80%), le bouton est considéré comme trouvé.

4. **Tap ADB** : Le bot envoie un clic aux coordonnées du bouton via `adb shell input tap x y`.

5. **Attente** : Après le clic, le bot attend 1.5 secondes que la pub disparaisse, puis reprend la surveillance.

---

## 🔧 Prérequis

| Outil | Version minimale | Lien |
|-------|-----------------|------|
| Python | 3.10+ | https://www.python.org/downloads/ |
| Android Platform Tools (ADB) | Récent | https://developer.android.com/studio/releases/platform-tools |
| BlueStacks | 5.x recommandé | https://www.bluestacks.com/ |

---

## 📦 Installation

### 1. Clone ou télécharge le projet

```
dragon_city_bot/
├── main.py
├── config.py
├── capture_template.py
├── check_setup.py
├── requirements.txt
├── README.md
└── templates/        ← tu peupleras ce dossier
```

### 2. Installe les dépendances Python

```bash
pip install -r requirements.txt
```

### 3. Installe ADB (Android Platform Tools)

- Télécharge le ZIP depuis : https://developer.android.com/studio/releases/platform-tools
- Extrais dans un dossier, par exemple `C:\platform-tools\`
- Ajoute ce dossier à la variable d'environnement `PATH` :
  - Windows : Panneau de configuration → Système → Variables d'environnement → Path → Nouveau → colle le chemin
  - Vérifie en tapant `adb version` dans un terminal

---

## 🟦 Configurer BlueStacks

### Activer ADB dans BlueStacks

1. Ouvre **BlueStacks**
2. Va dans **Paramètres** (icône engrenage) → **Avancé**
3. Active l'option **Android Debug Bridge (ADB)**
4. Redémarre BlueStacks si demandé

### Trouver le bon port

BlueStacks utilise par défaut le port `5555`, mais ce peut être différent. Pour vérifier :

```bash
adb connect 127.0.0.1:5555
adb devices
```

Si ça ne fonctionne pas, essaie les autres ports : `5556`, `5565`, `5575`.

Tu peux aussi chercher le port avec :
```bash
# Windows
netstat -ano | findstr "5555"
```

---

## 📸 Capturer les templates

> Les templates sont des petites images PNG des boutons de fermeture de pub.
> C'est l'étape la plus importante : sans bons templates, le bot ne détecte rien.

### Méthode assistée (recommandée)

1. Lance Dragon City dans BlueStacks
2. Attends qu'une pub apparaisse
3. **Pendant que la pub est affichée**, ouvre un terminal et lance :

```bash
python capture_template.py
```

4. Une fenêtre s'ouvre avec le screenshot de l'écran
5. **Clique et glisse** pour entourer le bouton de fermeture (le X, Skip, etc.)
6. Appuie sur **Entrée** pour valider
7. Donne un nom au template (ex: `close_x`, `skip_ad`)
8. Le fichier PNG est sauvegardé dans `templates/`

### Répète pour chaque type de pub

Dragon City affiche plusieurs types de pubs avec des boutons différents :

| Type de pub | Bouton | Nom suggéré |
|-------------|--------|-------------|
| Pub vidéo classique | ✕ blanc en haut à droite | `close_x.png` |
| Pub interstitielle | ✕ sur fond sombre | `close_x_dark.png` |
| Pub "regarder pour gagner" | Skip | `skip_ad.png` |
| Pub plein écran | Close / Fermer | `close_button.png` |

### Conseils pour de bons templates

- **Capture juste le bouton**, avec peu de marge autour (5-10 px)
- **Évite de capturer le fond** qui peut changer selon la pub
- Si un bouton est raté, recapture-le et baisse le `THRESHOLD` à `0.70` dans `config.py`
- Capture le même bouton dans plusieurs pubs différentes pour plus de robustesse

---

## 🚀 Lancer le bot

### Vérification préalable

```bash
python check_setup.py
```

Ce script vérifie : Python, les dépendances, la connexion ADB, les templates et la config.

### Lancement

```bash
python main.py
```

Le bot affiche en console chaque pub fermée avec les coordonnées et le score de confiance.

### Arrêt

`Ctrl + C` dans le terminal. Un résumé (durée, nombre de pubs fermées) s'affiche.

---

## 🔧 Configuration avancée

Tous les paramètres se trouvent dans `config.py` :

```python
# Port BlueStacks
ADB_HOST = "127.0.0.1:5555"

# Seuil de détection (0.0 à 1.0)
# Baisse si des pubs sont ratées, monte si trop de faux positifs
THRESHOLD = 0.80

# Délai entre chaque scan (secondes)
CHECK_INTERVAL = 2.0

# Délai après avoir fermé une pub
CLOSE_WAIT = 1.5

# Mode debug : sauvegarde des screenshots dans /debug/ à chaque détection
DEBUG_MODE = False
```

---

## 🔍 Dépannage

### "adb : command not found"
→ ADB n'est pas dans le PATH. Vérifie l'installation d'Android Platform Tools.

### "cannot connect to 127.0.0.1:5555"
→ BlueStacks n'est pas ouvert, ou ADB n'est pas activé dans les paramètres BlueStacks.
→ Essaie un autre port : `5556`, `5565`, `5575`.

### Le bot ne détecte pas les pubs
→ Tes templates ne correspondent pas. Recapture-les avec `capture_template.py`.
→ Baisse le `THRESHOLD` à `0.70` dans `config.py`.
→ Active `DEBUG_MODE = True` pour voir les screenshots capturés.

### Le bot clique au mauvais endroit
→ La résolution de BlueStacks a changé depuis la capture des templates.
→ Change la résolution de BlueStacks pour correspondre à celle de la capture.
→ Les `SCALES` dans `config.py` aident à compenser les petites différences.

### Erreurs fréquentes "Timeout screenshot"
→ BlueStacks est surchargé ou a planté. Redémarre BlueStacks.

---

## 📁 Structure du projet

```
dragon_city_bot/
│
├── main.py                 # Boucle principale du bot
├── config.py               # Tous les paramètres (port, seuil, timing...)
├── capture_template.py     # Outil graphique pour capturer les boutons
├── check_setup.py          # Diagnostic de l'installation
├── requirements.txt        # Dépendances Python
├── README.md               # Ce fichier
│
├── templates/              # Tes templates PNG (à créer)
│   ├── close_x.png
│   ├── skip_ad.png
│   └── ...
│
└── debug/                  # Screenshots de debug (créé si DEBUG_MODE=True)
```

---

## 📝 Notes

- Ce bot ne modifie pas Dragon City, n'interagit qu'avec l'affichage via ADB.
- Il ne joue pas à ta place, il ferme uniquement les pubs.
- Fonctionne aussi avec d'autres jeux, il suffit de changer les templates.
