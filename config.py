"""
Config manager for Alerte Fatigue addon.
"""
import json
import os
import re
from .logger import log, log_error

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
_USER_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "user_files", "config.json")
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
    "red_time_ratio_threshold": 1.8,
    "red_error_rate_threshold": 0.6,
    # Cooldown après une alerte (minutes)
    "cooldown_minutes": 15,
    # Cooldown après une alerte (nombre de cartes)
    "cooldown_cards": 20,
    # Nombre minimum de cartes vues avant la première alerte possible
    "min_cards_before_alert": 19,
    # Utiliser le revlog du deck pour calculer la baseline historique
    "use_revlog_baseline": True,
    # Fenêtre temporelle (jours) pour la baseline revlog
    "revlog_baseline_days": 14,
    # Tolérance de pause courte : si l'user revient dans ce délai, la session continue
    "pause_tolerance_minutes": 2,

    # ── Speed Focus Mode ──
    "sfm_enabled": True,
    "sfm_sound_enabled": False,            # Option to enable or mute sound alert
    "sfm_visual_enabled": False,           # Option to enable or disable visual animations (red/orange vignette)
    "sfm_separate_red_thresholds": False,  # Distinct Speed Focus timers for red (learning) vs green (review) cards
    "sfm_hint_enabled": True,              # Master toggle for Hint Mode (allows 0s = immediate redaction)
    "sfm_alert_question_sec": 0,           # Alert on question (0 = disabled)
    "sfm_hint_sec": 0,                     # Show redacted hint after X seconds on question (0 = immediate if hint_enabled)
    "sfm_auto_reveal_sec": 25,             # Auto flip / reveal answer after Y seconds on question (0 = disabled)
    "sfm_alert_answer_sec": 12,            # Alert on reading answer (default 12s)
    "sfm_auto_action_sec": 0,              # Auto action delay (0 = disabled)
    "sfm_red_alert_question_sec": 15,      # Red card alert on question (0 = disabled)
    "sfm_red_hint_sec": 10,                # Red card show redacted hint after X seconds (0 = disabled)
    "sfm_red_auto_reveal_sec": 25,         # Red card auto flip / reveal answer after Y seconds (0 = disabled)
    "sfm_red_alert_answer_sec": 15,        # Red card alert on reading answer (default 15s)
    "sfm_red_auto_action_sec": 0,          # Red card auto action delay (0 = disabled)
    "sfm_hint_notetype_rules": {           # Per-notetype / per-template EDN hint mode presets
        "Basique-EDN-Picat-8b691 (AnkiCollab)": {
            "fields": {
                "Recto": "hidden",
                "Verso": "redacted",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Syndrome-EDN-Picat-a47eb (AnkiCollab)": {
            "fields": {
                "Nom": "hidden",
                "Description": "redacted",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Texte à trous-EDN-Picat-918aa (AnkiCollab)": {
            "fields": {
                "Texte": "hidden",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "Références": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1": {
            "fields": {
                "Recto": "hidden",
                "Verso": "redacted",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Sémiologie-EDN-Picat-f482c (AnkiCollab) :: Carte 1": {
            "fields": {
                "Illustration": "hidden",
                "Nom": "redacted",
                "Description": "redacted",
                "Infos supplémentaires": "redacted",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "redacted",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Syndrome-EDN-Picat-a47eb (AnkiCollab) :: Carte 2": {
            "fields": {
                "Nom": "redacted",
                "Description": "hidden",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Sémiologie-EDN-Picat-f482c (AnkiCollab) :: Carte 3": {
            "fields": {
                "Illustration": "redacted",
                "Nom": "redacted",
                "Description": "hidden",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
        "Syndrome-EDN-Picat-a47eb (AnkiCollab) :: Carte 1": {
            "fields": {
                "Nom": "hidden",
                "Description": "redacted",
                "Infos supplémentaires": "hidden",
                "Cartes liées": "hidden",
                "Sources": "hidden",
                "Mnemonics": "hidden",
                "Erreurs faites": "hidden",
                "Comments": "hidden",
                "Mots clés": "hidden",
                "References": "hidden",
            },
            "show_first_letter": False,
            "show_divider": False,
            "hint_enabled": None,
            "alert_question_sec": None,
            "hint_sec": None,
            "auto_reveal_sec": None,
            "red_alert_question_sec": None,
            "red_hint_sec": None,
            "red_auto_reveal_sec": None,
        },
    },
    "sfm_auto_action": "none",             # "again", "good", "bury", or "none"
    "sfm_auto_skip": False,                # Start action count on question side
    "sfm_show_more_time_button": False,    # Display button in reviewer bottom bar
    "sfm_hotkey_more_time": "Alt+P",       # Hotkey to pause timer
    "sfm_hotkey_show_hint": "c",           # Hotkey to toggle/show redacted hint on question side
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
    config["sfm_hint_notetype_rules"] = {
        str(k): _normalize_hint_rule(v)
        for k, v in DEFAULTS.get("sfm_hint_notetype_rules", {}).items()
        if isinstance(k, str) and isinstance(v, dict)
    }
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
        if "sfm_hint_enabled" not in migrated and ("sfm_hint_sec" in migrated or "sfm_red_hint_sec" in migrated):
            g_h = int(migrated.get("sfm_hint_sec", 10) or 0)
            r_h = int(migrated.get("sfm_red_hint_sec", g_h) or 0)
            if g_h == 0 and r_h == 0:
                config["sfm_hint_enabled"] = False
        if "sfm_hint_notetype_rules" in migrated:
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


_NT_TIMING_KEYS = (
    "alert_question_sec",
    "hint_sec",
    "auto_reveal_sec",
    "red_alert_question_sec",
    "red_hint_sec",
    "red_auto_reveal_sec",
)


def _normalize_hint_rule(raw: dict | None) -> dict:
    """Return a normalized copy of a per-notetype hint rule."""
    rule = {
        "fields": {},
        "show_first_letter": False,
        "show_divider": True,
        "hint_enabled": None,
        "alert_question_sec": None,
        "hint_sec": None,
        "auto_reveal_sec": None,
        "red_alert_question_sec": None,
        "red_hint_sec": None,
        "red_auto_reveal_sec": None,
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
    if raw.get("hint_enabled") is not None:
        rule["hint_enabled"] = bool(raw["hint_enabled"])
    for k in _NT_TIMING_KEYS:
        val = raw.get(k)
        if val is not None:
            try:
                rule[k] = max(0, int(val))
            except (TypeError, ValueError):
                pass
    return rule


def make_hint_rule_key(notetype_name: str, template_name: str = "") -> str:
    """Build the rule key for a note type and optional card template ('style de carte')."""
    nt = str(notetype_name or "").strip()
    tmpl = str(template_name or "").strip()
    if nt and tmpl:
        return f"{nt} :: {tmpl}"
    return nt


_RE_ANKICOLLAB_SUFFIX = re.compile(r"\s*\(AnkiCollab\)\s*$", re.IGNORECASE)


def _canonical_notetype_name(notetype_name: str) -> str:
    """Strip a trailing ' (AnkiCollab)' suffix so rules match with or without it."""
    return _RE_ANKICOLLAB_SUFFIX.sub("", str(notetype_name or "").strip()).strip()


def _split_hint_rule_key(rule_key: str) -> tuple[str, str]:
    """Split a hint rule key into (notetype_name, template_name)."""
    raw = str(rule_key or "").strip()
    if " :: " in raw:
        nt, tmpl = raw.split(" :: ", 1)
        return nt.strip(), tmpl.strip()
    return raw, ""


def _legacy_rule_conflicts_with_front(rule: dict, front_fields: list[str] | None) -> bool:
    """Return True if a legacy note-type rule marks a front field of this card as non-hidden."""
    if not front_fields:
        return False
    fields = rule.get("fields") or {}
    for fname in front_fields:
        mode = fields.get(fname)
        if mode in ("visible", "redacted"):
            return True
    return False


def get_hint_notetype_rule(
    notetype_name: str,
    cfg: dict | None = None,
    template_name: str = "",
    front_fields: list[str] | None = None,
) -> dict:
    """Return a normalized copy of the hint mode rule for a card template (with legacy note-type fallback)."""
    source_cfg = cfg if cfg is not None else get_config()
    rules = source_cfg.get("sfm_hint_notetype_rules")
    if not isinstance(rules, dict):
        return _normalize_hint_rule(None)

    tmpl_clean = str(template_name or "").strip()
    tmpl_key = make_hint_rule_key(notetype_name, tmpl_clean)
    if tmpl_clean and tmpl_key in rules:
        return _normalize_hint_rule(rules.get(tmpl_key))

    canon_nt = _canonical_notetype_name(notetype_name)
    if tmpl_clean and canon_nt:
        for k, v in rules.items():
            k_nt, k_tmpl = _split_hint_rule_key(k)
            if k_tmpl == tmpl_clean and _canonical_notetype_name(k_nt) == canon_nt:
                return _normalize_hint_rule(v)

    if notetype_name in rules:
        rule = _normalize_hint_rule(rules.get(notetype_name))
        if tmpl_clean and _legacy_rule_conflicts_with_front(rule, front_fields):
            # Legacy rule was configured for a different card template of this note type;
            # drop its field overrides so this card template uses its own front/back defaults.
            rule["fields"] = {}
        return rule

    if canon_nt:
        for k, v in rules.items():
            k_nt, k_tmpl = _split_hint_rule_key(k)
            if k_tmpl == "" and _canonical_notetype_name(k_nt) == canon_nt:
                rule = _normalize_hint_rule(v)
                if tmpl_clean and _legacy_rule_conflicts_with_front(rule, front_fields):
                    rule["fields"] = {}
                return rule

    return _normalize_hint_rule(None)


def update_hint_notetype_rule(
    notetype_name: str,
    *,
    template_name: str = "",
    field_updates: dict[str, str] | None = None,
    show_first_letter: bool | None = None,
    show_divider: bool | None = None,
    hint_enabled: bool | None = None,
    timing_updates: dict[str, int | None] | None = None,
    reset_fields: bool = False,
    reset_timing: bool = False,
) -> dict:
    """Update and persist the hint mode rule for a card template (or note type if no template)."""
    config = get_config()
    rules = config.get("sfm_hint_notetype_rules")
    if not isinstance(rules, dict):
        rules = {}
    else:
        rules = {k: _normalize_hint_rule(v) for k, v in rules.items() if isinstance(v, dict)}

    rule_key = make_hint_rule_key(notetype_name, template_name)
    if rule_key in rules:
        rule = _normalize_hint_rule(rules.get(rule_key))
    else:
        rule = get_hint_notetype_rule(notetype_name, cfg=config, template_name=template_name)
    if reset_fields:
        rule["fields"] = {}
    if reset_timing:
        rule["hint_enabled"] = None
        for k in _NT_TIMING_KEYS:
            rule[k] = None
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
    if hint_enabled is not None:
        rule["hint_enabled"] = bool(hint_enabled)
    if timing_updates:
        for k, v in timing_updates.items():
            if k in _NT_TIMING_KEYS:
                rule[k] = max(0, int(v)) if v is not None else None

    rules[rule_key] = rule
    config["sfm_hint_notetype_rules"] = rules
    save_config(config)
    return _normalize_hint_rule(rule)


def count_hint_timing_overrides(cfg: dict | None = None) -> int:
    """Count how many per-card-type rules define at least one custom timing override."""
    source_cfg = cfg if cfg is not None else get_config()
    rules = source_cfg.get("sfm_hint_notetype_rules")
    if not isinstance(rules, dict):
        return 0
    count = 0
    for v in rules.values():
        if isinstance(v, dict) and any(v.get(k) is not None for k in _NT_TIMING_KEYS):
            count += 1
    return count


def clear_hint_timing_overrides(
    cfg: dict,
    keys: tuple[str, ...] | list[str] | None = None,
) -> int:
    """Clear per-card-type timing overrides (in-place on cfg) while keeping field/display rules."""
    rules = cfg.get("sfm_hint_notetype_rules")
    if not isinstance(rules, dict):
        return 0
    target_keys = tuple(k for k in (keys if keys is not None else _NT_TIMING_KEYS) if k in _NT_TIMING_KEYS)
    if not target_keys:
        return 0
    cleared = 0
    new_rules = {}
    for rk, rv in rules.items():
        if not isinstance(rv, dict):
            continue
        norm = _normalize_hint_rule(rv)
        changed = False
        for tk in target_keys:
            if norm.get(tk) is not None:
                norm[tk] = None
                changed = True
        if changed:
            cleared += 1
        new_rules[str(rk)] = norm
    cfg["sfm_hint_notetype_rules"] = new_rules
    return cleared


def get_config() -> dict:
    """Load config from user_files/config.json (falling back to config.json), merging with defaults."""
    global _CACHED_CONFIG
    if _CACHED_CONFIG is not None:
        return _CACHED_CONFIG
    saved = None
    load_path = _USER_CONFIG_PATH if os.path.exists(_USER_CONFIG_PATH) else _CONFIG_PATH
    if os.path.exists(load_path):
        try:
            with open(load_path, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except Exception as e:
            log_error(f"Config: failed to load {os.path.basename(load_path)}: {e}")
    _CACHED_CONFIG = merge_config_with_defaults(saved)
    return _CACHED_CONFIG


def save_config(config: dict):
    """Save config to user_files/config.json so add-on updates never overwrite user settings."""
    global _CACHED_CONFIG
    _CACHED_CONFIG = dict(config)
    try:
        os.makedirs(os.path.dirname(_USER_CONFIG_PATH), exist_ok=True)
        with open(_USER_CONFIG_PATH, "w", encoding="utf-8") as f:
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
