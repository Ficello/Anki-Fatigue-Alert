# Configuration — Alerte Fatigue & Speed Focus

Ce module surveille en temps réel votre rythme d'apprentissage et votre taux d'erreur afin de détecter l'épuisement cognitif, et intègre un cadenceur Speed Focus pour maintenir une concentration active. L'interface de paramétrage est organisée en deux onglets : **Général** (activation de la détection, fréquence & cooldown, et l'ensemble des réglages Speed Focus) et **Paramètres avancés** (seuils de déclenchement, fenêtres d'analyse et historique revlog).

Les préférences utilisateur sont enregistrées dans `user_files/config.json` (avec repli sur `config.json`) afin de préserver vos réglages lors des mises à jour. Ordre de priorité des minuteries : réglages globaux < surcharges d'options de paquet < règles par type de note / style de carte.

## Paramètres de détection de fatigue

- `enabled` (booléen) : active ou désactive globalement le module de surveillance de la fatigue.
- `window_size` (entier) : nombre de cartes récentes constituant la fenêtre glissante d'analyse immédiate.
- `baseline_cards` (entier) : nombre de cartes en début de session servant d'étalon de vitesse si l'historique revlog n'est pas disponible.
- `separate_red_thresholds` (booléen) : active la séparation des fenêtres, baselines et seuils de déclenchement entre les cartes vertes (révision) et les cartes rouges (apprentissage / réapprentissage).
- `time_ratio_threshold` (nombre) : ratio de ralentissement (temps médian divisé par la baseline) déclenchant une alerte pour les cartes vertes (et globalement si la séparation est désactivée).
- `error_rate_threshold` (nombre) : taux d'échec minimal sur la fenêtre glissante justifiant une alerte pour les cartes vertes (ex: `0.6` correspond à 60% d'erreurs sur cartes matures).
- `red_time_ratio_threshold` (nombre) : ratio de ralentissement spécifique déclenchant une alerte lors de la révision des cartes rouges (apprentissage / réapprentissage, par défaut `1.8`).
- `red_error_rate_threshold` (nombre) : taux d'échec minimal sur la fenêtre glissante justifiant une alerte lors de la révision des cartes rouges (par défaut `0.6`, soit 60%).
- `cooldown_minutes` (entier) : temps de pause minimal requis (en minutes) après une alerte avant qu'une nouvelle alerte ne puisse survenir.
- `cooldown_cards` (entier) : nombre de cartes consécutives devant être étudiées après une alerte avant d'autoriser une nouvelle notification.
- `min_cards_before_alert` (entier) : seuil de cartes à réviser avant d'autoriser la première alerte d'une session.
- `use_revlog_baseline` (booléen) : utilise l'historique des révisions antérieures de la collection pour calculer une cadence de référence personnalisée (séparée entre révisions et apprentissage).
- `revlog_baseline_days` (entier) : profondeur temporelle en jours utilisée pour l'analyse de l'historique revlog.
- `pause_tolerance_minutes` (nombre) : durée d'inactivité autorisée avant de considérer que la session a été interrompue.

## Paramètres Speed Focus (Cadenceur)

- `sfm_enabled` (booléen) : active le système de cadencement Speed Focus.
- `sfm_sound_enabled` (booléen) : émet un signal sonore discret lors des alertes de temps (`false` par défaut).
- `sfm_visual_enabled` (booléen) : active les animations visuelles d'alerte (halo / vignette rouge sur l'énoncé et orange sur la réponse, `true` par défaut). Si désactivé, évite tout flash ou coloration d'écran.
- `sfm_separate_red_thresholds` (booléen) : active des minuteries distinctes entre les cartes vertes (révisions) et les cartes rouges (apprentissage / réapprentissage, `false` par défaut).
- `sfm_alert_question_sec` (entier) : délai en secondes avant alerte visuelle/sonore sur l'énoncé pour les cartes vertes (`0` pour désactiver).
- `sfm_hint_enabled` (booléen) : interrupteur principal du caviardage (Mode « Indice ») en mode Speed Focus (`true` par défaut). Lorsqu'il est désactivé (`false`, depuis le menu `Outils > Alerte Fatigue` ou les paramètres centraux), le caviardage automatique est désactivé sur tous les types de cartes, quelles que soient les règles par type de carte.
- `sfm_hint_sec` (entier) : délai en secondes sur la question avant d'afficher l'indice (structure caviardée du verso sans retourner la carte) pour les cartes vertes (`0` pour affichage immédiat dès la question, par défaut `0`).
- `sfm_auto_reveal_sec` (entier) : délai total en secondes sur la question avant retournement automatique de la carte pour afficher la réponse complète sur les cartes vertes (`0` pour désactiver, par défaut `25`).
- `sfm_hint_notetype_rules` (dictionnaire) : règles personnalisées par type de note et modèle de carte pour la page d'indice (accessibles directement depuis le menu central `Outils > Alerte Fatigue > Paramètres...` ainsi que par clic droit en révision ; pré-configurées par défaut pour les champs des types de notes Anki EDN : `Basique-EDN-Picat-8b691`, `Syndrome-EDN-Picat-a47eb`, `Texte à trous-EDN-Picat-918aa`, `Sémiologie-EDN-Picat-f482c`) :
  - `fields` (dictionnaire `nom_du_champ -> "visible" | "redacted" | "hidden"`) : contrôle quels champs sont affichés en clair, caviardés ou masqués ;
  - `show_first_letter` (booléen, `false` par défaut) : affiche la première lettre de chaque ligne caviardée ;
  - `show_divider` (booléen, `true` par défaut) : affiche ou masque la ligne et le texte « Indice — Structure du verso » ;
  - `hint_enabled` / `alert_question_sec` / `hint_sec` / `auto_reveal_sec` (`null` par défaut) : surcharges optionnelles propres au style de carte ; par défaut (`null`), le style de carte suit les réglages globaux du menu central.
- `sfm_alert_answer_sec` (entier) : délai en secondes alloué à la lecture de la réponse avant notification pour les cartes vertes (`0` pour désactiver, par défaut `12`).
- `sfm_auto_action_sec` (entier) : temps en secondes avant l'exécution automatique d'une action de notation pour les cartes vertes (`0` pour désactiver).
- `sfm_red_alert_question_sec` (entier) : délai en secondes avant alerte sur l'énoncé pour les cartes rouges (`0` pour désactiver, par défaut `15`).
- `sfm_red_hint_sec` (entier) : délai en secondes sur la question avant d'afficher l'indice caviardé pour les cartes rouges (`0` pour désactiver, par défaut `10`).
- `sfm_red_auto_reveal_sec` (entier) : délai total en secondes sur la question avant retournement automatique de la carte pour les cartes rouges (`0` pour désactiver, par défaut `25`).
- `sfm_red_alert_answer_sec` (entier) : délai en secondes alloué à la lecture de la réponse avant notification pour les cartes rouges (`0` pour désactiver).
- `sfm_red_auto_action_sec` (entier) : temps en secondes avant l'exécution automatique d'une action de notation pour les cartes rouges (`0` pour désactiver).
- `sfm_auto_action` (chaîne) : action déclenchée automatiquement à l'issue du délai : `"none"` (aucune), `"again"` (À revoir), `"good"` (Correct), ou `"bury"` (Enfouir).
- `sfm_auto_skip` (booléen) : démarre le compte à rebours de l'action automatique dès la face question.
- `sfm_show_more_time_button` (booléen) : affiche un bouton de report de temps dans la barre inférieure de révision.
- `sfm_hotkey_more_time` (chaîne) : touche raccourci pour suspendre ou prolonger le chronomètre (par défaut `"Alt+P"`).
- `sfm_hotkey_show_hint` (chaîne) : raccourci clavier en révision pour afficher ou masquer immédiatement le caviardage (Mode « Indice »), même avant la fin du délai ou lorsque la minuterie Speed Focus est désactivée (par défaut `"c"`).
- `sfm_stop_on_typing` (booléen) : interrompt le décompte dès qu'une saisie textuelle est détectée dans un champ.
- `sfm_use_deck_conf_overrides` (booléen) : permet aux configurations personnalisées par paquet de primer sur les options globales (`autoAlert` / `autoAlertRed`, `autoHint` / `autoHintRed`, `autoAnswer` / `autoAnswerRed`, `autoAgain` / `autoAgainRed`, `autoAlertAnswer` / `autoAlertAnswerRed`).

## Configuration dédiée au deck Anki EDN (`edn_config.json`)

Un fichier séparé `edn_config.json` à la racine du greffon regroupe les options spécifiques à l'écosystème Anki EDN :

- `enabled` (booléen) : active l'adaptation spécifique Anki EDN (par défaut `true`).
- `hint_mode.preserve_tag_coloring` (booléen) : conserve la coloration par tag/rang/drapeau gérée par `Anki_EDN_Installer` et les styles CSS des cartes (classes `edn-rang-A/B/C` sur `.bar`/`.barHider`, bordures `borderColor` / `borderImage` sur `.section` et `.bar`) lors de l'affichage de l'indice caviardé.
- `hint_mode.rank_class_prefixes` (liste de chaînes) : préfixes des classes CSS de rang à propager (par défaut `["edn-rang-"]`).
- `hint_mode.sync_section_styles` / `hint_mode.sync_bar_styles` (listes de chaînes) : propriétés de style en ligne à copier depuis le recto actif vers les sections et barres de l'indice.
- `hint_mode.optional_containers` (liste de sélecteurs CSS) : conteneurs secondaires EDN masqués dans l'aperçu caviardé lorsqu'un contenu principal existe.
- `hint_mode.utility_ids` (liste de chaînes) : identifiants des blocs techniques masqués (`flagsData`, `tagsData`, `errorsData`).
