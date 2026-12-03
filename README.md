# Alerte Fatigue & Speed Focus pour Anki

Optimisez l'efficacité de vos révisions, prévenez l'épuisement cognitif et maintenez un rythme constant grâce au cadenceur **Speed Focus** intégré.

---

## Démarrage rapide en 30 secondes

1. Installez l'extension via AnkiWeb (code **`1071808091`**) et redémarrez Anki.
2. Révisez normalement : l'algorithme compare en temps réel vos 5 dernières cartes à votre vitesse de référence sur 30 jours.
3. Ajustez la sensibilité et le cadenceur *Speed Focus* dans **`Outils > Alerte Fatigue > Paramètres...`**.

---

## Toutes les fonctionnalités

### 1. Détection intelligente de fatigue
- **Fenêtre glissante & référence 30 jours** : compare les 5 dernières cartes avec votre cadence historique (`revlog` sur 30 jours, ou les premières cartes de session).
- **Notification non bloquante** : apparaît dans le coin supérieur droit sans bloquer la barre d'espace ni les touches `1`, `2`, `3`, `4`.
- **3 choix auto-apprenants** :
  1. **Oui — Faire une pause** : valide la fatigue cognitive et suspend temporairement la session.
  2. **Fatigue, mais je continue** : enregistre l'état de fatigue sans interrompre vos cartes.
  3. **L'algorithme se trompe** : signale un faux positif et abaisse immédiatement la sensibilité pour la session.
- **Signalement manuel d'arrêt** : dans `Outils > Alerte Fatigue > Signaler un arrêt pour fatigue`, vous pouvez enregistrer manuellement une pause fatigue pour entraîner le modèle.

### 2. Module Speed Focus complet (Cadenceur)
- **Chronomètre en barre inférieure** : compte à rebours discret pendant la révision.
- **Alertes sonores & visuelles** : son (`alert.mp3`) et halo/vignette rouge sur l'énoncé, orange sur la réponse.
- **Retournement & action automatiques** : retournement après *X* secondes (ou **Mode « Indice »** : affiche la structure du verso avec le texte caviardé sans retourner la carte, avec clic droit personnalisable par type de note : champs affichés/caviardés/masqués, 1re lettre de chaque ligne caviardée, affichage du séparateur « Indice », règles de temps et retournement automatique après *X* secondes d'indice), action automatique configurable (`none`, `again`, `good`, `bury`), et option `auto_skip` dès la face question.
- **Bouton & raccourci « Plus de temps »** : prolonge ou suspend le chronomètre (`P` par défaut).
- **Pauses intelligentes** : arrêt automatique pendant une saisie clavier (`sfm_stop_on_typing`) ou l'ouverture d'un dialogue.
- **Surcharges par groupe d'options de paquet** (`sfm_use_deck_conf_overrides`) : prend en charge `autoAlert`, `autoAnswer`, `autoAgain`, `autoAction`, `autoSkip` et `autoAlertAnswer`.

### 3. Bascules rapides (`Outils > Alerte Fatigue`)
Activez/désactivez en 1 clic : la détection de fatigue, le mode Speed Focus, les animations visuelles et le mode « Indice ».

---

## Paramètres principaux (`config.json`)

| Paramètre | Défaut | Rôle |
| :--- | :--- | :--- |
| `min_cards_before_alert` | `19` | Cartes minimales avant la 1re alerte |
| `time_ratio_threshold` | `1.8` | Alerte si le temps médian ralentit de 80 % |
| `error_rate_threshold` | `0.6` | Alerte si plus de 60 % d'échecs récents |
| `cooldown_minutes` / `cooldown_cards` | `15` / `15` | Délai minimal entre deux alertes |
| `sfm_enabled` | `false` | Active le cadenceur Speed Focus |
| `sfm_hotkey_more_time` | `"p"` | Raccourci Pause / Plus de temps |

---

## Raccourci clavier

- **`P`** (en révision) : Pause / Plus de temps (*Speed Focus*).  
  *Note :* si vous utilisez également *Lier les Cartes* (qui utilise `P` pour prévisualiser les liens), personnalisez l'une des deux touches via *Customize Keyboard Shortcuts Enhanced* (`353547840`).

---

## Installation & Liens

- **AnkiWeb** : code **`1071808091`**
- **Compatibilité** : Anki 23.10+, 24.x, 25.x+ (Qt5 & Qt6, clair/sombre, 17 langues)
- **Code source** : [github.com/Ficello/Anki-Fatigue-Alert](https://github.com/Ficello/Anki-Fatigue-Alert) (Licence MIT)
