"""Unit tests for FatigueSettingsDialog, card color thresholds, Speed Focus and FatigueAnalyzer."""
import aqt.qt  # Must be imported before QApplication on Windows
from types import SimpleNamespace
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEvent

import Anki_EDN_Fatigue_Alert.settings_dialog as sd
import Anki_EDN_Fatigue_Alert.speed_focus as sf
import Anki_EDN_Fatigue_Alert.analyzer as az
from Anki_EDN_Fatigue_Alert.config import DEFAULTS, merge_config_with_defaults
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
    assert dlg.spin_red_alert_question.isEnabled() is False
    assert dlg.spin_red_auto_reveal.isEnabled() is False
    assert dlg.spin_red_alert_answer.isEnabled() is False
    assert dlg.spin_red_auto_action_delay.isEnabled() is False
    assert dlg.lbl_sfm_red_col.isEnabled() is False

    dlg.chk_sfm_enabled.setChecked(False)
    assert dlg.spin_alert_question.isEnabled() is False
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
