# Alerte Fatigue & Speed Focus pour Anki

Optimisez l'efficacité de vos révisions, prévenez l'épuisement cognitif et maintenez un rythme constant grâce au cadenceur **Speed Focus** intégré.

---

## Démarrage rapide en 30 secondes

1. Installez l'extension via AnkiWeb (code **`1071808091`**) et redémarrez Anki.
2. Révisez normalement : l'algorithme compare en temps réel vos 5 dernières cartes à votre vitesse de référence sur 14 jours.
3. Ajustez la sensibilité, le cadenceur *Speed Focus* et le **Mode « Indice »** dans **`Outils > Alerte Fatigue > Paramètres...`**.

![Alerte Fatigue en mode clair et sombre](docs/images/alert_dark_light.png)

---

## Toutes les fonctionnalités

### 1. Détection intelligente de fatigue
- **Fenêtre glissante & référence 14 jours** : compare les 5 dernières cartes avec votre cadence historique (`revlog` sur 14 jours, ou les premières cartes de session).
- **Notification non bloquante** : apparaît dans le coin supérieur droit sans bloquer la barre d'espace ni les touches `1`, `2`, `3`, `4`.
- **3 choix auto-apprenants** :
  1. **Oui — Faire une pause** : valide la fatigue cognitive, suspend les minuteries Speed Focus et quitte la révision vers l'aperçu du paquet.
  2. **Fatigue, mais je continue** : enregistre l'état de fatigue sans interrompre vos cartes.
  3. **L'algorithme se trompe** : signale un faux positif et abaisse immédiatement la sensibilité pour la session.
- **Signalement manuel d'arrêt** : dans `Outils > Alerte Fatigue > Signaler un arrêt pour fatigue`, vous pouvez enregistrer manuellement une pause fatigue pour entraîner le modèle.

### 2. Module Speed Focus complet (Cadenceur)
- **Chronomètre en barre inférieure** : compte à rebours discret pendant la révision.
- **Alertes sonores & visuelles** : son (`alert.mp3`) et halo/vignette rouge sur l'énoncé, orange sur la réponse.
- **Indice, retournement & action automatiques** : deux minuteries indépendantes sur la question — **Afficher l'indice après** (*X* s, par défaut 1 s, `0` = immédiat) et **Afficher la réponse après** (*Y* s, par défaut 25 s, `0` = désactivé) — suivies d'une action automatique configurable (`none`, `again`, `good`, `bury`) et de l'option `auto_skip` dès la face question.
- **Bouton & raccourci « Plus de temps »** : prolonge ou suspend le chronomètre (`P` par défaut).
- **Pauses intelligentes** : arrêt automatique pendant une saisie clavier (`sfm_stop_on_typing`) ou l'ouverture d'un dialogue.
- **Surcharges par groupe d'options de paquet** (`sfm_use_deck_conf_overrides`) : prend en charge `autoAlert`, `autoHint`, `autoAnswer`, `autoAgain`, `autoAction`, `autoSkip` et `autoAlertAnswer`.

### 3. Mode « Indice » — Caviardage structuré du verso
- **Activation directe par minuterie** : réglez simplement **Afficher l'indice après** (*X* s) pour afficher la charpente de la carte avec le texte caviardé sans retourner la carte (`0` = désactivé).
- **Configuration par type de note (menu central & clic droit)** : sélectionnez n'importe quel type de note / modèle de carte directement depuis `Outils > Alerte Fatigue > Paramètres...` (ou par clic droit en révision) pour choisir champ par champ ce qui est *affiché*, *caviardé* ou *masqué*, et ajuster si besoin des minuteries dédiées (sauvegardées dans `user_files/config.json` pour survivre aux mises à jour).
- **Contrôle global prioritaire** : la bascule `Outils > Alerte Fatigue > Activer l'indice caviardé` (ou la case correspondante dans les paramètres centraux) désactive ou réactive globalement le caviardage sur tous les types de cartes ; modifier une minuterie dans le menu central l'applique immédiatement à l'ensemble des cartes.
- **Aide progressive** : option pour afficher la **1re lettre** de chaque ligne caviardée, séparateur visuel « Indice », et retournement complet automatique via **Afficher la réponse après** (*Y* s).

![Aperçu du Mode Indice (verso caviardé avec 1re lettre)](docs/images/hint_mode_preview.png)
![Configuration du Mode Indice par type de note](docs/images/hint_config_dialog.png)

### 4. Bascules rapides (`Outils > Alerte Fatigue`)
Activez/désactivez en 1 clic : la détection de fatigue, le mode Speed Focus, les animations visuelles et le mode « Indice ».

---

## Paramètres principaux (`config.json`)

| Paramètre | Défaut | Rôle |
| :--- | :--- | :--- |
| `min_cards_before_alert` | `19` | Cartes minimales avant la 1re alerte |
| `time_ratio_threshold` | `1.8` | Alerte si le temps médian ralentit de 80 % |
| `error_rate_threshold` | `0.6` | Alerte si plus de 60 % d'échecs récents |
| `cooldown_minutes` / `cooldown_cards` | `15` / `20` | Délai minimal entre deux alertes |
| `sfm_enabled` | `true` | Active le cadenceur Speed Focus |
| `sfm_hint_sec` / `sfm_auto_reveal_sec` | `1` / `25` | Délai indice caviardé / retournement auto (s) |
| `sfm_hotkey_more_time` | `"p"` | Raccourci Pause / Plus de temps |
| `sfm_hotkey_show_hint` | `"c"` | Raccourci Caviardage / Mode Indice (révision) |

---

## Raccourci clavier

- **`P`** (en révision) : Pause / Plus de temps (*Speed Focus*).  
  *Note :* si vous utilisez également *Lier les Cartes* (qui utilise `P` pour prévisualiser les liens), personnalisez l'une des deux touches via *Customize Keyboard Shortcuts Enhanced* (`353547840`).
- **`C`** (en révision) : Afficher / masquer immédiatement le **caviardage (Mode Indice)** sur la face question, même avant la fin du délai configuré ou lorsque la minuterie est désactivée.

---

## Installation & Liens

- **AnkiWeb** : code **`1071808091`**
- **Compatibilité** : Anki 23.10+, 24.x, 25.x+ (Qt5 & Qt6, clair/sombre, 17 langues)
- **Code source** : [github.com/Ficello/Anki-Fatigue-Alert](https://github.com/Ficello/Anki-Fatigue-Alert) (Licence MIT)
