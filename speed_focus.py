"""
Speed Focus Mode integration for Alerte Fatigue (Anki EDN).

Features:
  - Question alert timer: alerts after X seconds on question side
  - Auto reveal answer: automatically reveals answer after X seconds
  - Answer reading alert: alerts after X seconds of reading answer (e.g. 15s)
  - Auto action: automatically rates card (again, good, bury) after X seconds
  - Configurable sound alert: ability to enable or mute sound (visual-only alert)
  - Bottom bar countdown display and "More time" button / shortcut
  - Auto-suspend timers when typing answer, opening dialogs, or switching apps
  - Deck options override compatibility
"""
import html
import json
import os
import re
from typing import TYPE_CHECKING, Any, Callable, List, Tuple, Union

import aqt
from anki.hooks import wrap
from aqt import gui_hooks, mw
from aqt.reviewer import Reviewer, ReviewerBottomBar
from aqt.utils import tooltip

from .config import (
    get_config,
    get_edn_config,
    get_hint_notetype_rule,
    set_value,
    update_hint_notetype_rule,
)
from .deck_utils import get_card_color_mode
from .i18n import tr
from .logger import log, log_error
from .screen_overlay import trigger_screen_overlay, stop_screen_overlay

if TYPE_CHECKING:
    from aqt.webview import WebContent
    from anki.cards import Card

# Module identity & directories
MODULE_ADDON = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
PATH_ADDON = os.path.dirname(os.path.abspath(__file__))
PATH_USERFILES = os.path.join(PATH_ADDON, "user_files")
PATH_SOUNDS = os.path.join(PATH_ADDON, "sounds")

# Sound file resolution
DEFAULT_ALERT_PATH = os.path.join(PATH_SOUNDS, "alert.mp3")
USER_ALERT_PATH = os.path.join(PATH_USERFILES, "alert.mp3")


def get_alert_sound_path() -> str:
    """Return path to alert sound file (user custom if present, else default)."""
    if os.path.exists(USER_ALERT_PATH):
        return USER_ALERT_PATH
    if os.path.exists(DEFAULT_ALERT_PATH):
        return DEFAULT_ALERT_PATH
    # Fallback to legacy SFM directory if exists
    legacy_path = os.path.join(
        os.path.dirname(PATH_ADDON), "1046608507", "sounds", "alert.mp3"
    )
    if os.path.exists(legacy_path):
        return legacy_path
    return DEFAULT_ALERT_PATH


PYCMD_PREFIX = "fa_sfm:"


# ------------------------------------------------------------------
# Audio playback
# ------------------------------------------------------------------
def play_alert_sound():
    """Play alert sound if sound alert is enabled."""
    cfg = get_config()
    if not cfg.get("sfm_sound_enabled", True):
        return

    try:
        from aqt.sound import av_player
        sound_path = get_alert_sound_path()
        if os.path.exists(sound_path):
            av_player.clear_queue_and_maybe_interrupt()
            av_player.play_file(sound_path)
        else:
            log(f"SpeedFocus: sound file not found at {sound_path}")
    except Exception as e:
        log_error(f"SpeedFocus: play_alert_sound error: {e}")


# ------------------------------------------------------------------
# Config resolution per card / deck
# ------------------------------------------------------------------
def get_sfm_config_for_card(card: Union["Card", None]) -> dict:
    """
    Resolve Speed Focus configuration for the given card,
    merging global settings (and red vs green card thresholds) with per-deck settings if enabled.
    """
    global_cfg = get_config()
    card_mode = get_card_color_mode(card) if card is not None else "green"
    use_red = (
        bool(global_cfg.get("sfm_separate_red_thresholds", True))
        and card is not None
        and card_mode == "red"
    )

    if use_red:
        alert_q = int(global_cfg.get("sfm_red_alert_question_sec", global_cfg.get("sfm_alert_question_sec", 0)))
        hint_sec = int(global_cfg.get("sfm_red_hint_sec", global_cfg.get("sfm_hint_sec", 10)))
        auto_rev = int(global_cfg.get("sfm_red_auto_reveal_sec", global_cfg.get("sfm_auto_reveal_sec", 25)))
        alert_a = int(global_cfg.get("sfm_red_alert_answer_sec", global_cfg.get("sfm_alert_answer_sec", 15)))
        auto_act_sec = int(global_cfg.get("sfm_red_auto_action_sec", global_cfg.get("sfm_auto_action_sec", 0)))
    else:
        alert_q = int(global_cfg.get("sfm_alert_question_sec", 0))
        hint_sec = int(global_cfg.get("sfm_hint_sec", 10))
        auto_rev = int(global_cfg.get("sfm_auto_reveal_sec", 25))
        alert_a = int(global_cfg.get("sfm_alert_answer_sec", 15))
        auto_act_sec = int(global_cfg.get("sfm_auto_action_sec", 0))

    res = {
        "enabled": bool(global_cfg.get("sfm_enabled", True)),
        "hint_enabled": bool(global_cfg.get("sfm_hint_enabled", True)),
        "sound_enabled": bool(global_cfg.get("sfm_sound_enabled", True)),
        "visual_enabled": bool(global_cfg.get("sfm_visual_enabled", True)),
        "card_mode": "red" if use_red else "green",
        "alert_question_sec": alert_q,
        "hint_sec": hint_sec,
        "auto_reveal_sec": auto_rev,
        "alert_answer_sec": alert_a,
        "auto_action_sec": auto_act_sec,
        "auto_action": str(global_cfg.get("sfm_auto_action", "again")).lower(),
        "auto_skip": bool(global_cfg.get("sfm_auto_skip", False)),
        "show_button": bool(global_cfg.get("sfm_show_more_time_button", True)),
        "hotkey": str(global_cfg.get("sfm_hotkey_more_time", "Alt+P")),
        "stop_on_typing": bool(global_cfg.get("sfm_stop_on_typing", True)),
    }

    if card and global_cfg.get("sfm_use_deck_conf_overrides", True):
        try:
            if mw and mw.col:
                deck_id = getattr(card, "odid", None) or getattr(card, "did", None)
                if deck_id:
                    try:
                        deck_conf = mw.col.decks.config_dict_for_deck_id(deck_id)
                    except AttributeError:
                        deck_conf = mw.col.decks.confForDid(deck_id)

                    if deck_conf:
                        if use_red:
                            if deck_conf.get("autoAlertRed", 0) > 0:
                                res["alert_question_sec"] = int(deck_conf["autoAlertRed"])
                            if deck_conf.get("autoHintRed", 0) > 0:
                                res["hint_sec"] = int(deck_conf["autoHintRed"])
                            if deck_conf.get("autoAnswerRed", 0) > 0:
                                res["auto_reveal_sec"] = int(deck_conf["autoAnswerRed"])
                            if deck_conf.get("autoAgainRed", 0) > 0:
                                res["auto_action_sec"] = int(deck_conf["autoAgainRed"])
                            if deck_conf.get("autoAlertAnswerRed", 0) > 0:
                                res["alert_answer_sec"] = int(deck_conf["autoAlertAnswerRed"])
                        else:
                            if deck_conf.get("autoAlert", 0) > 0:
                                res["alert_question_sec"] = int(deck_conf["autoAlert"])
                            if deck_conf.get("autoHint", 0) > 0:
                                res["hint_sec"] = int(deck_conf["autoHint"])
                            if deck_conf.get("autoAnswer", 0) > 0:
                                res["auto_reveal_sec"] = int(deck_conf["autoAnswer"])
                            if deck_conf.get("autoAgain", 0) > 0:
                                res["auto_action_sec"] = int(deck_conf["autoAgain"])
                            if deck_conf.get("autoAlertAnswer", 0) > 0:
                                res["alert_answer_sec"] = int(deck_conf["autoAlertAnswer"])

                        if deck_conf.get("autoAction"):
                            res["auto_action"] = str(deck_conf["autoAction"]).lower()
                        if "autoSkip" in deck_conf:
                            res["auto_skip"] = bool(deck_conf["autoSkip"])
        except Exception as e:
            log_error(f"SpeedFocus: get_sfm_config_for_card error: {e}")

    if card is not None:
        try:
            nt_name, _, front_fields = get_card_notetype_metadata(card)
            tmpl_name = get_card_template_name(card)
            if nt_name:
                nt_rule = get_hint_notetype_rule(
                    nt_name,
                    global_cfg,
                    template_name=tmpl_name,
                    front_fields=front_fields,
                )
                # Global sfm_hint_enabled acts as a master switch:
                # when disabled globally, per-notetype rules cannot force hints back on.
                if res["hint_enabled"] and nt_rule.get("hint_enabled") is not None:
                    res["hint_enabled"] = bool(nt_rule["hint_enabled"])
                if use_red:
                    if nt_rule.get("red_alert_question_sec") is not None:
                        res["alert_question_sec"] = int(nt_rule["red_alert_question_sec"])
                    if nt_rule.get("red_hint_sec") is not None:
                        res["hint_sec"] = int(nt_rule["red_hint_sec"])
                    if nt_rule.get("red_auto_reveal_sec") is not None:
                        res["auto_reveal_sec"] = int(nt_rule["red_auto_reveal_sec"])
                else:
                    if nt_rule.get("alert_question_sec") is not None:
                        res["alert_question_sec"] = int(nt_rule["alert_question_sec"])
                    if nt_rule.get("hint_sec") is not None:
                        res["hint_sec"] = int(nt_rule["hint_sec"])
                    if nt_rule.get("auto_reveal_sec") is not None:
                        res["auto_reveal_sec"] = int(nt_rule["auto_reveal_sec"])
        except Exception as e:
            log_error(f"SpeedFocus: per-notetype config merge error: {e}")

    return res


# ------------------------------------------------------------------
# Webview JS helpers
# ------------------------------------------------------------------
def get_bottom_web(reviewer: Reviewer):
    """Safely obtain bottom bar webview across Anki versions."""
    if reviewer is None:
        return None
    if hasattr(reviewer, "bottom") and hasattr(reviewer.bottom, "web") and reviewer.bottom.web:
        return reviewer.bottom.web
    if hasattr(reviewer, "mw") and hasattr(reviewer.mw, "bottomWeb") and reviewer.mw.bottomWeb:
        return reviewer.mw.bottomWeb
    return None


def eval_bottom_js(reviewer: Reviewer, js_code: str):
    """Evaluate JavaScript in bottom bar webview if available."""
    try:
        web = get_bottom_web(reviewer)
        if web is not None:
            web.eval(js_code)
    except Exception as e:
        log_error(f"SpeedFocus: eval_bottom_js error: {e}")


def eval_reviewer_js(reviewer: Reviewer, js_code: str):
    """Evaluate JavaScript in main card reviewer webview if available."""
    try:
        if reviewer is not None and hasattr(reviewer, "web") and reviewer.web:
            reviewer.web.eval(js_code)
    except Exception as e:
        log_error(f"SpeedFocus: eval_reviewer_js error: {e}")


_RE_SCRIPT_TAG = re.compile(r"<script\b[^>]*>[\s\S]*?</script>", re.IGNORECASE)
_RE_STYLE_TAG = re.compile(r"<style\b[^>]*>[\s\S]*?</style>", re.IGNORECASE)
_RE_SOUND_TAG = re.compile(r"\[sound:[^\]]+\]", re.IGNORECASE)
_RE_MEDIA_TAG = re.compile(r"<(?:audio|video)\b[^>]*>[\s\S]*?</(?:audio|video)>", re.IGNORECASE)
_RE_MEDIA_SELF = re.compile(r"<(?:audio|video)\b[^>]*>", re.IGNORECASE)
_RE_INLINE_EVENT = re.compile(r"""\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.IGNORECASE)


def prepare_hint_answer_html(raw_html: str) -> str:
    """Strip scripts, styles, audio/video media, sound tags, and inline event handlers."""
    if not raw_html:
        return ""
    cleaned = _RE_SCRIPT_TAG.sub("", raw_html)
    cleaned = _RE_STYLE_TAG.sub("", cleaned)
    cleaned = _RE_SOUND_TAG.sub("", cleaned)
    cleaned = _RE_MEDIA_TAG.sub("", cleaned)
    cleaned = _RE_MEDIA_SELF.sub("", cleaned)
    cleaned = _RE_INLINE_EVENT.sub("", cleaned)
    return cleaned


_RE_HIDDEN_DIV = re.compile(
    r"""<div\b[^>]*style\s*=\s*["'][^"']*display\s*:\s*none[^"']*["'][^>]*>[\s\S]*?</div>""",
    re.IGNORECASE,
)
_RE_MUSTACHE_TAG = re.compile(r"\{\{([^{}]+)\}\}")

_hint_active_card_id: Union[int, None] = None


def is_hint_active(reviewer: Union[Reviewer, None]) -> bool:
    """Return True iff the reviewer is currently displaying the redacted hint for its card."""
    if reviewer is None or getattr(reviewer, "state", None) != "question":
        return False
    card = getattr(reviewer, "card", None)
    if card is None:
        return False
    return _hint_active_card_id is not None and _hint_active_card_id == getattr(card, "id", None)


def extract_front_field_names(qfmt: str, field_names: List[str]) -> List[str]:
    """Return field names visibly referenced on the front template (ignoring scripts/styles/display:none)."""
    if not qfmt or not field_names:
        return []
    cleaned = _RE_SCRIPT_TAG.sub("", qfmt)
    cleaned = _RE_STYLE_TAG.sub("", cleaned)
    cleaned = _RE_HIDDEN_DIV.sub("", cleaned)
    field_set = set(field_names)
    found: List[str] = []
    seen = set()
    for match in _RE_MUSTACHE_TAG.finditer(cleaned):
        inner = match.group(1).strip()
        if not inner or inner[0] in ("#", "/", "^", "!"):
            continue
        fname = inner.split(":")[-1].strip()
        if fname in field_set and fname not in seen:
            seen.add(fname)
            found.append(fname)
    return found


def instrument_answer_template(afmt: str, field_names: List[str]) -> str:
    """Wrap rendered field placeholders in afmt with <span data-fa-field="..."> markers."""
    if not afmt or not field_names:
        return afmt or ""
    cleaned = _RE_SCRIPT_TAG.sub("", afmt)
    cleaned = _RE_STYLE_TAG.sub("", cleaned)
    field_set = set(field_names)

    out: List[str] = []
    last_idx = 0
    for match in _RE_MUSTACHE_TAG.finditer(cleaned):
        start, end = match.span()
        inner = match.group(1).strip()
        if not inner or inner[0] in ("#", "/", "^", "!"):
            continue
        parts = inner.split(":")
        fname = parts[-1].strip()
        filters = [p.strip().lower() for p in parts[:-1]]
        if fname not in field_set or "type" in filters:
            continue
        # Skip placeholders inside HTML tag attributes (e.g. <div data-x="{{Field}}">)
        if cleaned.rfind("<", 0, start) > cleaned.rfind(">", 0, start):
            continue
        out.append(cleaned[last_idx:start])
        escaped_name = html.escape(fname, quote=True)
        out.append(f'<span class="fa-sfm-field-wrap" data-fa-field="{escaped_name}">{match.group(0)}</span>')
        last_idx = end
    out.append(cleaned[last_idx:])
    return "".join(out)


def get_card_template_name(card: Union["Card", None]) -> str:
    """Return the card template ('style de carte') name for a card, or empty string."""
    if card is None:
        return ""
    try:
        tmpl = card.template()
        if isinstance(tmpl, dict):
            return str(tmpl.get("name", "") or "")
    except Exception:
        pass
    return ""


def list_available_card_templates(cfg: dict | None = None) -> List[dict]:
    """Return available (notetype, template, field_names, front_fields) entries from Anki collection and saved rules."""
    from .config import _canonical_notetype_name, _split_hint_rule_key

    entries: List[dict] = []
    seen_canonical: set[tuple[str, str]] = set()

    # 1. Inspect live Anki collection note types & templates
    try:
        if mw and getattr(mw, "col", None) and getattr(mw.col, "models", None):
            for nt in mw.col.models.all():
                if not isinstance(nt, dict):
                    continue
                nt_name = str(nt.get("name", "") or "").strip()
                if not nt_name:
                    continue
                field_names = [
                    str(f["name"])
                    for f in nt.get("flds", [])
                    if isinstance(f, dict) and f.get("name")
                ]
                tmpls = nt.get("tmpls", []) or []
                if tmpls:
                    for tmpl in tmpls:
                        if not isinstance(tmpl, dict):
                            continue
                        tmpl_name = str(tmpl.get("name", "") or "").strip()
                        qfmt = str(tmpl.get("qfmt", "") or "")
                        front_fields = extract_front_field_names(qfmt, field_names)
                        key = (_canonical_notetype_name(nt_name), tmpl_name)
                        if key in seen_canonical:
                            continue
                        seen_canonical.add(key)
                        entries.append({
                            "notetype": nt_name,
                            "template": tmpl_name,
                            "field_names": field_names,
                            "front_fields": front_fields,
                        })
                else:
                    key = (_canonical_notetype_name(nt_name), "")
                    if key not in seen_canonical:
                        seen_canonical.add(key)
                        entries.append({
                            "notetype": nt_name,
                            "template": "",
                            "field_names": field_names,
                            "front_fields": [],
                        })
    except Exception as e:
        log_error(f"SpeedFocus: list_available_card_templates collection error: {e}")

    # 2. Append any saved rules whose template is not already represented
    source_cfg = cfg if cfg is not None else get_config()
    rules = source_cfg.get("sfm_hint_notetype_rules")
    if isinstance(rules, dict):
        # Prefer template-specific keys over legacy note-type-only keys when canonical notetype already has templates
        canon_with_tmpls = {k[0] for k in seen_canonical if k[1]}
        for rk in sorted(rules.keys()):
            rv = rules.get(rk)
            if not isinstance(rv, dict):
                continue
            nt_name, tmpl_name = _split_hint_rule_key(rk)
            if not nt_name:
                continue
            canon_nt = _canonical_notetype_name(nt_name)
            if not tmpl_name and canon_nt in canon_with_tmpls:
                continue
            key = (canon_nt, tmpl_name)
            if key in seen_canonical:
                continue
            seen_canonical.add(key)
            if tmpl_name:
                canon_with_tmpls.add(canon_nt)
            fields_dict = rv.get("fields") if isinstance(rv.get("fields"), dict) else {}
            entries.append({
                "notetype": nt_name,
                "template": tmpl_name,
                "field_names": list(fields_dict.keys()),
                "front_fields": [],
            })

    entries.sort(key=lambda e: (e["notetype"].lower(), e["template"].lower()))
    return entries


def get_card_notetype_metadata(card: Union["Card", None]) -> Tuple[str, List[str], List[str]]:
    """Return (notetype_name, field_names, front_field_names) for a card."""
    if card is None:
        return ("", [], [])
    try:
        note = card.note()
        notetype = note.note_type()
        tmpl = card.template()
        nt_name = str(notetype.get("name", "") or "")
        field_names = [
            str(f["name"])
            for f in notetype.get("flds", [])
            if isinstance(f, dict) and f.get("name")
        ]
        qfmt = str(tmpl.get("qfmt", "") or "") if isinstance(tmpl, dict) else ""
        front_fields = extract_front_field_names(qfmt, field_names)
        return (nt_name, field_names, front_fields)
    except Exception:
        return ("", [], [])


def build_hint_answer_html(card: "Card") -> Tuple[str, str, List[str], List[str]]:
    """Render card answer HTML with per-field markers when template metadata is available."""
    nt_name, field_names, front_fields = get_card_notetype_metadata(card)
    if nt_name and field_names:
        try:
            from anki.template import TemplateRenderContext

            note = card.note()
            notetype = note.note_type()
            tmpl = card.template()
            if isinstance(tmpl, dict):
                tmpl_copy = dict(tmpl)
                tmpl_copy["afmt"] = instrument_answer_template(str(tmpl.get("afmt", "") or ""), field_names)
                ctx = TemplateRenderContext.from_card_layout(
                    note, card, notetype, tmpl_copy, fill_empty=False
                )
                rendered = ctx.render().answer_text or ""
                return (prepare_hint_answer_html(rendered), nt_name, field_names, front_fields)
        except Exception as e:
            log_error(f"SpeedFocus: instrumented hint render fallback: {e}")

    try:
        raw_html = card.answer() or ""
    except Exception as e:
        log_error(f"SpeedFocus: build_hint_answer_html card.answer() error: {e}")
        raw_html = ""
    return (prepare_hint_answer_html(raw_html), nt_name, field_names, front_fields)


def show_redacted_hint(reviewer: Reviewer) -> bool:
    """Display the card answer structure with redacted text while staying in question state."""
    global _hint_active_card_id
    if reviewer is None or getattr(reviewer, "state", None) != "question":
        return False
    card = getattr(reviewer, "card", None)
    if card is None:
        return False

    clean_html, nt_name, _field_names, front_fields = build_hint_answer_html(card)
    tmpl_name = get_card_template_name(card)
    rule = get_hint_notetype_rule(
        nt_name,
        template_name=tmpl_name,
        front_fields=front_fields,
    ) if nt_name else {
        "fields": {},
        "show_first_letter": False,
        "show_divider": True,
    }
    hint_options = {
        "fields": rule.get("fields", {}),
        "frontFields": front_fields,
        "showFirstLetter": bool(rule.get("show_first_letter", False)),
        "showDivider": bool(rule.get("show_divider", True)),
    }

    banner_js = json.dumps(tr("sfm_hint_banner"))
    html_js = json.dumps(clean_html)
    edn_js = json.dumps(get_edn_config())
    opts_js = json.dumps(hint_options)
    eval_reviewer_js(
        reviewer,
        f"if (typeof faSfmShowRedactedHint === 'function') {{ faSfmShowRedactedHint({html_js}, {banner_js}, {edn_js}, {opts_js}); }}",
    )
    _hint_active_card_id = getattr(card, "id", None)

    try:
        if hasattr(reviewer, "web") and reviewer.web:
            reviewer.web.update()
    except Exception:
        pass
    return True


def refresh_redacted_hint(reviewer: Union[Reviewer, None]) -> bool:
    """Re-render the redacted hint immediately after a rule change without resetting timers."""
    if not is_hint_active(reviewer):
        return False
    eval_reviewer_js(
        reviewer,
        "if (typeof faSfmClearRedactedHint === 'function') { faSfmClearRedactedHint(); }",
    )
    return show_redacted_hint(reviewer)


def clear_reviewer_visual(reviewer: Reviewer):
    """Clear visual border pulse, toast banner, and hint preview on the reviewer webview and screen."""
    global _hint_active_card_id
    _hint_active_card_id = None
    stop_screen_overlay()
    eval_reviewer_js(
        reviewer,
        "if (typeof faSfmClearAlertVisual === 'function') { faSfmClearAlertVisual(); }"
        "if (typeof faSfmClearRedactedHint === 'function') { faSfmClearRedactedHint(); }",
    )


# ------------------------------------------------------------------
# Timers scheduling
# ------------------------------------------------------------------
def set_question_timeouts(reviewer: Reviewer):
    """Called on reviewer_did_show_question."""
    clear_reviewer_visual(reviewer)
    # Strictly reset all existing timeouts before arming question timers
    clear_all_timeouts(reviewer)

    # Force Qt repaint on question display to prevent stale frames / frozen webview
    try:
        if hasattr(reviewer, "web") and reviewer.web:
            reviewer.web.update()
            from aqt.qt import QTimer
            QTimer.singleShot(50, lambda: getattr(reviewer, "web", None) and reviewer.web.update())
    except Exception:
        pass

    card = getattr(reviewer, "card", None)
    if not card:
        return

    params = get_sfm_config_for_card(card)
    if not params["enabled"]:
        eval_bottom_js(reviewer, "if (typeof faSfmHide === 'function') { faSfmHide(); }")
        return

    # 1. Question alert
    alert_q = params["alert_question_sec"]
    if alert_q > 0:
        eval_bottom_js(
            reviewer,
            f"if (typeof faSfmSetAutoAlertQuestion === 'function') {{ faSfmSetAutoAlertQuestion({alert_q * 1000}, {alert_q}); }}",
        )

    # 2. Countdown action, hint preview, and/or answer reveal
    countdown_active = False
    action_type = params["auto_action"]
    action_sec = params["auto_action_sec"]
    hint_enabled = bool(params.get("hint_enabled", True))
    hint_sec = int(params.get("hint_sec", 0))
    reveal_sec = int(params.get("auto_reveal_sec", 0))

    if params["auto_skip"] and action_sec > 0 and action_type != "none":
        if hint_enabled and hint_sec == 0:
            show_redacted_hint(reviewer)
        elif hint_enabled and hint_sec > 0 and hint_sec < action_sec:
            eval_bottom_js(
                reviewer,
                f"if (typeof faSfmSetQuestionTimers === 'function') {{ faSfmSetQuestionTimers({hint_sec * 1000}, 0); }}",
            )
        action_name = action_type.capitalize()
        eval_bottom_js(
            reviewer,
            f"if (typeof faSfmSetAutoAction === 'function') {{ faSfmSetAutoAction({action_sec * 1000}, '{action_name}'); }}",
        )
        countdown_active = True
    else:
        if hint_enabled and hint_sec == 0:
            show_redacted_hint(reviewer)
            if reveal_sec > 0:
                eval_bottom_js(
                    reviewer,
                    f"if (typeof faSfmSetQuestionTimers === 'function') {{ faSfmSetQuestionTimers(0, {reveal_sec * 1000}); }}",
                )
                countdown_active = True
        elif (hint_enabled and hint_sec > 0) or reveal_sec > 0:
            # If answer reveal fires at or before hint, only reveal answer
            eff_hint_ms = (
                (hint_sec * 1000)
                if (hint_enabled and hint_sec > 0 and (reveal_sec <= 0 or hint_sec < reveal_sec))
                else 0
            )
            eff_rev_ms = (reveal_sec * 1000) if reveal_sec > 0 else 0
            eval_bottom_js(
                reviewer,
                f"if (typeof faSfmSetQuestionTimers === 'function') {{ faSfmSetQuestionTimers({eff_hint_ms}, {eff_rev_ms}); }}",
            )
            countdown_active = True

    if params["show_button"]:
        if countdown_active:
            eval_bottom_js(reviewer, "if (typeof faSfmShow === 'function') { faSfmShow(); }")
        else:
            eval_bottom_js(reviewer, "if (typeof faSfmHide === 'function') { faSfmHide(); }")


def set_answer_timeouts(reviewer: Reviewer):
    """
    Called on reviewer_did_show_answer.
    Handles:
      - Strictly canceling ALL pending question timers (alert, auto reveal)
      - Answer reading alert (e.g. after 15s of reading)
      - Auto action on answer side (if auto_skip is False)
    """
    clear_reviewer_visual(reviewer)
    # Strictly cancel ALL pending question timeouts in the bottom bar
    eval_bottom_js(
        reviewer,
        """
        if (typeof faSfmClearQuestionTimers === 'function') {
            faSfmClearQuestionTimers();
        } else if (typeof faSfmClearAlertQuestion === 'function') {
            faSfmClearAlertQuestion();
        }
        """,
    )

    # Force Qt repaint on answer display to prevent stale frames / frozen webview
    try:
        if hasattr(reviewer, "web") and reviewer.web:
            reviewer.web.update()
            from aqt.qt import QTimer
            QTimer.singleShot(50, lambda: getattr(reviewer, "web", None) and reviewer.web.update())
    except Exception:
        pass

    card = getattr(reviewer, "card", None)
    if not card:
        return

    params = get_sfm_config_for_card(card)
    if not params["enabled"]:
        eval_bottom_js(reviewer, "if (typeof faSfmHide === 'function') { faSfmHide(); }")
        return

    action_type = params["auto_action"]
    action_sec = params["auto_action_sec"]
    alert_a = params["alert_answer_sec"]

    countdown_for_action = (
        not params["auto_skip"] and action_sec > 0 and action_type != "none"
    )

    # 1. Answer reading alert
    if alert_a > 0:
        # Show countdown on button if no auto-action countdown is active
        show_cd = (not countdown_for_action) and params["show_button"]
        eval_bottom_js(
            reviewer,
            f"if (typeof faSfmSetAutoAlertAnswer === 'function') {{ faSfmSetAutoAlertAnswer({alert_a * 1000}, {alert_a}, {str(show_cd).lower()}); }}",
        )

    # 2. Auto action on answer side
    if countdown_for_action:
        action_name = action_type.capitalize()
        eval_bottom_js(
            reviewer,
            f"if (typeof faSfmSetAutoAction === 'function') {{ faSfmSetAutoAction({action_sec * 1000}, '{action_name}'); }}",
        )
    if params["show_button"]:
        if countdown_for_action or alert_a > 0:
            eval_bottom_js(reviewer, "if (typeof faSfmShow === 'function') { faSfmShow(); }")
        else:
            eval_bottom_js(reviewer, "if (typeof faSfmHide === 'function') { faSfmHide(); }")


def clear_all_timeouts(reviewer: Reviewer):
    """Clear all pending timeouts in the bottom bar."""
    clear_reviewer_visual(reviewer)
    eval_bottom_js(
        reviewer,
        """
        if (typeof faSfmClearCurrentTimeout === 'function') {
            faSfmClearCurrentTimeout(false);
        }
        if (typeof faSfmClearQuestionTimers === 'function') {
            faSfmClearQuestionTimers();
        }
        if (typeof faSfmClearAnswerTimers === 'function') {
            faSfmClearAnswerTimers();
        }
        """,
    )


def suspend_timers(reviewer: Reviewer):
    """Suspend active countdown timers without clearing reviewer state."""
    clear_reviewer_visual(reviewer)
    eval_bottom_js(
        reviewer,
        """
        if (typeof faSfmClearCurrentTimeout === 'function') {
            faSfmClearCurrentTimeout(false);
        }
        if (typeof faSfmClearQuestionTimers === 'function') {
            faSfmClearQuestionTimers();
        }
        if (typeof faSfmClearAnswerTimers === 'function') {
            faSfmClearAnswerTimers();
        }
        """,
    )


def on_more_time(reviewer: Reviewer):
    """Called when user clicks 'Plus de temps' button or presses shortcut."""
    suspend_timers(reviewer)
    tooltip(tr("sfm_timer_stopped"), period=1200)


def on_toggle_hint_shortcut(reviewer: Union[Reviewer, None]):
    """Toggle the redacted hint on the question side, regardless of timer/cooldown settings."""
    global _hint_active_card_id
    if reviewer is None or getattr(reviewer, "state", None) != "question":
        return
    if getattr(reviewer, "card", None) is None:
        return

    eval_bottom_js(
        reviewer,
        "if (typeof faSfmCancelHintTimer === 'function') { faSfmCancelHintTimer(); }",
    )

    if is_hint_active(reviewer):
        _hint_active_card_id = None
        eval_reviewer_js(
            reviewer,
            "if (typeof faSfmClearRedactedHint === 'function') { faSfmClearRedactedHint(); }",
        )
        try:
            if hasattr(reviewer, "web") and reviewer.web:
                reviewer.web.update()
        except Exception:
            pass
    else:
        show_redacted_hint(reviewer)


# ------------------------------------------------------------------
# Web message handler (pycmd)
# ------------------------------------------------------------------
def webview_message_handler(reviewer: Reviewer, message: str) -> bool:
    """Handle messages sent from reviewer or bottom bar via pycmd."""
    if not message.startswith(PYCMD_PREFIX):
        return False

    sub = message[len(PYCMD_PREFIX) :]
    card = getattr(reviewer, "card", None)
    params = get_sfm_config_for_card(card)

    if sub.startswith("alert_question"):
        # Prevent firing question alert if user already revealed the answer
        if getattr(reviewer, "state", None) != "question":
            return True
        parts = sub.split(":")
        sec = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else params["alert_question_sec"]
        play_alert_sound()
        if params.get("visual_enabled", True):
            msg = tr("sfm_alert_question_msg", sec=sec)
            js_msg = json.dumps(msg)
            trigger_screen_overlay("question")
            eval_reviewer_js(
                reviewer,
                f"if (typeof faSfmTriggerAlertVisual === 'function') {{ faSfmTriggerAlertVisual({js_msg}, 'question', true); }}",
            )
        return True

    elif sub.startswith("alert_answer"):
        # Prevent firing answer alert if user is no longer in answer state
        if getattr(reviewer, "state", None) != "answer":
            return True
        parts = sub.split(":")
        sec = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else params["alert_answer_sec"]
        play_alert_sound()
        if params.get("visual_enabled", True):
            msg = tr("sfm_alert_answer_msg", sec=sec)
            js_msg = json.dumps(msg)
            trigger_screen_overlay("answer")
            eval_reviewer_js(
                reviewer,
                f"if (typeof faSfmTriggerAlertVisual === 'function') {{ faSfmTriggerAlertVisual({js_msg}, 'answer', true); }}",
            )
        return True

    elif sub.startswith("action"):
        if getattr(reviewer, "card", None) is None:
            return True
        if getattr(reviewer, "state", None) not in ("question", "answer"):
            return True

        parts = sub.split(":", 1)
        action = parts[1].lower() if len(parts) > 1 else params["auto_action"]

        if action == "again":
            if reviewer.state == "question":
                reviewer._showAnswer()
            reviewer._answerCard(1)
        elif action == "good":
            if reviewer.state == "question":
                reviewer._showAnswer()
            reviewer._answerCard(reviewer._defaultEase())
        elif action == "bury":
            reviewer.onBuryCard()
        return True

    elif sub == "show_hint":
        if getattr(reviewer, "state", None) != "question" or getattr(reviewer, "card", None) is None:
            return True
        show_redacted_hint(reviewer)
        return True

    elif sub == "auto_reveal":
        if getattr(reviewer, "state", None) != "question" or getattr(reviewer, "card", None) is None:
            return True
        reviewer._showAnswer()
        return True

    elif sub == "typeans":
        if params["stop_on_typing"]:
            suspend_timers(reviewer)
        return True

    elif sub == "timer_stopped":
        stop_screen_overlay()
        eval_reviewer_js(
            reviewer,
            "if (typeof faSfmClearAlertVisual === 'function') { faSfmClearAlertVisual(); }",
        )
        tooltip(tr("sfm_timer_stopped"), period=1200)
        return True

    return False


def on_webview_did_receive_js_message(
    handled: Tuple[bool, Any],
    message: str,
    context: Union[Reviewer, ReviewerBottomBar, Any],
    *args,
    **kwargs,
) -> Tuple[bool, Any]:
    if not message.startswith(PYCMD_PREFIX):
        return handled

    reviewer = None
    if isinstance(context, ReviewerBottomBar):
        reviewer = context.reviewer
    elif isinstance(context, Reviewer):
        reviewer = context
    elif mw and hasattr(mw, "reviewer"):
        reviewer = mw.reviewer

    if reviewer is not None:
        was_handled = webview_message_handler(reviewer, message)
        if was_handled:
            return (True, None)

    return handled


# ------------------------------------------------------------------
# Web content injection
# ------------------------------------------------------------------
def on_webview_will_set_content(
    web_content: "WebContent",
    context: Union[ReviewerBottomBar, Reviewer, Any],
    *args,
    **kwargs,
):
    cfg = get_config()
    hotkey = cfg.get("sfm_hotkey_more_time", "Alt+P")

    if isinstance(context, Reviewer):
        edn_json = json.dumps(get_edn_config())
        script_reviewer = f"""
        <script>window.faSfmEdnConfig = {edn_json};</script>
        <script src="/_addons/{MODULE_ADDON}/web/fa-reviewer.js"></script>
        """
        web_content.body += script_reviewer

    elif isinstance(context, ReviewerBottomBar):
        show_btn = cfg.get("sfm_show_more_time_button", True)
        script_bottom = f"""
        <script>
            window.faSfmHotkey = "{hotkey}";
            window.faSfmShowButton = {"true" if show_btn else "false"};
            window.faSfmLabelBtnText = "{tr('sfm_btn_more_time')}";
            window.faSfmLabelBtnTitle = "{tr('sfm_btn_more_time')}";
            window.faSfmLabelStopped = "{tr('sfm_label_stopped')}";
            window.faSfmLabelReading = "{tr('sfm_label_reading')}";
            window.faSfmLabelReveal = "{tr('sfm_label_reveal')}";
            window.faSfmLabelHint = "{tr('sfm_label_hint')}";
        </script>
        <script src="/_addons/{MODULE_ADDON}/web/fa-bottom-bar.js"></script>
        """
        web_content.body += script_bottom


# ------------------------------------------------------------------
# Reviewer hooks
# ------------------------------------------------------------------
def on_reviewer_did_show_question(*args, **kwargs):
    if mw and hasattr(mw, "reviewer") and mw.reviewer:
        set_question_timeouts(mw.reviewer)


def on_reviewer_did_show_answer(*args, **kwargs):
    if mw and hasattr(mw, "reviewer") and mw.reviewer:
        set_answer_timeouts(mw.reviewer)


def on_reviewer_did_answer_card(*args, **kwargs):
    if mw and hasattr(mw, "reviewer") and mw.reviewer:
        clear_all_timeouts(mw.reviewer)


def on_reviewer_will_end(*args, **kwargs):
    if mw and hasattr(mw, "reviewer") and mw.reviewer:
        clear_all_timeouts(mw.reviewer)


def on_state_shortcuts_will_change(
    state: str, shortcuts: List[Tuple[str, Callable]], *args, **kwargs
):
    if state != "review":
        return
    cfg = get_config()
    broker = getattr(mw, "shortcut_broker", None)

    if cfg.get("sfm_enabled", True):
        hotkey = cfg.get("sfm_hotkey_more_time", "Alt+P")
        if hotkey:
            if broker and hasattr(broker, "claim"):
                try:
                    hotkey = broker.claim(
                        action_id="fatigue_alert.more_time",
                        label="Pause / Plus de temps (Speed Focus)",
                        scope="reviewer",
                        preferred=[hotkey, "Alt+P", "Ctrl+Shift+P", "t"],
                        addon_id="anki_fatigue_alert",
                        addon_name="Alerte Fatigue"
                    )
                except Exception:
                    pass
            shortcuts.append((hotkey, lambda: on_more_time(mw.reviewer)))

    hint_hotkey = cfg.get("sfm_hotkey_show_hint", "c")
    if hint_hotkey:
        if broker and hasattr(broker, "claim"):
            try:
                hint_hotkey = broker.claim(
                    action_id="fatigue_alert.show_hint",
                    label="Afficher le caviardage / Mode Indice (Révision)",
                    scope="reviewer",
                    preferred=[hint_hotkey, "h", "Alt+C", "Ctrl+Shift+C"],
                    addon_id="anki_fatigue_alert",
                    addon_name="Alerte Fatigue"
                )
            except Exception:
                pass
        shortcuts.append((hint_hotkey, lambda: on_toggle_hint_shortcut(mw.reviewer)))


def on_dialog_manager_did_open_dialog(*args, **kwargs):
    """Suspend countdown timers when any dialog is opened."""
    if mw and hasattr(mw, "reviewer") and mw.reviewer:
        suspend_timers(mw.reviewer)


def _format_sec_label(sec: int) -> str:
    if sec <= 0:
        return tr("sfm_action_none")
    return f"{sec} {tr('unit_seconds')}"


def _resolve_effective_field_mode(field_name: str, rule: dict, front_fields: List[str]) -> str:
    explicit = (rule or {}).get("fields", {}).get(field_name)
    if explicit in ("visible", "redacted", "hidden"):
        return explicit
    if field_name in front_fields:
        return "hidden"
    return "redacted"


_menu_sync_callback: Union[Callable[[], None], None] = None


def register_menu_sync_callback(callback: Union[Callable[[], None], None]):
    """Register a callback to synchronize Tools menu checkboxes after config updates."""
    global _menu_sync_callback
    _menu_sync_callback = callback


def _notify_menu_sync():
    """Invoke the registered menu sync callback if set."""
    if _menu_sync_callback is not None:
        try:
            _menu_sync_callback()
        except Exception as e:
            log_error(f"SpeedFocus: menu sync callback error: {e}")


def rearm_reveal_after_hint_if_active(reviewer: Reviewer):
    """Update post-hint answer reveal countdown when user edits timing rules while hint is shown."""
    if not is_hint_active(reviewer):
        return
    card = getattr(reviewer, "card", None)
    params = get_sfm_config_for_card(card)
    if not params.get("enabled", True):
        return
    hint_sec = int(params.get("hint_sec", 0))
    reveal_sec = int(params.get("auto_reveal_sec", 0))
    remaining_sec = max(0, reveal_sec - hint_sec) if reveal_sec > 0 else 0
    if remaining_sec > 0:
        eval_bottom_js(
            reviewer,
            f"if (typeof faSfmSetQuestionTimers === 'function') {{ faSfmSetQuestionTimers(0, {remaining_sec * 1000}); }}",
        )
        if params.get("show_button"):
            eval_bottom_js(reviewer, "if (typeof faSfmShow === 'function') { faSfmShow(); }")
    else:
        eval_bottom_js(
            reviewer,
            "if (typeof faSfmSetQuestionTimers === 'function') { faSfmSetQuestionTimers(0, 0); }",
        )


def _add_timing_preset_submenu(
    parent_menu,
    title: str,
    config_key: str,
    current_val: int,
    presets: List[int],
    reviewer: Reviewer,
    *,
    rearm_reveal: bool = False,
):
    from aqt.qt import QAction, QActionGroup, QInputDialog

    sub = parent_menu.addMenu(title)
    group = QActionGroup(sub)
    group.setExclusive(True)

    def _apply_val(val: int):
        new_val = int(val)
        set_value(config_key, new_val)
        _notify_menu_sync()
        if rearm_reveal:
            if config_key in ("sfm_hint_sec", "sfm_red_hint_sec") and new_val <= 0 and is_hint_active(reviewer):
                clear_reviewer_visual(reviewer)
                set_question_timeouts(reviewer)
            else:
                rearm_reveal_after_hint_if_active(reviewer)

    for sec in presets:
        act = QAction(_format_sec_label(sec), sub)
        act.setCheckable(True)
        act.setChecked(current_val == sec)
        act.triggered.connect(lambda _checked=False, v=sec: _apply_val(v))
        group.addAction(act)
        sub.addAction(act)

    sub.addSeparator()
    act_custom = QAction(tr("sfm_ctx_timing_custom"), sub)

    def _prompt_custom():
        parent_win = mw if mw else None
        val, ok = QInputDialog.getInt(
            parent_win,
            title,
            tr("sfm_ctx_timing_custom_prompt"),
            int(current_val),
            0,
            300,
            1,
        )
        if ok:
            _apply_val(val)

    act_custom.triggered.connect(_prompt_custom)
    sub.addAction(act_custom)


def on_webview_will_show_context_menu(webview, menu, *args, **kwargs):
    """Inject direct Fatigue Alert note-type settings action on reviewer right-click."""
    try:
        reviewer = getattr(mw, "reviewer", None) if mw else None
        if reviewer is None or webview is not getattr(reviewer, "web", None):
            return

        card = getattr(reviewer, "card", None)
        if card is None:
            return

        from aqt.qt import QAction

        nt_name, field_names, front_fields = get_card_notetype_metadata(card)
        tmpl_name = get_card_template_name(card)
        display_name = f"{nt_name} — {tmpl_name}" if (nt_name and tmpl_name) else nt_name
        label = tr("sfm_ctx_open_hint_direct", name=display_name) if display_name else tr("sfm_ctx_menu_title")

        menu.addSeparator()
        act_cfg_dlg = QAction(label, menu)

        def _open_hint_dlg():
            from .hint_config_dialog import HintConfigDialog
            dlg = HintConfigDialog(mw, reviewer, nt_name, field_names, front_fields, card, template_name=tmpl_name)
            dlg.exec()

        act_cfg_dlg.triggered.connect(_open_hint_dlg)
        menu.addAction(act_cfg_dlg)

    except Exception as e:
        log_error(f"SpeedFocus: on_webview_will_show_context_menu error: {e}")


# ------------------------------------------------------------------
# Initialization
# ------------------------------------------------------------------
_initialized = False


def init_speed_focus():
    global _initialized
    if _initialized:
        return

    try:
        mw.addonManager.setWebExports(__name__, r"web/.*")
    except Exception as e:
        log_error(f"SpeedFocus: setWebExports error: {e}")

    gui_hooks.webview_will_set_content.append(on_webview_will_set_content)
    gui_hooks.webview_did_receive_js_message.append(on_webview_did_receive_js_message)
    gui_hooks.webview_will_show_context_menu.append(on_webview_will_show_context_menu)
    gui_hooks.reviewer_did_show_question.append(on_reviewer_did_show_question)
    gui_hooks.reviewer_did_show_answer.append(on_reviewer_did_show_answer)
    gui_hooks.reviewer_did_answer_card.append(on_reviewer_did_answer_card)
    gui_hooks.reviewer_will_end.append(on_reviewer_will_end)
    gui_hooks.state_shortcuts_will_change.append(on_state_shortcuts_will_change)

    try:
        gui_hooks.dialog_manager_did_open_dialog.append(
            on_dialog_manager_did_open_dialog
        )
    except AttributeError:
        aqt.DialogManager.open = wrap(
            aqt.DialogManager.open, on_dialog_manager_did_open_dialog, "before"
        )

    _initialized = True
    log("Speed Focus Mode initialized in Alerte Fatigue.")
