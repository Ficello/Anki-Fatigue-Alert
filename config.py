"""
Config manager for Alerte Fatigue addon.
"""
import json
import os
from .logger import log, log_error

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
_EDN_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "edn_config.json")

DEFAULTS = {
    "enabled": True,
    # Fenêtre glissante : nombre de dernières cartes analysées
    "window_size": 5,
    # Nombre de cartes de session utilisées pour la baseline (si pas d'historique)
    "baseline_cards": 10,
    # Ratio temps moyen (fenêtre / baseline) déclenchant une alerte
    "time_ratio_threshold": 1.8,
    # Taux d'échec (ease=1) sur la fenêtre déclenchant une alerte
    "error_rate_threshold": 0.6,
    # Seuils distincts pour les cartes rouges (apprentissage / réapprentissage)
    "separate_red_thresholds": True,
    "red_time_ratio_threshold": 2.0,
    "red_error_rate_threshold": 0.75,
    # Cooldown après une alerte (minutes)
    "cooldown_minutes": 15,
    # Cooldown après une alerte (nombre de cartes)
    "cooldown_cards": 20,
    # Nombre minimum de cartes vues avant la première alerte possible
    "min_cards_before_alert": 15,
    # Utiliser le revlog du deck pour calculer la baseline historique
    "use_revlog_baseline": True,
    # Fenêtre temporelle (jours) pour la baseline revlog
    "revlog_baseline_days": 14,
    # Tolérance de pause courte : si l'user revient dans ce délai, la session continue
    "pause_tolerance_minutes": 2,

    # ── Speed Focus Mode ──
    "sfm_enabled": True,
    "sfm_sound_enabled": True,             # Option to enable or mute sound alert
    "sfm_visual_enabled": True,            # Option to enable or disable visual animations (red/orange vignette)
    "sfm_separate_red_thresholds": True,   # Distinct Speed Focus timers for red (learning) vs green (review) cards
    "sfm_alert_question_sec": 0,           # Alert on question (0 = disabled)
    "sfm_hint_sec": 10,                    # Show redacted hint after X seconds on question (0 = disabled)
    "sfm_auto_reveal_sec": 25,             # Auto flip / reveal answer after Y seconds on question (0 = disabled)
    "sfm_alert_answer_sec": 15,            # Alert on reading answer (default 15s)
    "sfm_auto_action_sec": 0,              # Auto action delay (0 = disabled)
    "sfm_red_alert_question_sec": 0,       # Red card alert on question (0 = disabled)
    "sfm_red_hint_sec": 10,                # Red card show redacted hint after X seconds (0 = disabled)
    "sfm_red_auto_reveal_sec": 25,         # Red card auto flip / reveal answer after Y seconds (0 = disabled)
    "sfm_red_alert_answer_sec": 15,        # Red card alert on reading answer (default 15s)
    "sfm_red_auto_action_sec": 0,          # Red card auto action delay (0 = disabled)
    "sfm_hint_notetype_rules": {},         # Per-notetype hint mode rules (fields, show_first_letter, show_divider)
    "sfm_auto_action": "again",            # "again", "good", "bury", or "none"
    "sfm_auto_skip": False,                # Start action count on question side
    "sfm_show_more_time_button": True,     # Display button in reviewer bottom bar
    "sfm_hotkey_more_time": "p",           # Hotkey to pause timer
    "sfm_stop_on_typing": True,            # Suspend timer when typing answer
    "sfm_use_deck_conf_overrides": True,   # Allow deck options to override if present
}


_RED_FALLBACK_PAIRS = (
    ("time_ratio_threshold", "red_time_ratio_threshold"),
    ("error_rate_threshold", "red_error_rate_threshold"),
    ("sfm_alert_question_sec", "sfm_red_alert_question_sec"),
    ("sfm_hint_sec", "sfm_red_hint_sec"),
    ("sfm_auto_reveal_sec", "sfm_red_auto_reveal_sec"),
    ("sfm_alert_answer_sec", "sfm_red_alert_answer_sec"),
    ("sfm_auto_action_sec", "sfm_red_auto_action_sec"),
)


_CACHED_CONFIG = None
_CACHED_EDN_CONFIG = None

EDN_DEFAULTS = {
    "enabled": True,
    "hint_mode": {
        "preserve_tag_coloring": True,
        "rank_class_prefixes": ["edn-rang-"],
        "sync_section_styles": ["borderColor", "borderImage"],
        "sync_bar_styles": ["borderColor", "borderImage"],
        "optional_containers": [
            "#mnemonicsMegaContainer",
            "#erreursFaitesMegaContainer",
            "#infoSupplementairesMegaContainer",
            "#cartesLieesMegaContainer",
            "#tagsMegaContainer",
            "#sourcesMegaContainer",
            "#commentsMegaContainer",
        ],
        "utility_ids": ["flagsData", "tagsData", "errorsData"],
    },
}


def merge_edn_config_with_defaults(saved: dict | None) -> dict:
    """Merge saved EDN config with EDN_DEFAULTS, deep-merging hint_mode."""
    merged = {
        "enabled": EDN_DEFAULTS["enabled"],
        "hint_mode": dict(EDN_DEFAULTS["hint_mode"]),
    }
    if not saved:
        return merged
    if "enabled" in saved:
        merged["enabled"] = bool(saved["enabled"])
    if isinstance(saved.get("hint_mode"), dict):
        merged["hint_mode"].update(saved["hint_mode"])
    return merged


def get_edn_config(reload: bool = False) -> dict:
    """Load edn_config.json from disk, merging with EDN_DEFAULTS."""
    global _CACHED_EDN_CONFIG
    if _CACHED_EDN_CONFIG is not None and not reload:
        return _CACHED_EDN_CONFIG
    saved = None
    if os.path.exists(_EDN_CONFIG_PATH):
        try:
            with open(_EDN_CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except Exception as e:
            log_error(f"Config: failed to load edn_config.json: {e}")
    _CACHED_EDN_CONFIG = merge_edn_config_with_defaults(saved)
    return _CACHED_EDN_CONFIG


def merge_config_with_defaults(saved: dict | None) -> dict:
    """Merge saved config with DEFAULTS, migrating legacy hint keys and backfilling missing red keys."""
    config = DEFAULTS.copy()
    config["sfm_hint_notetype_rules"] = {}
    if saved:
        migrated = dict(saved)
        legacy_hint_mode = migrated.pop("sfm_auto_reveal_hint_mode", None)
        legacy_flip = migrated.pop("sfm_hint_auto_flip_sec", None)
        legacy_red_flip = migrated.pop("sfm_red_hint_auto_flip_sec", None)
        migrated.pop("_last_sfm_hint_sec", None)

        if "sfm_hint_sec" not in migrated and legacy_hint_mode is not None:
            old_rev = int(migrated.get("sfm_auto_reveal_sec", 0) or 0)
            old_flip = int(legacy_flip or 0)
            if legacy_hint_mode:
                migrated["sfm_hint_sec"] = old_rev
                migrated["sfm_auto_reveal_sec"] = (old_rev + old_flip) if (old_rev > 0 and old_flip > 0) else 0
            else:
                migrated["sfm_hint_sec"] = 0

        if "sfm_red_hint_sec" not in migrated and legacy_hint_mode is not None:
            if "sfm_red_auto_reveal_sec" in migrated or legacy_red_flip is not None:
                old_red_rev = int(
                    migrated.get("sfm_red_auto_reveal_sec", saved.get("sfm_auto_reveal_sec", 0)) or 0
                )
                old_red_flip = int(
                    legacy_red_flip if legacy_red_flip is not None else (legacy_flip or 0)
                )
                if legacy_hint_mode:
                    migrated["sfm_red_hint_sec"] = old_red_rev
                    migrated["sfm_red_auto_reveal_sec"] = (
                        (old_red_rev + old_red_flip) if (old_red_rev > 0 and old_red_flip > 0) else 0
                    )
                else:
                    migrated["sfm_red_hint_sec"] = 0

        config.update(migrated)
        raw_rules = migrated.get("sfm_hint_notetype_rules")
        if isinstance(raw_rules, dict):
            config["sfm_hint_notetype_rules"] = {
                str(k): _normalize_hint_rule(v)
                for k, v in raw_rules.items()
                if isinstance(k, str) and isinstance(v, dict)
            }
        else:
            config["sfm_hint_notetype_rules"] = {}
        for base_key, red_key in _RED_FALLBACK_PAIRS:
            if red_key not in migrated and base_key in migrated:
                config[red_key] = migrated[base_key]
    return config


def _normalize_hint_rule(raw: dict | None) -> dict:
    """Return a normalized copy of a per-notetype hint rule."""
    rule = {
        "fields": {},
        "show_first_letter": False,
        "show_divider": True,
    }
    if not isinstance(raw, dict):
        return rule
    raw_fields = raw.get("fields")
    if isinstance(raw_fields, dict):
        rule["fields"] = {
            str(k): str(v)
            for k, v in raw_fields.items()
            if v in ("visible", "redacted", "hidden")
        }
    if "show_first_letter" in raw:
        rule["show_first_letter"] = bool(raw["show_first_letter"])
    if "show_divider" in raw:
        rule["show_divider"] = bool(raw["show_divider"])
    return rule


def get_hint_notetype_rule(notetype_name: str, cfg: dict | None = None) -> dict:
    """Return a normalized copy of the hint mode rule for a note type."""
    source_cfg = cfg if cfg is not None else get_config()
    rules = source_cfg.get("sfm_hint_notetype_rules")
    if isinstance(rules, dict) and notetype_name in rules:
        return _normalize_hint_rule(rules.get(notetype_name))
    return _normalize_hint_rule(None)


def update_hint_notetype_rule(
    notetype_name: str,
    *,
    field_updates: dict[str, str] | None = None,
    show_first_letter: bool | None = None,
    show_divider: bool | None = None,
    reset_fields: bool = False,
) -> dict:
    """Update and persist the hint mode rule for a note type."""
    config = get_config()
    rules = config.get("sfm_hint_notetype_rules")
    if not isinstance(rules, dict):
        rules = {}
    else:
        rules = {k: _normalize_hint_rule(v) for k, v in rules.items() if isinstance(v, dict)}

    rule = _normalize_hint_rule(rules.get(notetype_name))
    if reset_fields:
        rule["fields"] = {}
    if field_updates:
        for fname, mode in field_updates.items():
            if mode in ("visible", "redacted", "hidden"):
                rule["fields"][str(fname)] = mode
            else:
                rule["fields"].pop(str(fname), None)
    if show_first_letter is not None:
        rule["show_first_letter"] = bool(show_first_letter)
    if show_divider is not None:
        rule["show_divider"] = bool(show_divider)

    rules[notetype_name] = rule
    config["sfm_hint_notetype_rules"] = rules
    save_config(config)
    return _normalize_hint_rule(rule)


def get_config() -> dict:
    """Load config from disk, merging with defaults."""
    global _CACHED_CONFIG
    if _CACHED_CONFIG is not None:
        return _CACHED_CONFIG
    saved = None
    if os.path.exists(_CONFIG_PATH):
        try:
            with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except Exception as e:
            log_error(f"Config: failed to load config.json: {e}")
    _CACHED_CONFIG = merge_config_with_defaults(saved)
    return _CACHED_CONFIG


def save_config(config: dict):
    """Save config to disk."""
    global _CACHED_CONFIG
    _CACHED_CONFIG = dict(config)
    try:
        with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        log("Config: saved.")
    except Exception as e:
        log_error(f"Config: failed to save: {e}")


def get_value(key: str):
    """Get a single config value."""
    return get_config().get(key, DEFAULTS.get(key))


def set_value(key: str, value):
    """Set and persist a single config value."""
    config = get_config()
    config[key] = value
    save_config(config)
