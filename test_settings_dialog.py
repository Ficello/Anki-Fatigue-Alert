"""Unit tests for FatigueSettingsDialog, card color thresholds, Speed Focus and FatigueAnalyzer."""
import aqt.qt  # Must be imported before QApplication on Windows
from types import SimpleNamespace
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEvent

import Anki_EDN_Fatigue_Alert.settings_dialog as sd
import Anki_EDN_Fatigue_Alert.speed_focus as sf
import Anki_EDN_Fatigue_Alert.analyzer as az
from Anki_EDN_Fatigue_Alert.config import (
    DEFAULTS,
    EDN_DEFAULTS,
    get_edn_config,
    merge_config_with_defaults,
    merge_edn_config_with_defaults,
)
from Anki_EDN_Fatigue_Alert.deck_utils import get_card_color_mode


_APP = QApplication.instance() or QApplication([])


def _make_dialog(cfg=None, dark=False):
    test_cfg = dict(DEFAULTS)
    if cfg:
        test_cfg.update(cfg)
    with patch.object(sd, "get_config", return_value=test_cfg), \
         patch.object(sd, "is_dark_theme", return_value=dark):
        dlg = sd.FatigueSettingsDialog()
    return dlg


def _make_card(queue=2, ctype=2, ivl=30, last_ivl=30, did=1, odid=0, cid=1):
    return SimpleNamespace(
        id=cid,
        queue=queue,
        type=ctype,
        ivl=ivl,
        lastIvl=last_ivl,
        did=did,
        odid=odid,
    )


def test_dialog_initializes_all_widgets_and_tabs():
    dlg = _make_dialog({
        "enabled": True,
        "sfm_enabled": True,
        "sfm_separate_red_thresholds": True,
        "sfm_auto_action": "again",
    })
    assert dlg.tabs.count() == 2

    general_tab = dlg.tabs.widget(0)
    advanced_tab = dlg.tabs.widget(1)

    # Tab 0: General (fatigue enable + cooldown + full Speed Focus)
    assert dlg.chk_enabled.isChecked() is True
    assert dlg.chk_enabled.parentWidget() is dlg.card_fatigue_general
    assert general_tab.isAncestorOf(dlg.card_fatigue_general) is True
    assert dlg.spin_cooldown_min.value() == DEFAULTS["cooldown_minutes"]
    assert dlg.spin_cooldown_cards.value() == DEFAULTS["cooldown_cards"]
    assert dlg.spin_pause_tolerance.value() == DEFAULTS["pause_tolerance_minutes"]
    assert dlg.chk_sfm_enabled.isChecked() is True
    assert dlg.spin_hint_sec.value() == DEFAULTS["sfm_hint_sec"]
    assert dlg.spin_auto_reveal.value() == DEFAULTS["sfm_auto_reveal_sec"]
    assert general_tab.isAncestorOf(dlg.card_sfm_timers) is True
    assert general_tab.isAncestorOf(dlg.card_sfm_opts) is True
    assert dlg.chk_sfm_separate_red.isChecked() is True
    assert dlg.combo_auto_action.currentData() == "again"
    assert dlg.spin_auto_action_delay.isEnabled() is True
    assert dlg.spin_red_auto_action_delay.isEnabled() is True
    assert dlg.chk_auto_skip.isEnabled() is True

    # Tab 1: Advanced (thresholds + detection + revlog)
    assert advanced_tab.isAncestorOf(dlg.card_thresh) is True
    assert advanced_tab.isAncestorOf(dlg.card_detect) is True
    assert advanced_tab.isAncestorOf(dlg.card_revlog) is True
    assert dlg.chk_separate_red.isChecked() is True
    assert dlg.spin_time_ratio.value() == DEFAULTS["time_ratio_threshold"]
    assert dlg.spin_error_rate.value() == DEFAULTS["error_rate_threshold"]
    assert dlg.spin_red_time_ratio.value() == DEFAULTS["red_time_ratio_threshold"]
    assert dlg.spin_red_error_rate.value() == DEFAULTS["red_error_rate_threshold"]
    assert dlg.spin_window.value() == DEFAULTS["window_size"]
    assert dlg.spin_baseline.value() == DEFAULTS["baseline_cards"]
    assert dlg.spin_min_cards.value() == DEFAULTS["min_cards_before_alert"]
    assert dlg.chk_use_revlog.isChecked() is True
    assert dlg.spin_revlog_days.value() == DEFAULTS["revlog_baseline_days"]


def test_fatigue_master_toggle_and_separate_red_disables_controls():
    dlg = _make_dialog({"enabled": True, "use_revlog_baseline": True, "separate_red_thresholds": True})
    dlg.chk_enabled.setChecked(False)
    assert dlg.spin_cooldown_min.isEnabled() is False
    assert dlg.spin_window.isEnabled() is False
    assert dlg.chk_separate_red.isEnabled() is False
    assert dlg.spin_time_ratio.isEnabled() is False
    assert dlg.spin_red_time_ratio.isEnabled() is False
    assert dlg.chk_use_revlog.isEnabled() is False
    assert dlg.spin_revlog_days.isEnabled() is False

    dlg.chk_enabled.setChecked(True)
    assert dlg.spin_cooldown_min.isEnabled() is True
    assert dlg.spin_window.isEnabled() is True
    assert dlg.spin_time_ratio.isEnabled() is True
    assert dlg.spin_red_time_ratio.isEnabled() is True
    assert dlg.spin_revlog_days.isEnabled() is True

    dlg.chk_separate_red.setChecked(False)
    assert dlg.spin_time_ratio.isEnabled() is True
    assert dlg.spin_red_time_ratio.isEnabled() is False
    assert dlg.spin_red_error_rate.isEnabled() is False
    assert dlg.lbl_thresh_red_col.isEnabled() is False

    dlg.chk_use_revlog.setChecked(False)
    assert dlg.spin_revlog_days.isEnabled() is False


def test_sfm_toggles_and_auto_action_none():
    dlg = _make_dialog({"sfm_enabled": True, "sfm_separate_red_thresholds": True, "sfm_auto_action": "none"})
    assert dlg.spin_auto_action_delay.isEnabled() is False
    assert dlg.spin_red_auto_action_delay.isEnabled() is False
    assert dlg.chk_auto_skip.isEnabled() is False

    idx_good = dlg.combo_auto_action.findData("good")
    dlg.combo_auto_action.setCurrentIndex(idx_good)
    assert dlg.spin_auto_action_delay.isEnabled() is True
    assert dlg.spin_red_auto_action_delay.isEnabled() is True
    assert dlg.chk_auto_skip.isEnabled() is True

    dlg.chk_sfm_separate_red.setChecked(False)
    assert dlg.spin_alert_question.isEnabled() is True
    assert dlg.spin_hint_sec.isEnabled() is True
    assert dlg.spin_red_alert_question.isEnabled() is False
    assert dlg.spin_red_hint_sec.isEnabled() is False
    assert dlg.spin_red_auto_reveal.isEnabled() is False
    assert dlg.spin_red_alert_answer.isEnabled() is False
    assert dlg.spin_red_auto_action_delay.isEnabled() is False
    assert dlg.lbl_sfm_red_col.isEnabled() is False

    dlg.chk_sfm_enabled.setChecked(False)
    assert dlg.spin_alert_question.isEnabled() is False
    assert dlg.spin_hint_sec.isEnabled() is False
    assert dlg.spin_auto_reveal.isEnabled() is False
    assert dlg.spin_auto_action_delay.isEnabled() is False
    assert dlg.edit_hotkey.isEnabled() is False


def test_save_and_reset_defaults():
    saved_payloads = []
    initial = dict(DEFAULTS)
    dlg = _make_dialog(initial)

    dlg.chk_enabled.setChecked(False)
    dlg.spin_window.setValue(9)
    dlg.chk_separate_red.setChecked(False)
    dlg.spin_red_time_ratio.setValue(2.6)
    dlg.spin_red_error_rate.setValue(0.85)
    dlg.chk_sfm_separate_red.setChecked(False)
    dlg.spin_red_alert_question.setValue(30)
    dlg.spin_red_auto_reveal.setValue(45)
    dlg.spin_hint_sec.setValue(12)
    dlg.spin_red_hint_sec.setValue(14)
    dlg.spin_red_alert_answer.setValue(25)
    dlg.spin_red_auto_action_delay.setValue(60)
    dlg.edit_hotkey.setText("K")
    idx_bury = dlg.combo_auto_action.findData("bury")
    dlg.combo_auto_action.setCurrentIndex(idx_bury)

    with patch.object(sd, "get_config", return_value=dict(initial)), \
         patch.object(sd, "save_config", side_effect=saved_payloads.append):
        dlg._save()

    assert len(saved_payloads) == 1
    out = saved_payloads[0]
    assert out["enabled"] is False
    assert out["window_size"] == 9
    assert out["separate_red_thresholds"] is False
    assert out["red_time_ratio_threshold"] == 2.6
    assert out["red_error_rate_threshold"] == 0.85
    assert out["sfm_separate_red_thresholds"] is False
    assert out["sfm_red_alert_question_sec"] == 30
    assert out["sfm_red_auto_reveal_sec"] == 45
    assert out["sfm_hint_sec"] == 12
    assert out["sfm_red_hint_sec"] == 14
    assert out["sfm_red_alert_answer_sec"] == 25
    assert out["sfm_red_auto_action_sec"] == 60
    assert out["sfm_hotkey_more_time"] == "k"
    assert out["sfm_auto_action"] == "bury"

    dlg._reset_defaults()
    assert dlg.chk_enabled.isChecked() is DEFAULTS["enabled"]
    assert dlg.spin_window.value() == DEFAULTS["window_size"]
    assert dlg.chk_separate_red.isChecked() is DEFAULTS["separate_red_thresholds"]
    assert dlg.spin_red_time_ratio.value() == DEFAULTS["red_time_ratio_threshold"]
    assert dlg.spin_red_error_rate.value() == DEFAULTS["red_error_rate_threshold"]
    assert dlg.chk_sfm_separate_red.isChecked() is DEFAULTS["sfm_separate_red_thresholds"]
    assert dlg.spin_red_alert_question.value() == DEFAULTS["sfm_red_alert_question_sec"]
    assert dlg.spin_red_auto_reveal.value() == DEFAULTS["sfm_red_auto_reveal_sec"]
    assert dlg.spin_hint_sec.value() == DEFAULTS["sfm_hint_sec"]
    assert dlg.spin_red_hint_sec.value() == DEFAULTS["sfm_red_hint_sec"]
    assert dlg.spin_red_alert_answer.value() == DEFAULTS["sfm_red_alert_answer_sec"]
    assert dlg.spin_red_auto_action_delay.value() == DEFAULTS["sfm_red_auto_action_sec"]
    assert dlg.edit_hotkey.text() == DEFAULTS["sfm_hotkey_more_time"]
    assert dlg.combo_auto_action.currentData() == DEFAULTS["sfm_auto_action"]


def test_theme_switch_no_recursion():
    dlg = _make_dialog(dark=False)
    with patch.object(sd, "is_dark_theme", return_value=True):
        dlg.changeEvent(QEvent(QEvent.Type.PaletteChange))
    assert dlg._last_dark is True
    assert dlg._updating_theme is False


def test_get_card_color_mode():
    assert get_card_color_mode(None) == "green"
    assert get_card_color_mode(_make_card(queue=0, ctype=0)) == "green"
    assert get_card_color_mode(_make_card(queue=1, ctype=1)) == "red"
    assert get_card_color_mode(_make_card(queue=3, ctype=3)) == "red"
    assert get_card_color_mode(_make_card(queue=2, ctype=2)) == "green"
    assert get_card_color_mode(_make_card(queue=4, ctype=1)) == "red"
    assert get_card_color_mode(_make_card(queue=4, ctype=3)) == "red"
    assert get_card_color_mode(_make_card(queue=4, ctype=2)) == "green"


def test_merge_config_migration_backfills_red_from_green():
    legacy_saved = {
        "time_ratio_threshold": 2.2,
        "error_rate_threshold": 0.55,
        "sfm_alert_question_sec": 12,
        "sfm_auto_reveal_sec": 24,
        "sfm_alert_answer_sec": 18,
        "sfm_auto_action_sec": 40,
    }
    merged = merge_config_with_defaults(legacy_saved)
    assert merged["red_time_ratio_threshold"] == 2.2
    assert merged["red_error_rate_threshold"] == 0.55
    assert merged["sfm_red_alert_question_sec"] == 12
    assert merged["sfm_red_auto_reveal_sec"] == 24
    assert merged["sfm_red_alert_answer_sec"] == 18
    assert merged["sfm_red_auto_action_sec"] == 40

    # Explicit red values must NOT be overwritten by green values
    explicit_saved = dict(legacy_saved, red_time_ratio_threshold=3.1, sfm_red_alert_question_sec=45)
    merged2 = merge_config_with_defaults(explicit_saved)
    assert merged2["red_time_ratio_threshold"] == 3.1
    assert merged2["sfm_red_alert_question_sec"] == 45


def test_speed_focus_config_red_vs_green_and_deck_overrides():
    cfg = dict(DEFAULTS)
    cfg.update({
        "sfm_separate_red_thresholds": True,
        "sfm_alert_question_sec": 10,
        "sfm_auto_reveal_sec": 20,
        "sfm_alert_answer_sec": 15,
        "sfm_auto_action_sec": 30,
        "sfm_red_alert_question_sec": 25,
        "sfm_red_auto_reveal_sec": 45,
        "sfm_red_alert_answer_sec": 35,
        "sfm_red_auto_action_sec": 60,
        "sfm_use_deck_conf_overrides": True,
    })

    green_card = _make_card(queue=2, ctype=2)
    red_card = _make_card(queue=1, ctype=1)

    fake_col = SimpleNamespace(
        decks=SimpleNamespace(
            config_dict_for_deck_id=lambda _did: {
                "autoAlert": 8,
                "autoAnswer": 16,
                "autoAlertAnswer": 12,
                "autoAgain": 28,
            }
        )
    )
    fake_mw = SimpleNamespace(col=fake_col)

    with patch.object(sf, "get_config", return_value=cfg), patch.object(sf, "mw", fake_mw):
        green_res = sf.get_sfm_config_for_card(green_card)
        red_res = sf.get_sfm_config_for_card(red_card)

    # Legacy deck override applies to green cards, NOT red cards
    assert green_res["card_mode"] == "green"
    assert green_res["alert_question_sec"] == 8
    assert green_res["auto_reveal_sec"] == 16
    assert green_res["alert_answer_sec"] == 12
    assert green_res["auto_action_sec"] == 28

    assert red_res["card_mode"] == "red"
    assert red_res["alert_question_sec"] == 25
    assert red_res["auto_reveal_sec"] == 45
    assert red_res["alert_answer_sec"] == 35
    assert red_res["auto_action_sec"] == 60

    # When separation disabled, red card falls back to green settings
    cfg["sfm_separate_red_thresholds"] = False
    with patch.object(sf, "get_config", return_value=cfg), patch.object(sf, "mw", None):
        unified_red = sf.get_sfm_config_for_card(red_card)
    assert unified_red["card_mode"] == "green"
    assert unified_red["alert_question_sec"] == 10
    assert unified_red["auto_reveal_sec"] == 20


def test_analyzer_separate_red_vs_green_thresholds():
    cfg = dict(DEFAULTS)
    cfg.update({
        "enabled": True,
        "window_size": 3,
        "baseline_cards": 5,
        "min_cards_before_alert": 3,
        "separate_red_thresholds": True,
        "time_ratio_threshold": 1.5,
        "error_rate_threshold": 0.6,
        "red_time_ratio_threshold": 2.5,
        "red_error_rate_threshold": 0.8,
        "cooldown_minutes": 15,
        "cooldown_cards": 20,
    })

    analyzer = az.FatigueAnalyzer()
    analyzer.baseline_mean = 10.0
    analyzer.green_baseline_mean = 10.0
    analyzer.red_baseline_mean = 10.0
    analyzer.baseline_source = "deck"

    green_mature = _make_card(queue=2, ctype=2, ivl=30, last_ivl=30)
    red_card = _make_card(queue=1, ctype=1, ivl=0, last_ivl=0)

    with patch.object(az, "get_config", return_value=cfg):
        # Slow red cards at 1.8x baseline (below red threshold 2.5, though above green 1.5) -> no alert
        assert analyzer.record(red_card, ease=3, time_taken_sec=18.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=3, time_taken_sec=18.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=3, time_taken_sec=18.0, card_mode="red") is False

        # Green cards at 1.6x baseline (above green 1.5) -> triggers green alert independently
        assert analyzer.record(green_mature, ease=3, time_taken_sec=16.0, card_mode="green") is False
        assert analyzer.record(green_mature, ease=3, time_taken_sec=16.0, card_mode="green") is False
        assert analyzer.record(green_mature, ease=3, time_taken_sec=16.0, card_mode="green") is True
        stats_green = analyzer.get_stats()
        assert stats_green["card_mode"] == "green"
        assert stats_green["time_fatigue"] is True

        # Reset cooldown/windows: red learning cards must NOT trigger error_fatigue (not mature)
        analyzer.clear_window()
        analyzer.last_alert_time = None
        assert analyzer.record(red_card, ease=1, time_taken_sec=10.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=1, time_taken_sec=10.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=1, time_taken_sec=10.0, card_mode="red") is False
        stats_red = analyzer.get_stats()
        assert stats_red["card_mode"] == "red"
        assert stats_red["error_fatigue"] is False
        assert stats_red["window_error_rate"] == 0

        # Red cards still trigger time_fatigue when pace exceeds red_time_ratio_threshold (2.5x)
        assert analyzer.record(red_card, ease=1, time_taken_sec=30.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=1, time_taken_sec=30.0, card_mode="red") is True
        stats_red_time = analyzer.get_stats()
        assert stats_red_time["card_mode"] == "red"
        assert stats_red_time["time_fatigue"] is True
        assert stats_red_time["error_fatigue"] is False
        assert stats_red_time["window_error_rate"] == 0

        # Unified fallback when separate_red_thresholds is False
        cfg["separate_red_thresholds"] = False
        analyzer._reset_state()
        analyzer.baseline_mean = 10.0
        analyzer.baseline_source = "deck"
        assert analyzer.record(red_card, ease=3, time_taken_sec=16.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=3, time_taken_sec=16.0, card_mode="red") is False
        assert analyzer.record(red_card, ease=3, time_taken_sec=16.0, card_mode="red") is True
        assert analyzer.get_stats()["card_mode"] == "all"

        # Unified mode: red learning card must not trigger error_fatigue even with mature failures
        analyzer._reset_state()
        analyzer.baseline_mean = 10.0
        analyzer.baseline_source = "deck"
        assert analyzer.record(green_mature, ease=1, time_taken_sec=10.0, card_mode="green") is False
        assert analyzer.record(green_mature, ease=1, time_taken_sec=10.0, card_mode="green") is False
        assert analyzer.record(red_card, ease=1, time_taken_sec=10.0, card_mode="red") is False
        assert analyzer.get_stats()["error_fatigue"] is False


def test_hint_mode_config_sanitization_and_handler():
    raw = (
        '<style>.x{color:red}</style>'
        '<script>alert(1)</script>'
        '<div onclick="toggle(\'v\')"><ul><li>Item 1</li></ul>'
        '<table><tr><td>Cell</td></tr></table>'
        '<span class="cloze">Secret</span></div>'
        '[sound:test.mp3]<audio src="a.mp3" autoplay></audio><video src="v.mp4"></video>'
    )
    cleaned = sf.prepare_hint_answer_html(raw)
    assert "<script" not in cleaned.lower()
    assert "<style" not in cleaned.lower()
    assert "[sound:" not in cleaned.lower()
    assert "<audio" not in cleaned.lower()
    assert "<video" not in cleaned.lower()
    assert "onclick=" not in cleaned.lower()
    assert "<ul><li>Item 1</li></ul>" in cleaned
    assert "<table><tr><td>Cell</td></tr></table>" in cleaned
    assert '<span class="cloze">Secret</span>' in cleaned

    cfg_test = dict(DEFAULTS)
    card = _make_card(queue=2, ctype=2)
    card.answer = lambda: "<div>Front</div><hr id='answer'><ul><li>Answer point</li></ul>"

    eval_calls = []
    show_answer_calls = []

    class FakeWeb:
        def eval(self, code):
            eval_calls.append(code)
        def update(self):
            pass

    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=FakeWeb(),
        _showAnswer=lambda: show_answer_calls.append(True),
    )

    with patch.object(sf, "get_config", return_value=cfg_test), patch.object(sf, "mw", None):
        assert sf.webview_message_handler(reviewer, "fa_sfm:auto_reveal") is True
        assert len(show_answer_calls) == 1
        assert len(eval_calls) == 0

        assert sf.webview_message_handler(reviewer, "fa_sfm:show_hint") is True
        assert len(show_answer_calls) == 1
        assert len(eval_calls) == 1
        assert "faSfmShowRedactedHint" in eval_calls[0]
        assert "Answer point" in eval_calls[0]

    # When already in answer state, show_hint and auto_reveal are no-ops
    reviewer.state = "answer"
    with patch.object(sf, "get_config", return_value=cfg_test), patch.object(sf, "mw", None):
        assert sf.webview_message_handler(reviewer, "fa_sfm:show_hint") is True
        assert sf.webview_message_handler(reviewer, "fa_sfm:auto_reveal") is True
    assert len(show_answer_calls) == 1
    assert len(eval_calls) == 1


def test_edn_config_loading_and_hint_injection():
    merged = merge_edn_config_with_defaults({"hint_mode": {"preserve_tag_coloring": False}})
    assert merged["enabled"] is True
    assert merged["hint_mode"]["preserve_tag_coloring"] is False
    assert merged["hint_mode"]["rank_class_prefixes"] == EDN_DEFAULTS["hint_mode"]["rank_class_prefixes"]

    disk_cfg = get_edn_config(reload=True)
    assert disk_cfg["enabled"] is True
    assert disk_cfg["hint_mode"]["preserve_tag_coloring"] is True
    assert "edn-rang-" in disk_cfg["hint_mode"]["rank_class_prefixes"]

    eval_calls = []

    class FakeWeb:
        def eval(self, code):
            eval_calls.append(code)
        def update(self):
            pass

    card = _make_card(queue=2, ctype=2)
    card.answer = lambda: '<div class="section"><div class="bar"></div><div id="verso">Réponse</div></div>'
    reviewer = SimpleNamespace(state="question", card=card, web=FakeWeb())

    assert sf.show_redacted_hint(reviewer) is True
    assert len(eval_calls) == 1
    assert '"preserve_tag_coloring": true' in eval_calls[0]


def test_independent_hint_and_reveal_defaults_and_migration():
    assert DEFAULTS["sfm_hint_sec"] == 0
    assert DEFAULTS["sfm_red_hint_sec"] == 10
    assert DEFAULTS["sfm_auto_reveal_sec"] == 25
    assert DEFAULTS["sfm_red_auto_reveal_sec"] == 25
    assert "Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1" in DEFAULTS["sfm_hint_notetype_rules"]
    assert "Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1" in merge_config_with_defaults(None)["sfm_hint_notetype_rules"]

    merged = merge_config_with_defaults({"sfm_hint_sec": 8})
    assert merged["sfm_red_hint_sec"] == 8

    # Legacy migration when hint_mode was True (20s hint + 15s flip -> 10/20s hint & 35s total reveal)
    leg_on = merge_config_with_defaults({
        "sfm_auto_reveal_hint_mode": True,
        "sfm_auto_reveal_sec": 20,
        "sfm_hint_auto_flip_sec": 15,
    })
    assert leg_on["sfm_hint_sec"] == 20
    assert leg_on["sfm_auto_reveal_sec"] == 35
    assert "sfm_auto_reveal_hint_mode" not in leg_on
    assert "sfm_hint_auto_flip_sec" not in leg_on

    # Legacy migration when hint_mode was False (reveal=18 -> hint=0, reveal=18)
    leg_off = merge_config_with_defaults({
        "sfm_auto_reveal_hint_mode": False,
        "sfm_auto_reveal_sec": 18,
        "sfm_hint_auto_flip_sec": 10,
    })
    assert leg_off["sfm_hint_sec"] == 0
    assert leg_off["sfm_auto_reveal_sec"] == 18

    dlg = _make_dialog({"sfm_enabled": True, "sfm_separate_red_thresholds": True})
    assert dlg.spin_hint_sec.isEnabled() is True
    assert dlg.spin_red_hint_sec.isEnabled() is True
    assert dlg.spin_auto_reveal.isEnabled() is True
    assert dlg.spin_red_auto_reveal.isEnabled() is True

    dlg.spin_hint_sec.setValue(9)
    dlg.spin_red_hint_sec.setValue(14)
    dlg.spin_auto_reveal.setValue(22)
    dlg.spin_red_auto_reveal.setValue(30)
    saved = []
    with patch.object(sd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(sd, "save_config", side_effect=saved.append):
        dlg._save()
    assert saved[0]["sfm_hint_sec"] == 9
    assert saved[0]["sfm_red_hint_sec"] == 14
    assert saved[0]["sfm_auto_reveal_sec"] == 22
    assert saved[0]["sfm_red_auto_reveal_sec"] == 30

    dlg._reset_defaults()
    assert dlg.spin_hint_sec.value() == DEFAULTS["sfm_hint_sec"]
    assert dlg.spin_red_hint_sec.value() == 10
    assert dlg.spin_auto_reveal.value() == 25
    assert dlg.spin_red_auto_reveal.value() == 25


def test_hint_notetype_rules_config():
    import Anki_EDN_Fatigue_Alert.config as cfg_mod

    state = dict(DEFAULTS)
    with patch.object(cfg_mod, "get_config", side_effect=lambda: state), \
         patch.object(cfg_mod, "save_config", side_effect=lambda c: state.update(c)):
        default_rule = cfg_mod.get_hint_notetype_rule("Basique-EDN")
        assert default_rule["fields"] == {}
        assert default_rule["show_first_letter"] is False
        assert default_rule["show_divider"] is True
        assert default_rule["hint_enabled"] is None
        assert default_rule["hint_sec"] is None

        updated = cfg_mod.update_hint_notetype_rule(
            "Basique-EDN",
            field_updates={"Mnemonics": "visible", "Verso": "redacted"},
            show_first_letter=True,
            show_divider=False,
        )
        assert updated["fields"] == {"Mnemonics": "visible", "Verso": "redacted"}
        assert updated["show_first_letter"] is True
        assert updated["show_divider"] is False

        reset = cfg_mod.update_hint_notetype_rule("Basique-EDN", reset_fields=True)
        assert reset["fields"] == {}
        assert reset["show_first_letter"] is True
        assert reset["show_divider"] is False


def test_instrument_answer_template_and_front_fields():
    qfmt = (
        '<div id="recto">{{Recto}}</div>'
        '<div style="display:none;" id="errorsData">{{Erreurs faites}}</div>'
        '<script>var x = "{{Tags}}";</script>'
    )
    front_fields = sf.extract_front_field_names(qfmt, ["Recto", "Verso", "Erreurs faites", "Tags"])
    assert front_fields == ["Recto"]

    afmt = (
        '<div data-title="{{Recto}}">{{Recto}}</div>'
        '<div>{{Verso}}</div>'
        '<div>{{cloze:Texte}}</div>'
        '<div>{{type:Verso}}</div>'
        '{{#Mnemonics}}<div>{{Mnemonics}}</div>{{/Mnemonics}}'
        '<script>var y = "{{Verso}}";</script>'
    )
    inst = sf.instrument_answer_template(afmt, ["Recto", "Verso", "Texte", "Mnemonics"])
    assert 'data-title="{{Recto}}"' in inst
    assert '<span class="fa-sfm-field-wrap" data-fa-field="Verso">{{Verso}}</span>' in inst
    assert '<span class="fa-sfm-field-wrap" data-fa-field="Texte">{{cloze:Texte}}</span>' in inst
    assert '<span class="fa-sfm-field-wrap" data-fa-field="Mnemonics">{{Mnemonics}}</span>' in inst
    assert 'data-fa-field="Verso">{{type:Verso}}' not in inst
    assert "<script" not in inst


def test_independent_question_timers_scheduling():
    cfg = dict(DEFAULTS, sfm_hint_sec=10, sfm_auto_reveal_sec=25, sfm_show_more_time_button=True)
    card = _make_card(queue=2, ctype=2, cid=42)
    card.answer = lambda: "<div>Front</div><hr id='answer'><div>Back</div>"

    rev_evals = []
    bot_evals = []
    flips = []

    class FakeWeb:
        def eval(self, code):
            rev_evals.append(code)
        def update(self):
            pass

    class FakeBotWeb:
        def eval(self, code):
            bot_evals.append(code)

    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=FakeWeb(),
        bottom=SimpleNamespace(web=FakeBotWeb()),
        _showAnswer=lambda: flips.append(True),
    )

    with patch.object(sf, "get_config", return_value=cfg), patch.object(sf, "mw", None):
        sf.set_question_timeouts(reviewer)
        assert any("faSfmSetQuestionTimers(10000, 25000)" in c for c in bot_evals)
        assert sf.webview_message_handler(reviewer, "fa_sfm:show_hint") is True
        assert sf.is_hint_active(reviewer) is True
        assert sf.webview_message_handler(reviewer, "fa_sfm:auto_reveal") is True
        assert len(flips) == 1

        sf.clear_reviewer_visual(reviewer)
        assert sf.is_hint_active(reviewer) is False


def test_context_menu_on_hint_page():
    from PyQt6.QtWidgets import QMenu

    card = _make_card(queue=2, ctype=2, cid=77)
    note = SimpleNamespace(
        note_type=lambda: {
            "name": "Basique-EDN",
            "flds": [{"name": "Recto"}, {"name": "Verso"}, {"name": "Mnemonics"}],
        }
    )
    card.note = lambda: note
    card.template = lambda: {"qfmt": "<div>{{Recto}}</div>", "afmt": "<div>{{Verso}}</div>"}
    card.answer = lambda: "<div>Front</div><hr id='answer'><div>Back</div>"

    class FakeWeb:
        def eval(self, _code):
            pass
        def update(self):
            pass

    web = FakeWeb()
    reviewer = SimpleNamespace(state="question", card=card, web=web, bottom=SimpleNamespace(web=FakeWeb()))
    fake_mw = SimpleNamespace(reviewer=reviewer)

    with patch.object(sf, "mw", fake_mw):
        sf._hint_active_card_id = None
        menu_inactive = QMenu()
        sf.on_webview_will_show_context_menu(web, menu_inactive)
        titles_inactive = [a.text() for a in menu_inactive.actions() if not a.isSeparator()]
        assert len(titles_inactive) == 1
        assert "Basique-EDN" in titles_inactive[0]
        assert menu_inactive.actions()[-1].menu() is None

        sf._hint_active_card_id = 77
        menu_active = QMenu()
        sf.on_webview_will_show_context_menu(web, menu_active)
        titles = [a.text() for a in menu_active.actions() if not a.isSeparator()]
        assert len(titles) == 1
        assert "Basique-EDN" in titles[0]


def _get_hint_radio(dlg, fname: str, mode: str):
    for btn in dlg.field_groups[fname].buttons():
        if btn.property("modeKey") == mode:
            return btn
    raise AssertionError(f"Radio button not found for {fname!r} mode={mode!r}")


def test_hint_config_dialog_save_and_reset():
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd

    card = _make_card(queue=2, ctype=2, cid=88)
    state = dict(DEFAULTS)
    refreshes = []
    q_timeouts = []

    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {"Verso": "redacted"}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "alert_question_sec": 13, "hint_sec": 10, "auto_reveal_sec": 25}), \
         patch.object(hcd, "is_dark_theme", return_value=False):
        dlg = hcd.HintConfigDialog(None, SimpleNamespace(), "Basique-EDN", ["Recto", "Verso", "Mnemonics"], ["Recto"], card)

    assert _get_hint_radio(dlg, "Recto", "hidden").isChecked() is True
    assert _get_hint_radio(dlg, "Verso", "redacted").isChecked() is True
    assert dlg.chk_first_letter.isChecked() is False
    assert dlg.chk_show_divider.isChecked() is True
    assert dlg.spin_hint.value() == 10
    assert dlg.spin_auto_rev.value() == 25

    _get_hint_radio(dlg, "Mnemonics", "visible").setChecked(True)
    dlg.chk_first_letter.setChecked(True)
    dlg.chk_show_divider.setChecked(False)
    dlg.spin_hint.setValue(12)
    dlg.spin_auto_rev.setValue(28)

    saved_rules = []
    with patch.object(hcd, "update_hint_notetype_rule", side_effect=lambda *a, **kw: saved_rules.append((a, kw))), \
         patch.object(hcd, "get_config", return_value=state), \
         patch.object(hcd, "save_config", side_effect=lambda c: state.update(c)), \
         patch.object(hcd, "refresh_redacted_hint", side_effect=lambda r: (refreshes.append(r), True)[1]), \
         patch.object(hcd, "set_question_timeouts", side_effect=lambda r: q_timeouts.append(r)):
        dlg._save()

    assert len(saved_rules) == 1
    assert saved_rules[0][1]["field_updates"]["Mnemonics"] == "visible"
    assert saved_rules[0][1]["show_first_letter"] is True
    assert saved_rules[0][1]["show_divider"] is False
    assert saved_rules[0][1]["timing_updates"]["hint_sec"] == 12
    assert saved_rules[0][1]["timing_updates"]["auto_reveal_sec"] == 28
    # Global config must NOT be mutated by per-notetype dialog
    assert state["sfm_hint_sec"] == DEFAULTS["sfm_hint_sec"]
    assert state["sfm_auto_reveal_sec"] == DEFAULTS["sfm_auto_reveal_sec"]
    assert len(refreshes) == 1
    assert len(q_timeouts) == 0

    dlg._reset_fields()
    assert dlg.chk_first_letter.isChecked() is False
    assert dlg.chk_show_divider.isChecked() is True
    assert _get_hint_radio(dlg, "Recto", "hidden").isChecked() is True
    assert _get_hint_radio(dlg, "Mnemonics", "redacted").isChecked() is True


def test_hint_notetype_rules_and_auto_flip_config():
    import Anki_EDN_Fatigue_Alert.config as cfg_mod

    # Defaults: show_first_letter=False, show_divider=True, empty fields
    default_rule = cfg_mod.get_hint_notetype_rule("Basique-EDN", cfg={"sfm_hint_notetype_rules": {}})
    assert default_rule["fields"] == {}
    assert default_rule["show_first_letter"] is False
    assert default_rule["show_divider"] is True

    # Red fallback migration includes sfm_hint_sec
    migrated = merge_config_with_defaults({"sfm_hint_sec": 12})
    assert migrated["sfm_red_hint_sec"] == 12

    # update_hint_notetype_rule persists field modes, first letter, divider, and reset_fields
    saved = []
    mem_cfg = dict(DEFAULTS, sfm_hint_notetype_rules={})
    with patch.object(cfg_mod, "get_config", side_effect=lambda: mem_cfg), \
         patch.object(cfg_mod, "save_config", side_effect=lambda c: saved.append(dict(c))):
        r1 = cfg_mod.update_hint_notetype_rule(
            "Basique-EDN",
            field_updates={"Mnemonics": "visible", "Verso": "redacted"},
            show_first_letter=True,
            show_divider=False,
        )
        assert r1["fields"] == {"Mnemonics": "visible", "Verso": "redacted"}
        assert r1["show_first_letter"] is True
        assert r1["show_divider"] is False

        r2 = cfg_mod.update_hint_notetype_rule("Basique-EDN", reset_fields=True)
        assert r2["fields"] == {}
        assert r2["show_first_letter"] is True
        assert r2["show_divider"] is False
    assert len(saved) == 2


def test_template_instrumentation_and_front_field_extraction():
    qfmt = (
        '<div id="recto">{{Recto}}</div>'
        '<div style="display:none;" id="errorsData">{{Erreurs faites}}</div>'
        '<script>var x = "{{Tags}}";</script>'
    )
    fields = ["Recto", "Verso", "Mnemonics", "Erreurs faites"]
    front = sf.extract_front_field_names(qfmt, fields)
    assert front == ["Recto"]

    afmt = (
        '<div class="section" data-name="{{Recto}}">{{Recto}}</div>'
        '<div id="verso">{{Verso}}</div>'
        '<div>{{type:Verso}}</div>'
        '<div>{{cloze:Mnemonics}}</div>'
        '<script>var y = "{{Verso}}";</script>'
    )
    inst = sf.instrument_answer_template(afmt, fields)
    assert '<span class="fa-sfm-field-wrap" data-fa-field="Recto">{{Recto}}</span>' in inst
    assert '<span class="fa-sfm-field-wrap" data-fa-field="Verso">{{Verso}}</span>' in inst
    assert '<span class="fa-sfm-field-wrap" data-fa-field="Mnemonics">{{cloze:Mnemonics}}</span>' in inst
    # Attribute and type: and script must NOT be wrapped
    assert 'data-name="{{Recto}}"' in inst
    assert '<div>{{type:Verso}}</div>' in inst
    assert 'var y = "{{Verso}}"' not in inst


def test_hint_exceeds_reveal_only_schedules_reveal():
    cfg_flip = dict(DEFAULTS, sfm_hint_sec=30, sfm_auto_reveal_sec=20)
    card = _make_card(queue=2, ctype=2, cid=42)
    card.answer = lambda: "<div>Front</div><hr id='answer'><div>Back</div>"

    eval_rev = []
    eval_bot = []

    class FakeWeb:
        def eval(self, code):
            eval_rev.append(code)
        def update(self):
            pass

    class FakeBotWeb:
        def eval(self, code):
            eval_bot.append(code)

    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=FakeWeb(),
        bottom=SimpleNamespace(web=FakeBotWeb()),
    )

    with patch.object(sf, "get_config", return_value=cfg_flip), patch.object(sf, "mw", None):
        sf.set_question_timeouts(reviewer)
        # Since hint_sec (30) >= auto_reveal_sec (20), hint is suppressed and only reveal (20000ms) is scheduled
        assert any("faSfmSetQuestionTimers(0, 20000)" in c for c in eval_bot)


def test_hint_context_menu_and_hint_dialog():
    from PyQt6.QtWidgets import QMenu
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd

    card = _make_card(queue=2, ctype=2, cid=99)
    note = SimpleNamespace(
        note_type=lambda: {
            "name": "Basique-EDN",
            "flds": [{"name": "Recto"}, {"name": "Verso"}, {"name": "Mnemonics"}],
        }
    )
    card.note = lambda: note
    card.template = lambda: {"qfmt": "<div>{{Recto}}</div>", "afmt": "<div>{{Verso}}{{Mnemonics}}</div>"}
    card.answer = lambda: "<div>{{Recto}}</div><hr id='answer'><div>Back</div>"

    class FakeWeb:
        def eval(self, _code):
            pass
        def update(self):
            pass

    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=FakeWeb(),
        bottom=SimpleNamespace(web=FakeWeb()),
    )
    fake_mw = SimpleNamespace(reviewer=reviewer, col=None)
    cfg_test = dict(DEFAULTS, sfm_hint_sec=10, sfm_hint_notetype_rules={})

    with patch.object(sf, "mw", fake_mw), patch.object(sf, "get_config", return_value=cfg_test):
        # Available even when hint is not active yet -> direct action (no submenu)
        m_inactive = QMenu()
        sf._hint_active_card_id = None
        sf.on_webview_will_show_context_menu(reviewer.web, m_inactive)
        assert len([a for a in m_inactive.actions() if not a.isSeparator()]) == 1
        assert all(a.menu() is None for a in m_inactive.actions())

        # Active -> direct action as well
        sf._hint_active_card_id = 99
        m_active = QMenu()
        sf.on_webview_will_show_context_menu(reviewer.web, m_active)
        assert len([a for a in m_active.actions() if not a.isSeparator()]) == 1
        sf._hint_active_card_id = None

    # HintConfigDialog init, edit, save (per-notetype isolated)
    saved_rules = []
    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "hint_enabled": True, "alert_question_sec": 13, "hint_sec": 10, "auto_reveal_sec": 25}), \
         patch.object(hcd, "is_dark_theme", return_value=False), \
         patch.object(hcd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(hcd, "update_hint_notetype_rule", side_effect=lambda nt, **kw: saved_rules.append((nt, kw))), \
         patch.object(hcd, "refresh_redacted_hint", return_value=True), \
         patch.object(hcd, "rearm_reveal_after_hint_if_active"), \
         patch.object(hcd, "set_question_timeouts"):
        dlg = hcd.HintConfigDialog(None, reviewer, "Basique-EDN", ["Recto", "Verso", "Mnemonics"], ["Recto"], card)
        _get_hint_radio(dlg, "Mnemonics", "visible").setChecked(True)
        dlg.chk_first_letter.setChecked(True)
        dlg.chk_show_divider.setChecked(False)
        dlg.spin_hint.setValue(0)
        dlg.spin_auto_rev.setValue(30)
        dlg._save()

    assert len(saved_rules) == 1
    assert saved_rules[0][0] == "Basique-EDN"
    assert saved_rules[0][1]["field_updates"]["Mnemonics"] == "visible"
    assert saved_rules[0][1]["show_first_letter"] is True
    assert saved_rules[0][1]["show_divider"] is False
    assert saved_rules[0][1]["hint_enabled"] is True
    assert saved_rules[0][1]["timing_updates"]["hint_sec"] == 0
    assert saved_rules[0][1]["timing_updates"]["auto_reveal_sec"] == 30


def test_settings_dialog_hint_and_reveal_save_and_reset():
    saved_payloads = []
    initial = dict(DEFAULTS, sfm_separate_red_thresholds=True)
    dlg = _make_dialog(initial)
    assert dlg.spin_hint_sec.isEnabled() is True
    assert dlg.spin_red_hint_sec.isEnabled() is True

    dlg.spin_hint_sec.setValue(12)
    dlg.spin_red_hint_sec.setValue(16)
    dlg.spin_auto_reveal.setValue(28)
    dlg.spin_red_auto_reveal.setValue(35)
    with patch.object(sd, "get_config", return_value=dict(initial)), \
         patch.object(sd, "save_config", side_effect=saved_payloads.append):
        dlg._save()

    assert saved_payloads[0]["sfm_hint_sec"] == 12
    assert saved_payloads[0]["sfm_red_hint_sec"] == 16
    assert saved_payloads[0]["sfm_auto_reveal_sec"] == 28
    assert saved_payloads[0]["sfm_red_auto_reveal_sec"] == 35

    dlg._reset_defaults()
    assert dlg.spin_hint_sec.value() == DEFAULTS["sfm_hint_sec"]
    assert dlg.spin_red_hint_sec.value() == DEFAULTS["sfm_red_hint_sec"]
    assert dlg.spin_auto_reveal.value() == DEFAULTS["sfm_auto_reveal_sec"]
    assert dlg.spin_red_auto_reveal.value() == DEFAULTS["sfm_red_auto_reveal_sec"]


def test_tools_menu_hint_toggle_preserves_card_color_and_syncs():
    import Anki_EDN_Fatigue_Alert as fa_init
    from PyQt6.QtGui import QAction

    # Toggling sfm_hint_enabled preserves sfm_hint_sec (e.g. 0s immediate) and sfm_red_hint_sec
    cfg_state = dict(
        DEFAULTS,
        sfm_enabled=True,
        sfm_hint_enabled=True,
        sfm_separate_red_thresholds=True,
        sfm_hint_sec=0,
        sfm_red_hint_sec=10,
    )
    act_hint = QAction("Hint")
    act_hint.setCheckable(True)
    act_vis = QAction("Vis")
    act_vis.setCheckable(True)
    act_sfm = QAction("SFM")
    act_sfm.setCheckable(True)

    def _set_val(k, v):
        cfg_state[k] = v

    with patch.object(fa_init, "get_config", side_effect=lambda: dict(cfg_state)), \
         patch.object(fa_init, "set_value", side_effect=_set_val), \
         patch.object(fa_init, "_act_sfm_hint_toggle", act_hint), \
         patch.object(fa_init, "_act_sfm_visual_toggle", act_vis), \
         patch.object(fa_init, "_act_sfm_toggle", act_sfm), \
         patch.object(fa_init, "_refresh_active_reviewer_sfm"):
        fa_init._toggle_sfm_hint_mode()
        assert cfg_state["sfm_hint_enabled"] is False
        assert cfg_state["sfm_hint_sec"] == 0
        assert cfg_state["sfm_red_hint_sec"] == 10
        assert act_hint.isChecked() is False

        fa_init._toggle_sfm_hint_mode()
        assert cfg_state["sfm_hint_enabled"] is True
        assert cfg_state["sfm_hint_sec"] == 0
        assert cfg_state["sfm_red_hint_sec"] == 10
        assert act_hint.isChecked() is True

        # sfm_enabled=False disables hint & visual menu actions
        cfg_state["sfm_enabled"] = False
        fa_init.sync_menu_states(cfg_state)
        assert act_hint.isEnabled() is False
        assert act_vis.isEnabled() is False


def test_context_menu_and_hint_dialog_sync_and_clear_on_disable():
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd

    card = _make_card(queue=2, ctype=2, cid=123)
    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=SimpleNamespace(eval=lambda _c: None, update=lambda: None),
        bottom=SimpleNamespace(web=SimpleNamespace(eval=lambda _c: None)),
    )

    # 1. HintConfigDialog._save() rearms reveal when hint stays enabled (even at 0s), and clears when disabled
    rearm_calls = []
    cleared_dlg = []
    q_calls = []
    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "hint_enabled": True, "alert_question_sec": 0, "hint_sec": 10, "auto_reveal_sec": 25}), \
         patch.object(hcd, "get_config", return_value=dict(DEFAULTS, sfm_separate_red_thresholds=False)), \
         patch.object(hcd, "is_dark_theme", return_value=False):
        dlg = hcd.HintConfigDialog(None, reviewer, "Basique-EDN", ["Recto", "Verso"], ["Recto"], card)
        assert dlg.separate_red is False

    with patch.object(hcd, "update_hint_notetype_rule"), \
         patch.object(hcd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(hcd, "_notify_menu_sync"), \
         patch.object(hcd, "is_hint_active", return_value=True), \
         patch.object(hcd, "refresh_redacted_hint", return_value=True), \
         patch.object(hcd, "rearm_reveal_after_hint_if_active", side_effect=lambda r: rearm_calls.append(r)), \
         patch.object(hcd, "clear_reviewer_visual", side_effect=lambda r: cleared_dlg.append(r)), \
         patch.object(hcd, "set_question_timeouts", side_effect=lambda r: q_calls.append(r)):
        dlg.chk_hint_enabled.setChecked(True)
        dlg.spin_hint.setValue(0)
        dlg._save()
        assert len(rearm_calls) == 1
        assert len(cleared_dlg) == 0

        dlg.chk_hint_enabled.setChecked(False)
        dlg._save()
        assert len(cleared_dlg) == 1
        assert len(q_calls) == 1


def test_immediate_zero_sec_hint_and_per_notetype_isolation():
    card_basic = _make_card(queue=2, ctype=2, cid=201)
    card_basic.note = lambda: SimpleNamespace(note_type=lambda: {"name": "Basique-EDN", "flds": [{"name": "Recto"}, {"name": "Verso"}]})
    card_basic.template = lambda: {"qfmt": "{{Recto}}", "afmt": "{{Verso}}"}
    card_basic.answer = lambda: "<div>Front</div><hr id='answer'><div>Back</div>"

    card_syndrome = _make_card(queue=2, ctype=2, cid=202)
    card_syndrome.note = lambda: SimpleNamespace(note_type=lambda: {"name": "Syndrome-EDN", "flds": [{"name": "Nom"}, {"name": "Description"}]})
    card_syndrome.template = lambda: {"qfmt": "{{Nom}}", "afmt": "{{Description}}"}

    cfg = dict(
        DEFAULTS,
        sfm_hint_enabled=True,
        sfm_hint_sec=10,
        sfm_auto_reveal_sec=25,
        sfm_hint_notetype_rules={
            "Basique-EDN": {
                "fields": {},
                "show_first_letter": False,
                "show_divider": True,
                "hint_enabled": True,
                "hint_sec": 0,
                "auto_reveal_sec": 30,
            }
        },
    )

    with patch.object(sf, "get_config", return_value=cfg):
        p_basic = sf.get_sfm_config_for_card(card_basic)
        p_syn = sf.get_sfm_config_for_card(card_syndrome)
        assert p_basic["hint_sec"] == 0
        assert p_basic["auto_reveal_sec"] == 30
        assert p_syn["hint_sec"] == 10
        assert p_syn["auto_reveal_sec"] == 25

    bot_evals = []
    shown = []
    reviewer = SimpleNamespace(
        state="question",
        card=card_basic,
        web=SimpleNamespace(eval=lambda _c: None, update=lambda: None),
        bottom=SimpleNamespace(web=SimpleNamespace(eval=lambda c: bot_evals.append(c))),
    )
    with patch.object(sf, "get_config", return_value=cfg), \
         patch.object(sf, "mw", None), \
         patch.object(sf, "show_redacted_hint", side_effect=lambda r: (shown.append(r), True)[1]):
        sf.set_question_timeouts(reviewer)
        assert len(shown) == 1
        assert any("faSfmSetQuestionTimers(0, 30000)" in c for c in bot_evals)


def test_hint_shortcut_settings_and_toggle_even_when_sfm_disabled():
    dlg = _make_dialog(dark=False)
    dlg.chk_sfm_enabled.setChecked(False)
    assert dlg.edit_hint_hotkey.isEnabled() is True
    assert dlg.edit_hint_hotkey.text() == DEFAULTS["sfm_hotkey_show_hint"]

    dlg.edit_hint_hotkey.setText("H")
    saved_payloads = []
    with patch.object(sd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(sd, "save_config", side_effect=saved_payloads.append):
        dlg._save()
    assert saved_payloads[0]["sfm_hotkey_show_hint"] == "h"

    dlg._reset_defaults()
    assert dlg.edit_hint_hotkey.text() == DEFAULTS["sfm_hotkey_show_hint"]

    # Shortcut must be registered in review state even when sfm_enabled=False
    shortcuts = []
    cfg_disabled = dict(DEFAULTS, sfm_enabled=False, sfm_hint_enabled=False, sfm_hotkey_show_hint="c")
    with patch.object(sf, "get_config", return_value=cfg_disabled), \
         patch.object(sf, "mw", SimpleNamespace(reviewer=None, shortcut_broker=None)):
        sf.on_state_shortcuts_will_change("review", shortcuts)
    assert len(shortcuts) == 1
    assert shortcuts[0][0] == "c"

    # Toggle hint on question side regardless of timer/sfm state
    card = _make_card(queue=2, ctype=2, cid=303)
    card.note = lambda: SimpleNamespace(note_type=lambda: {"name": "Basique-EDN", "flds": [{"name": "Recto"}, {"name": "Verso"}]})
    card.template = lambda: {"qfmt": "{{Recto}}", "afmt": "{{Verso}}"}
    card.answer = lambda: "<div>Front</div><hr id='answer'><div>Back</div>"

    evals = []
    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=SimpleNamespace(eval=lambda c: evals.append(c), update=lambda: None),
    )
    sf._hint_active_card_id = None
    with patch.object(sf, "get_config", return_value=cfg_disabled):
        sf.on_toggle_hint_shortcut(reviewer)
        assert sf.is_hint_active(reviewer) is True
        assert any("faSfmShowRedactedHint" in c for c in evals)

        evals.clear()
        sf.on_toggle_hint_shortcut(reviewer)
        assert sf.is_hint_active(reviewer) is False
        assert any("faSfmClearRedactedHint" in c for c in evals)

    # Ignored on answer side
    evals.clear()
    reviewer.state = "answer"
    sf.on_toggle_hint_shortcut(reviewer)
    assert evals == []


def test_per_card_template_hint_rules_syndrome_and_semio():
    import Anki_EDN_Fatigue_Alert.config as cfg_mod
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd
    from Anki_EDN_Fatigue_Alert.config import get_hint_notetype_rule, make_hint_rule_key, update_hint_notetype_rule

    assert make_hint_rule_key("Syndrome-EDN", "Carte 1") == "Syndrome-EDN :: Carte 1"
    assert make_hint_rule_key("Syndrome-EDN", "") == "Syndrome-EDN"

    # 1. Legacy rule configured on Carte 1 ("Nom" hidden, "Description" redacted)
    #    must NOT redact "Description" when reviewing Carte 2 (where Description is on front).
    legacy_cfg = dict(
        DEFAULTS,
        sfm_hint_notetype_rules={
            "Syndrome-EDN": {
                "fields": {"Nom": "hidden", "Description": "redacted", "Mnemonics": "hidden"},
                "show_first_letter": False,
                "show_divider": False,
                "hint_enabled": True,
                "hint_sec": 3,
            }
        },
    )
    r_c1 = get_hint_notetype_rule("Syndrome-EDN", legacy_cfg, template_name="Carte 1", front_fields=["Nom"])
    assert r_c1["fields"]["Nom"] == "hidden"
    assert r_c1["fields"]["Description"] == "redacted"

    r_c2 = get_hint_notetype_rule("Syndrome-EDN", legacy_cfg, template_name="Carte 2", front_fields=["Description"])
    assert r_c2["fields"] == {}
    assert r_c2["hint_sec"] == 3

    # 2. Separate template rules isolate Carte 1 / Carte 2 (Syndrome) and Carte 1..3 (Sémio)
    mem_cfg = dict(DEFAULTS, sfm_hint_notetype_rules={})

    def _get_cfg():
        return mem_cfg

    def _save_cfg(c):
        snap = dict(c)
        mem_cfg.clear()
        mem_cfg.update(snap)

    with patch.object(cfg_mod, "get_config", side_effect=_get_cfg), patch.object(cfg_mod, "save_config", side_effect=_save_cfg):
        update_hint_notetype_rule(
            "Syndrome-EDN",
            template_name="Carte 1",
            field_updates={"Nom": "hidden", "Description": "redacted"},
            timing_updates={"hint_sec": 2},
        )
        update_hint_notetype_rule(
            "Syndrome-EDN",
            template_name="Carte 2",
            field_updates={"Description": "hidden", "Nom": "redacted"},
            timing_updates={"hint_sec": 5},
        )
        update_hint_notetype_rule(
            "Semiologie-EDN",
            template_name="Carte 1",
            field_updates={"Illustration": "hidden", "Nom": "redacted", "Description": "redacted"},
        )
        update_hint_notetype_rule(
            "Semiologie-EDN",
            template_name="Carte 2",
            field_updates={"Nom": "hidden", "Illustration": "redacted", "Description": "hidden"},
        )
        update_hint_notetype_rule(
            "Semiologie-EDN",
            template_name="Carte 3",
            field_updates={"Description": "hidden", "Nom": "redacted", "Illustration": "hidden"},
        )

    assert get_hint_notetype_rule("Syndrome-EDN", mem_cfg, template_name="Carte 1")["fields"]["Description"] == "redacted"
    assert get_hint_notetype_rule("Syndrome-EDN", mem_cfg, template_name="Carte 2")["fields"]["Nom"] == "redacted"
    assert get_hint_notetype_rule("Syndrome-EDN", mem_cfg, template_name="Carte 2")["fields"]["Description"] == "hidden"
    assert get_hint_notetype_rule("Semiologie-EDN", mem_cfg, template_name="Carte 2")["fields"]["Illustration"] == "redacted"
    assert get_hint_notetype_rule("Semiologie-EDN", mem_cfg, template_name="Carte 3")["fields"]["Nom"] == "redacted"

    # 3. HintConfigDialog displays template name and saves under that template
    card_c2 = _make_card(queue=2, ctype=2, cid=402)
    card_c2.note = lambda: SimpleNamespace(
        note_type=lambda: {
            "name": "Syndrome-EDN",
            "flds": [{"name": "Nom"}, {"name": "Description"}, {"name": "Mnemonics"}],
        }
    )
    card_c2.template = lambda: {"name": "Carte 2", "qfmt": "{{Description}}", "afmt": "{{Nom}}{{Mnemonics}}"}

    saved_calls = []
    with patch.object(hcd, "get_hint_notetype_rule", side_effect=lambda nt, **kw: get_hint_notetype_rule(nt, mem_cfg, **kw)), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "hint_enabled": True, "alert_question_sec": 0, "hint_sec": 5, "auto_reveal_sec": 20}), \
         patch.object(hcd, "is_dark_theme", return_value=False), \
         patch.object(hcd, "get_config", return_value=mem_cfg), \
         patch.object(hcd, "update_hint_notetype_rule", side_effect=lambda nt, **kw: saved_calls.append((nt, kw))), \
         patch.object(hcd, "refresh_redacted_hint", return_value=False), \
         patch.object(hcd, "set_question_timeouts"):
        dlg = hcd.HintConfigDialog(None, None, "Syndrome-EDN", ["Nom", "Description", "Mnemonics"], ["Description"], card_c2)
        assert dlg.template_name == "Carte 2"
        assert "Carte 2" in dlg.windowTitle()
        assert _get_hint_radio(dlg, "Nom", "redacted").isChecked() is True
        assert _get_hint_radio(dlg, "Description", "hidden").isChecked() is True
        dlg._save()

    assert len(saved_calls) == 1
    assert saved_calls[0][0] == "Syndrome-EDN"
    assert saved_calls[0][1]["template_name"] == "Carte 2"


def test_notetype_rule_overrides_deck_conf_in_get_sfm_config_for_card():
    cfg = dict(DEFAULTS)
    cfg.update({
        "sfm_use_deck_conf_overrides": True,
        "sfm_separate_red_thresholds": False,
        "sfm_hint_notetype_rules": {
            "Basique-EDN :: Carte 1": {
                "fields": {"Verso": "redacted"},
                "hint_enabled": True,
                "alert_question_sec": 55,
                "hint_sec": 0,
                "auto_reveal_sec": 22,
            }
        },
    })
    card = _make_card(queue=2, ctype=2, cid=501)
    card.note = lambda: SimpleNamespace(
        note_type=lambda: {"name": "Basique-EDN", "flds": [{"name": "Recto"}, {"name": "Verso"}]}
    )
    card.template = lambda: {"name": "Carte 1", "qfmt": "{{Recto}}", "afmt": "{{Verso}}"}

    fake_col = SimpleNamespace(
        decks=SimpleNamespace(
            config_dict_for_deck_id=lambda _did: {
                "autoAlert": 8,
                "autoHint": 4,
                "autoAnswer": 16,
                "autoAlertAnswer": 12,
                "autoAgain": 28,
            }
        )
    )
    fake_mw = SimpleNamespace(col=fake_col)

    with patch.object(sf, "get_config", return_value=cfg), patch.object(sf, "mw", fake_mw):
        res = sf.get_sfm_config_for_card(card)

    assert res["alert_question_sec"] == 55
    assert res["hint_sec"] == 0
    assert res["auto_reveal_sec"] == 22
    assert res["alert_answer_sec"] == 12
    assert res["auto_action_sec"] == 28


def test_user_files_config_persistence_and_fallback(tmp_path):
    import json
    import Anki_EDN_Fatigue_Alert.config as cfg_mod

    base_cfg = tmp_path / "config.json"
    user_cfg = tmp_path / "user_files" / "config.json"
    base_cfg.write_text(json.dumps({"window_size": 7}), encoding="utf-8")

    with patch.object(cfg_mod, "_CONFIG_PATH", str(base_cfg)), \
         patch.object(cfg_mod, "_USER_CONFIG_PATH", str(user_cfg)), \
         patch.object(cfg_mod, "_CACHED_CONFIG", None):
        loaded = cfg_mod.get_config()
        assert loaded["window_size"] == 7
        assert not user_cfg.exists()

        loaded["window_size"] = 11
        cfg_mod.save_config(loaded)
        assert user_cfg.exists()
        assert json.loads(base_cfg.read_text(encoding="utf-8"))["window_size"] == 7
        assert json.loads(user_cfg.read_text(encoding="utf-8"))["window_size"] == 11

        cfg_mod._CACHED_CONFIG = None
        reloaded = cfg_mod.get_config()
        assert reloaded["window_size"] == 11


def test_alert_dialog_ergonomics_and_pause_flow():
    import Anki_EDN_Fatigue_Alert as fa_init
    from Anki_EDN_Fatigue_Alert.alert_dialog import FatigueAlertDialog
    from PyQt6.QtWidgets import QLabel

    stats_red = {
        "total_cards": 25,
        "card_mode": "red",
        "baseline_mean_time": 10.0,
        "baseline_source": "deck",
        "window_mean_time": 22.0,
        "window_error_rate": 0,
        "time_ratio_adj": 0.0,
        "error_rate_adj": 0.0,
        "time_fatigue": True,
        "error_fatigue": False,
    }
    with patch("Anki_EDN_Fatigue_Alert.alert_dialog.is_dark_theme", return_value=False):
        dlg = FatigueAlertDialog(None, stats_red)

    ss = dlg.styleSheet()
    assert "QToolTip, CustomLabel, QLabel[customTooltip=\"true\"]" in ss
    assert "border-radius: 10px" not in ss
    labels_text = [lbl.text() for lbl in dlg.findChildren(QLabel)]
    assert "—" in labels_text
    assert "0%" not in labels_text

    # Test true_positive pauses timers and moves state to overview
    from PyQt6.QtWidgets import QWidget
    moved_states = []
    suspended = []
    fake_reviewer = SimpleNamespace()
    fake_mw = QWidget()
    fake_mw.state = "review"
    fake_mw.reviewer = fake_reviewer
    fake_mw.moveToState = lambda st: moved_states.append(st)
    fake_analyzer = SimpleNamespace(
        get_stats=lambda: stats_red,
        handle_feedback=lambda _fb: None,
        clear_window=lambda: None,
    )
    with patch.object(fa_init, "mw", fake_mw), \
         patch.object(fa_init, "get_analyzer", return_value=fake_analyzer), \
         patch.object(fa_init, "suspend_timers", side_effect=lambda r: suspended.append(r)), \
         patch("Anki_EDN_Fatigue_Alert.alert_dialog.is_dark_theme", return_value=False):
        fa_init._current_alert_dialog = None
        fa_init._show_alert()
        assert fa_init._current_alert_dialog is not None
        fa_init._current_alert_dialog._submit("true_positive")
        assert suspended == [fake_reviewer]
        assert moved_states == ["overview"]
        fa_init._current_alert_dialog = None


def test_hint_config_dialog_ergonomics_and_warning():
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd
    from Anki_EDN_Fatigue_Alert.i18n import tr

    card = _make_card(queue=2, ctype=2, cid=88)
    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "hint_enabled": True, "alert_question_sec": 0, "hint_sec": 0, "auto_reveal_sec": 20}), \
         patch.object(hcd, "is_dark_theme", return_value=False):
        dlg = hcd.HintConfigDialog(None, SimpleNamespace(), "Basique-EDN", ["Recto", "Verso"], ["Recto"], card)

    assert "&&" in dlg.chk_show_divider.text()
    assert dlg.spin_hint.specialValueText() == tr("sfm_hint_immediate")
    assert dlg.lbl_timing_warn.isHidden() is True
    dlg.spin_hint.setValue(25)
    assert dlg.lbl_timing_warn.isHidden() is False


def test_settings_dialog_dynamic_all_cards_header_and_warning():
    from Anki_EDN_Fatigue_Alert.i18n import tr

    dlg = _make_dialog({"sfm_enabled": True, "sfm_separate_red_thresholds": False, "separate_red_thresholds": False})
    assert dlg.lbl_sfm_green_col.text() == tr("settings_col_all")
    assert dlg.lbl_thresh_green_col.text() == tr("settings_col_all")
    assert dlg.spin_hint_sec.specialValueText() == tr("sfm_hint_immediate")
    assert dlg.lbl_sfm_timing_warn.isHidden() is True

    dlg.spin_auto_reveal.setValue(10)
    dlg.spin_hint_sec.setValue(12)
    assert dlg.lbl_sfm_timing_warn.isHidden() is False


def test_speed_focus_timer_stopped_and_hint_shortcut_cancel():
    card = _make_card(queue=2, ctype=2, cid=99)
    rev_evals = []
    bot_evals = []

    class FakeWeb:
        def eval(self, code):
            rev_evals.append(code)
        def update(self):
            pass

    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=FakeWeb(),
        bottom=SimpleNamespace(web=FakeWeb()),
    )

    with patch.object(sf, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(sf, "stop_screen_overlay") as mock_stop, \
         patch.object(sf, "tooltip") as mock_tip, \
         patch.object(sf, "mw", None):
        assert sf.webview_message_handler(reviewer, "fa_sfm:timer_stopped") is True
        assert mock_stop.called
        assert mock_tip.called
        assert any("faSfmClearAlertVisual" in c for c in rev_evals)

        sf._hint_active_card_id = 99
        rev_evals.clear()
        sf.on_toggle_hint_shortcut(reviewer)
        assert any("faSfmCancelHintTimer" in c for c in rev_evals)
        assert any("faSfmClearRedactedHint" in c for c in rev_evals)


def test_speed_focus_silent_clear_and_suspend_vs_more_time():
    from pathlib import Path

    card = _make_card(queue=2, ctype=2, cid=100)
    rev_evals = []
    bot_evals = []

    class FakeRevWeb:
        def eval(self, code):
            rev_evals.append(code)

    class FakeBotWeb:
        def eval(self, code):
            bot_evals.append(code)

    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=FakeRevWeb(),
        bottom=SimpleNamespace(web=FakeBotWeb()),
    )

    with patch.object(sf, "stop_screen_overlay"), \
         patch.object(sf, "tooltip") as mock_tip, \
         patch.object(sf, "mw", None):
        sf.clear_all_timeouts(reviewer)
        assert len(bot_evals) == 1
        assert "faSfmClearCurrentTimeout(false)" in bot_evals[0]
        assert not mock_tip.called

        bot_evals.clear()
        sf.suspend_timers(reviewer)
        assert len(bot_evals) == 1
        assert "faSfmClearCurrentTimeout(false)" in bot_evals[0]
        assert not mock_tip.called

        bot_evals.clear()
        sf.on_more_time(reviewer)
        assert len(bot_evals) == 1
        assert "faSfmClearCurrentTimeout(false)" in bot_evals[0]
        assert mock_tip.call_count == 1

    js_path = Path(sf.__file__).parent / "web" / "fa-bottom-bar.js"
    js_src = js_path.read_text(encoding="utf-8")
    assert "function faSfmClearCurrentTimeout(notifyPython)" in js_src
    assert 'if (notifyPython === true && typeof pycmd !== "undefined")' in js_src
    assert 'onclick="faSfmClearCurrentTimeout(true);"' in js_src


def test_settings_dialog_ctrl_enter_saves_and_commits_spinbox():
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeyEvent, QKeySequence

    dlg = _make_dialog(DEFAULTS)
    assert len(dlg._ctrl_enter_shortcuts) == 2
    seqs = [sc.key().toString() for sc in dlg._ctrl_enter_shortcuts]
    assert seqs == [QKeySequence("Ctrl+Return").toString(), QKeySequence("Ctrl+Enter").toString()]
    assert all(sc.context() == Qt.ShortcutContext.WindowShortcut for sc in dlg._ctrl_enter_shortcuts)

    # Uncommitted spinbox text must be committed on Ctrl+Enter save
    dlg.spin_window.lineEdit().setText("11")
    saved = []
    with patch.object(sd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(sd, "save_config", side_effect=saved.append):
        dlg._ctrl_enter_shortcuts[0].activated.emit()

    assert len(saved) == 1
    assert saved[0]["window_size"] == 11

    # keyPressEvent handles Ctrl+Return and Ctrl+Enter, ignores plain Return
    ev_plain = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
    assert sd.is_ctrl_enter_event(ev_plain) is False

    ev_ctrl_ret = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    ev_ctrl_ent = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Enter, Qt.KeyboardModifier.ControlModifier)
    assert sd.is_ctrl_enter_event(ev_ctrl_ret) is True
    assert sd.is_ctrl_enter_event(ev_ctrl_ent) is True

    with patch.object(dlg, "_save") as mock_save:
        dlg.keyPressEvent(ev_plain)
        assert mock_save.call_count == 0

        ev_ctrl_ret.ignore()
        dlg.keyPressEvent(ev_ctrl_ret)
        assert mock_save.call_count == 1
        assert ev_ctrl_ret.isAccepted() is True

        ev_ctrl_ent.ignore()
        dlg.keyPressEvent(ev_ctrl_ent)
        assert mock_save.call_count == 2
        assert ev_ctrl_ent.isAccepted() is True


def test_hint_config_dialog_ctrl_enter_saves_and_commits_spinbox():
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeyEvent, QKeySequence
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd

    card = _make_card(queue=2, ctype=2, cid=89)
    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "alert_question_sec": 0, "hint_sec": 10, "auto_reveal_sec": 25}), \
         patch.object(hcd, "is_dark_theme", return_value=False):
        dlg = hcd.HintConfigDialog(None, SimpleNamespace(), "Basique-EDN", ["Recto", "Verso"], ["Recto"], card)

    assert len(dlg._ctrl_enter_shortcuts) == 2
    seqs = [sc.key().toString() for sc in dlg._ctrl_enter_shortcuts]
    assert seqs == [QKeySequence("Ctrl+Return").toString(), QKeySequence("Ctrl+Enter").toString()]
    assert all(sc.context() == Qt.ShortcutContext.WindowShortcut for sc in dlg._ctrl_enter_shortcuts)

    dlg.spin_hint.lineEdit().setText("17")
    saved_rules = []
    with patch.object(hcd, "update_hint_notetype_rule", side_effect=lambda *a, **kw: saved_rules.append((a, kw))), \
         patch.object(hcd, "refresh_redacted_hint", return_value=False), \
         patch.object(hcd, "set_question_timeouts"):
        dlg._ctrl_enter_shortcuts[1].activated.emit()

    assert len(saved_rules) == 1
    assert saved_rules[0][1]["timing_updates"]["hint_sec"] == 17

    ev_plain = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
    ev_ctrl_ret = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    ev_ctrl_ent = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Enter, Qt.KeyboardModifier.ControlModifier)

    with patch.object(dlg, "_save") as mock_save:
        dlg.keyPressEvent(ev_plain)
        assert mock_save.call_count == 0

        ev_ctrl_ret.ignore()
        dlg.keyPressEvent(ev_ctrl_ret)
        assert mock_save.call_count == 1
        assert ev_ctrl_ret.isAccepted() is True

        ev_ctrl_ent.ignore()
        dlg.keyPressEvent(ev_ctrl_ent)
        assert mock_save.call_count == 2
        assert ev_ctrl_ent.isAccepted() is True


def test_hint_notetype_rule_ankicollab_suffix_matching():
    import Anki_EDN_Fatigue_Alert.config as cfg_mod

    cfg = {
        "sfm_hint_notetype_rules": {
            "Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1": {
                "fields": {"Recto": "hidden", "Verso": "redacted", "Sources": "hidden"},
                "show_first_letter": False,
                "show_divider": False,
                "hint_enabled": True,
                "alert_question_sec": 55,
                "hint_sec": 0,
                "auto_reveal_sec": 30,
            },
            "Texte à trous-EDN-Picat-918aa (AnkiCollab)": {
                "fields": {"Texte": "hidden", "Sources": "hidden"},
                "show_first_letter": False,
                "show_divider": False,
            },
        }
    }

    # Note type without (AnkiCollab) matches rule saved with (AnkiCollab)
    r1 = cfg_mod.get_hint_notetype_rule("Basique-EDN-Picat-8b691", cfg, template_name="Carte 1")
    assert r1["fields"] == {"Recto": "hidden", "Verso": "redacted", "Sources": "hidden"}
    assert r1["show_divider"] is False
    assert r1["hint_enabled"] is True
    assert r1["alert_question_sec"] == 55
    assert r1["hint_sec"] == 0
    assert r1["auto_reveal_sec"] == 30

    # Reverse direction: rule saved without (AnkiCollab) matches note type with (AnkiCollab)
    rev_cfg = {
        "sfm_hint_notetype_rules": {
            "Basique-EDN-Picat-8b691 :: Carte 1": {
                "fields": {"Verso": "redacted"},
                "show_divider": False,
                "alert_question_sec": 42,
            }
        }
    }
    r2 = cfg_mod.get_hint_notetype_rule("Basique-EDN-Picat-8b691 (AnkiCollab)", rev_cfg, template_name="Carte 1")
    assert r2["fields"] == {"Verso": "redacted"}
    assert r2["show_divider"] is False
    assert r2["alert_question_sec"] == 42

    # Exact match takes precedence over (AnkiCollab) variant
    prec_cfg = {
        "sfm_hint_notetype_rules": {
            "Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1": {
                "fields": {"Verso": "hidden"},
                "alert_question_sec": 55,
            },
            "Basique-EDN-Picat-8b691 :: Carte 1": {
                "fields": {"Verso": "visible"},
                "alert_question_sec": 12,
            },
        }
    }
    r3 = cfg_mod.get_hint_notetype_rule("Basique-EDN-Picat-8b691", prec_cfg, template_name="Carte 1")
    assert r3["fields"] == {"Verso": "visible"}
    assert r3["alert_question_sec"] == 12

    # Legacy note-type fallback across (AnkiCollab) suffix differences
    r4 = cfg_mod.get_hint_notetype_rule("Texte à trous-EDN-Picat-918aa", cfg, template_name="Cloze")
    assert r4["fields"] == {"Texte": "hidden", "Sources": "hidden"}
    assert r4["show_divider"] is False

    # Partial update on non-suffixed name preserves inherited (AnkiCollab) fields & timings
    state = {
        "sfm_hint_notetype_rules": dict(cfg["sfm_hint_notetype_rules"]),
    }
    with patch.object(cfg_mod, "get_config", side_effect=lambda: state), \
         patch.object(cfg_mod, "save_config", side_effect=lambda c: state.update(c)):
        updated = cfg_mod.update_hint_notetype_rule(
            "Basique-EDN-Picat-8b691",
            template_name="Carte 1",
            show_first_letter=True,
        )
    assert updated["show_first_letter"] is True
    assert updated["show_divider"] is False
    assert updated["fields"] == {"Recto": "hidden", "Verso": "redacted", "Sources": "hidden"}
    assert updated["alert_question_sec"] == 55
    assert updated["auto_reveal_sec"] == 30


def test_global_hint_disable_overrides_per_notetype_hint_enabled():
    """Global sfm_hint_enabled=False must disable hints on all card types, even with per-notetype hint_enabled=True."""
    cfg = dict(
        DEFAULTS,
        sfm_enabled=True,
        sfm_hint_enabled=False,
        sfm_hint_sec=0,
        sfm_auto_reveal_sec=25,
        sfm_hint_notetype_rules={
            "Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1": {
                "fields": {"Recto": "hidden", "Verso": "redacted"},
                "show_first_letter": False,
                "show_divider": False,
                "hint_enabled": True,
                "alert_question_sec": 0,
                "hint_sec": 0,
                "auto_reveal_sec": 25,
            }
        },
    )
    card = _make_card(queue=2, ctype=2, cid=601)
    card.note = lambda: SimpleNamespace(
        note_type=lambda: {"name": "Basique-EDN-Picat-8b691 (AnkiCollab)", "flds": [{"name": "Recto"}, {"name": "Verso"}]}
    )
    card.template = lambda: {"name": "Carte 1", "qfmt": "{{Recto}}", "afmt": "{{Verso}}"}

    with patch.object(sf, "get_config", return_value=cfg), patch.object(sf, "mw", None):
        params = sf.get_sfm_config_for_card(card)
    assert params["hint_enabled"] is False

    # set_question_timeouts must NOT show redacted hint when global hint is disabled
    shown = []
    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=SimpleNamespace(eval=lambda _c: None, update=lambda: None),
        bottom=SimpleNamespace(web=SimpleNamespace(eval=lambda _c: None)),
    )
    with patch.object(sf, "get_config", return_value=cfg), \
         patch.object(sf, "mw", None), \
         patch.object(sf, "show_redacted_hint", side_effect=lambda r: (shown.append(r), True)[1]):
        sf.set_question_timeouts(reviewer)
    assert shown == []

    # When global sfm_hint_enabled=True, per-notetype hint_enabled=False still disables that specific card type
    cfg["sfm_hint_enabled"] = True
    cfg["sfm_hint_notetype_rules"]["Basique-EDN-Picat-8b691 (AnkiCollab) :: Carte 1"]["hint_enabled"] = False
    with patch.object(sf, "get_config", return_value=cfg), patch.object(sf, "mw", None):
        params_opt_out = sf.get_sfm_config_for_card(card)
    assert params_opt_out["hint_enabled"] is False


def test_central_settings_propagates_changed_timings_and_exposes_notetype_selector():
    """Changing global timers in central settings clears matching per-notetype overrides while keeping field rules."""
    initial = dict(
        DEFAULTS,
        sfm_enabled=True,
        sfm_hint_enabled=True,
        sfm_alert_question_sec=0,
        sfm_hint_sec=0,
        sfm_auto_reveal_sec=25,
        sfm_hint_notetype_rules={
            "Basique-EDN :: Carte 1": {
                "fields": {"Recto": "hidden", "Verso": "redacted"},
                "show_first_letter": False,
                "show_divider": False,
                "hint_enabled": True,
                "alert_question_sec": 55,
                "hint_sec": 0,
                "auto_reveal_sec": 30,
                "red_alert_question_sec": None,
                "red_hint_sec": None,
                "red_auto_reveal_sec": None,
            }
        },
    )
    dlg = _make_dialog(initial)
    assert dlg.combo_hint_notetype.count() >= 1
    assert dlg.btn_configure_notetype.isEnabled() is True
    assert dlg.btn_reset_all_notetype_timings.isHidden() is False

    # Change only hint_sec and auto_reveal_sec in central menu -> alert_question_sec (55) stays preserved
    dlg.spin_hint_sec.setValue(4)
    dlg.spin_auto_reveal.setValue(22)

    saved = []
    with patch.object(sd, "get_config", return_value=dict(initial)), \
         patch.object(sd, "save_config", side_effect=saved.append):
        dlg._save()

    assert len(saved) == 1
    rule = saved[0]["sfm_hint_notetype_rules"]["Basique-EDN :: Carte 1"]
    assert rule["fields"] == {"Recto": "hidden", "Verso": "redacted"}
    assert rule["hint_sec"] is None
    assert rule["auto_reveal_sec"] is None
    assert rule["alert_question_sec"] == 55

    # Reset all per-card-type timings button clears remaining overrides while keeping fields
    state = dict(saved[0])
    with patch.object(sd, "get_config", return_value=state), \
         patch.object(sd, "save_config", side_effect=lambda c: state.update(c)):
        dlg._clear_all_notetype_timings()
    assert state["sfm_hint_notetype_rules"]["Basique-EDN :: Carte 1"]["alert_question_sec"] is None
    assert state["sfm_hint_notetype_rules"]["Basique-EDN :: Carte 1"]["fields"] == {"Recto": "hidden", "Verso": "redacted"}
    assert dlg.btn_reset_all_notetype_timings.isHidden() is True


def test_hint_config_dialog_untouched_timings_do_not_lock_overrides_and_global_off_notice():
    """Editing only fields in HintConfigDialog must NOT write timing overrides; global off shows warning."""
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd

    cfg_off = dict(DEFAULTS, sfm_hint_enabled=False, sfm_alert_question_sec=0, sfm_hint_sec=5, sfm_auto_reveal_sec=25)
    saved_calls = []

    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {"Recto": "hidden", "Verso": "redacted"}, "show_first_letter": False, "show_divider": False, "hint_enabled": None, "alert_question_sec": None, "hint_sec": None, "auto_reveal_sec": None}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "hint_enabled": False, "alert_question_sec": 0, "hint_sec": 5, "auto_reveal_sec": 25}), \
         patch.object(hcd, "get_config", return_value=cfg_off), \
         patch.object(hcd, "is_dark_theme", return_value=False), \
         patch.object(hcd, "update_hint_notetype_rule", side_effect=lambda *a, **kw: saved_calls.append((a, kw))):
        dlg = hcd.HintConfigDialog(None, None, "Basique-EDN", ["Recto", "Verso"], ["Recto"], card=None, template_name="Carte 1")
        assert dlg.lbl_global_hint_warn.isHidden() is False
        assert dlg.chk_hint_enabled.isChecked() is True
        dlg.chk_first_letter.setChecked(True)
        dlg._save()

    assert len(saved_calls) == 1
    assert saved_calls[0][1]["timing_updates"] is None
    assert saved_calls[0][1]["show_first_letter"] is True





