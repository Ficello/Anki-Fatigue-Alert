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
    dlg = _make_dialog({"enabled": True, "sfm_enabled": True, "sfm_auto_action": "again"})
    assert dlg.tabs.count() == 2

    general_tab = dlg.tabs.widget(0)
    advanced_tab = dlg.tabs.widget(1)

    # Tab 0: General (fatigue enable + cooldown + full Speed Focus)
    assert dlg.chk_enabled.isChecked() is True
    assert dlg.chk_enabled.parentWidget() is dlg.card_fatigue_general
    assert dlg.card_fatigue_general.parentWidget() is general_tab
    assert dlg.spin_cooldown_min.value() == DEFAULTS["cooldown_minutes"]
    assert dlg.spin_cooldown_cards.value() == DEFAULTS["cooldown_cards"]
    assert dlg.spin_pause_tolerance.value() == DEFAULTS["pause_tolerance_minutes"]
    assert dlg.chk_sfm_enabled.isChecked() is True
    assert dlg.spin_hint_sec.value() == DEFAULTS["sfm_hint_sec"]
    assert dlg.spin_auto_reveal.value() == DEFAULTS["sfm_auto_reveal_sec"]
    assert dlg.card_sfm_timers.parentWidget() is general_tab
    assert dlg.card_sfm_opts.parentWidget() is general_tab
    assert dlg.chk_sfm_separate_red.isChecked() is True
    assert dlg.combo_auto_action.currentData() == "again"
    assert dlg.spin_auto_action_delay.isEnabled() is True
    assert dlg.spin_red_auto_action_delay.isEnabled() is True
    assert dlg.chk_auto_skip.isEnabled() is True

    # Tab 1: Advanced (thresholds + detection + revlog)
    assert dlg.card_thresh.parentWidget() is advanced_tab
    assert dlg.card_detect.parentWidget() is advanced_tab
    assert dlg.card_revlog.parentWidget() is advanced_tab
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
    assert DEFAULTS["sfm_hint_sec"] == 10
    assert DEFAULTS["sfm_red_hint_sec"] == 10
    assert DEFAULTS["sfm_auto_reveal_sec"] == 25
    assert DEFAULTS["sfm_red_auto_reveal_sec"] == 25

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
    assert dlg.spin_hint_sec.value() == 10
    assert dlg.spin_red_hint_sec.value() == 10
    assert dlg.spin_auto_reveal.value() == 25
    assert dlg.spin_red_auto_reveal.value() == 25


def test_hint_notetype_rules_config():
    import Anki_EDN_Fatigue_Alert.config as cfg_mod

    state = dict(DEFAULTS)
    with patch.object(cfg_mod, "get_config", side_effect=lambda: state), \
         patch.object(cfg_mod, "save_config", side_effect=lambda c: state.update(c)):
        default_rule = cfg_mod.get_hint_notetype_rule("Basique-EDN")
        assert default_rule == {"fields": {}, "show_first_letter": False, "show_divider": True}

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
        assert len(menu_inactive.actions()) == 0

        sf._hint_active_card_id = 77
        menu_active = QMenu()
        sf.on_webview_will_show_context_menu(web, menu_active)
        titles = [a.text() for a in menu_active.actions() if not a.isSeparator()]
        assert any("Mode Indice" in t or "Hint Mode" in t for t in titles)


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
    assert state["sfm_hint_sec"] == 12
    assert state["sfm_auto_reveal_sec"] == 28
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
        # Not active yet -> menu untouched
        m_inactive = QMenu()
        sf._hint_active_card_id = None
        sf.on_webview_will_show_context_menu(reviewer.web, m_inactive)
        assert len(m_inactive.actions()) == 0

        # Active -> submenu added
        sf._hint_active_card_id = 99
        m_active = QMenu()
        sf.on_webview_will_show_context_menu(reviewer.web, m_active)
        submenus = [a.menu() for a in m_active.actions() if a.menu() is not None]
        assert len(submenus) == 1
        sf._hint_active_card_id = None

    # HintConfigDialog init, edit, save
    saved_cfgs = []
    saved_rules = []
    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "alert_question_sec": 13, "hint_sec": 10, "auto_reveal_sec": 25}), \
         patch.object(hcd, "is_dark_theme", return_value=False), \
         patch.object(hcd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(hcd, "save_config", side_effect=saved_cfgs.append), \
         patch.object(hcd, "update_hint_notetype_rule", side_effect=lambda nt, **kw: saved_rules.append((nt, kw))), \
         patch.object(hcd, "refresh_redacted_hint", return_value=True), \
         patch.object(hcd, "set_question_timeouts"):
        dlg = hcd.HintConfigDialog(None, reviewer, "Basique-EDN", ["Recto", "Verso", "Mnemonics"], ["Recto"], card)
        _get_hint_radio(dlg, "Mnemonics", "visible").setChecked(True)
        dlg.chk_first_letter.setChecked(True)
        dlg.chk_show_divider.setChecked(False)
        dlg.spin_hint.setValue(14)
        dlg.spin_auto_rev.setValue(30)
        dlg._save()

    assert len(saved_rules) == 1
    assert saved_rules[0][0] == "Basique-EDN"
    assert saved_rules[0][1]["field_updates"]["Mnemonics"] == "visible"
    assert saved_rules[0][1]["show_first_letter"] is True
    assert saved_rules[0][1]["show_divider"] is False
    assert saved_cfgs[0]["sfm_hint_sec"] == 14
    assert saved_cfgs[0]["sfm_auto_reveal_sec"] == 30


def test_settings_dialog_hint_and_reveal_save_and_reset():
    saved_payloads = []
    initial = dict(DEFAULTS)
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

    # Case 1: separate red thresholds ON, green=5, red=0 -> off -> on preserves red=0
    cfg_state = dict(
        DEFAULTS,
        sfm_enabled=True,
        sfm_separate_red_thresholds=True,
        sfm_hint_sec=5,
        sfm_red_hint_sec=0,
    )
    act_hint = QAction("Hint")
    act_hint.setCheckable(True)
    act_vis = QAction("Vis")
    act_vis.setCheckable(True)
    act_sfm = QAction("SFM")
    act_sfm.setCheckable(True)

    with patch.object(fa_init, "get_config", side_effect=lambda: dict(cfg_state)), \
         patch.object(fa_init, "save_config", side_effect=lambda c: cfg_state.update(c), create=True), \
         patch.object(fa_init, "_act_sfm_hint_toggle", act_hint), \
         patch.object(fa_init, "_act_sfm_visual_toggle", act_vis), \
         patch.object(fa_init, "_act_sfm_toggle", act_sfm), \
         patch.object(fa_init, "_refresh_active_reviewer_sfm"), \
         patch("Anki_EDN_Fatigue_Alert.config.save_config", side_effect=lambda c: cfg_state.update(c)):
        fa_init._last_hint_sec_backup = None
        fa_init._last_red_hint_sec_backup = None

        fa_init._toggle_sfm_hint_mode()
        assert cfg_state["sfm_hint_sec"] == 0
        assert cfg_state["sfm_red_hint_sec"] == 0
        assert act_hint.isChecked() is False

        fa_init._toggle_sfm_hint_mode()
        assert cfg_state["sfm_hint_sec"] == 5
        assert cfg_state["sfm_red_hint_sec"] == 0
        assert act_hint.isChecked() is True

        # Case 2: separate red thresholds OFF -> sfm_red_hint_sec is untouched
        cfg_state["sfm_separate_red_thresholds"] = False
        cfg_state["sfm_red_hint_sec"] = 12
        fa_init._toggle_sfm_hint_mode()
        assert cfg_state["sfm_hint_sec"] == 0
        assert cfg_state["sfm_red_hint_sec"] == 12
        fa_init._toggle_sfm_hint_mode()
        assert cfg_state["sfm_hint_sec"] == 5
        assert cfg_state["sfm_red_hint_sec"] == 12

        # Case 3: sfm_enabled=False disables hint & visual menu actions
        cfg_state["sfm_enabled"] = False
        fa_init.sync_menu_states(cfg_state)
        assert act_hint.isEnabled() is False
        assert act_vis.isEnabled() is False


def test_context_menu_and_hint_dialog_sync_and_clear_on_zero():
    from PyQt6.QtWidgets import QMenu
    import Anki_EDN_Fatigue_Alert.hint_config_dialog as hcd

    card = _make_card(queue=2, ctype=2, cid=123)
    reviewer = SimpleNamespace(
        state="question",
        card=card,
        web=SimpleNamespace(eval=lambda _c: None, update=lambda: None),
        bottom=SimpleNamespace(web=SimpleNamespace(eval=lambda _c: None)),
    )

    # 1. Context menu timing preset notifies menu sync and clears hint when set to 0
    sync_calls = []
    cleared = []
    rearmed_q = []
    menu = QMenu()
    with patch.object(sf, "set_value") as mock_set, \
         patch.object(sf, "is_hint_active", return_value=True), \
         patch.object(sf, "clear_reviewer_visual", side_effect=lambda r: cleared.append(r)), \
         patch.object(sf, "set_question_timeouts", side_effect=lambda r: rearmed_q.append(r)):
        sf.register_menu_sync_callback(lambda: sync_calls.append(True))
        sf._add_timing_preset_submenu(menu, "Hint", "sfm_hint_sec", 10, [0, 5, 10], reviewer, rearm_reveal=True)
        sub = menu.actions()[0].menu()
        zero_act = [a for a in sub.actions() if not a.isSeparator()][0]
        zero_act.trigger()
        mock_set.assert_called_once_with("sfm_hint_sec", 0)
        assert len(sync_calls) == 1
        assert len(cleared) == 1
        assert len(rearmed_q) == 1
        sf.register_menu_sync_callback(None)

    # 2. HintConfigDialog._save() rearms reveal when hint stays >0, and clears when set to 0
    rearm_calls = []
    cleared_dlg = []
    q_calls = []
    with patch.object(hcd, "get_hint_notetype_rule", return_value={"fields": {}, "show_first_letter": False, "show_divider": True}), \
         patch.object(hcd, "get_sfm_config_for_card", return_value={"card_mode": "green", "alert_question_sec": 0, "hint_sec": 10, "auto_reveal_sec": 25}), \
         patch.object(hcd, "get_config", return_value=dict(DEFAULTS, sfm_separate_red_thresholds=False)), \
         patch.object(hcd, "is_dark_theme", return_value=False):
        dlg = hcd.HintConfigDialog(None, reviewer, "Basique-EDN", ["Recto", "Verso"], ["Recto"], card)
        assert dlg.separate_red is False

    with patch.object(hcd, "update_hint_notetype_rule"), \
         patch.object(hcd, "get_config", return_value=dict(DEFAULTS)), \
         patch.object(hcd, "save_config"), \
         patch.object(hcd, "_notify_menu_sync"), \
         patch.object(hcd, "is_hint_active", return_value=True), \
         patch.object(hcd, "refresh_redacted_hint", return_value=True), \
         patch.object(hcd, "rearm_reveal_after_hint_if_active", side_effect=lambda r: rearm_calls.append(r)), \
         patch.object(hcd, "clear_reviewer_visual", side_effect=lambda r: cleared_dlg.append(r)), \
         patch.object(hcd, "set_question_timeouts", side_effect=lambda r: q_calls.append(r)):
        dlg.spin_hint.setValue(8)
        dlg._save()
        assert len(rearm_calls) == 1
        assert len(cleared_dlg) == 0

        dlg.spin_hint.setValue(0)
        dlg._save()
        assert len(cleared_dlg) == 1
        assert len(q_calls) == 1
