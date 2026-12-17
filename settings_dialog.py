"""
Settings dialog for Fatigue Alert addon.
Provides clean, tabbed configuration of fatigue detection ("Général" and "Paramètres avancés")
and Speed Focus parameters with distinct Red/Green card thresholds and automatic Light/Dark theme integration.
"""
from aqt.qt import (
    QAbstractSpinBox, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QPushButton, QSpinBox, QDoubleSpinBox,
    QCheckBox, QComboBox, QLineEdit, QFrame, QTabWidget,
    QScrollArea, QMessageBox, QWidget, QSizePolicy, QEvent,
    QKeySequence, QShortcut, Qt, QFont
)
from .config import (
    DEFAULTS,
    clear_hint_timing_overrides,
    count_hint_timing_overrides,
    get_config,
    get_hint_notetype_rule,
    save_config,
)
from .logger import log
from .i18n import tr


def is_dark_theme() -> bool:
    """Detect if Anki is in dark mode (Night Mode)."""
    try:
        from aqt import theme_manager
        return bool(theme_manager.night_mode)
    except Exception:
        try:
            from aqt.theme import theme_manager
            return bool(theme_manager.night_mode)
        except Exception:
            return False


def get_theme_colors(is_dark: bool) -> dict:
    """Return a clean, cohesive color palette for Light or Dark mode."""
    if is_dark:
        return {
            "bg": "#181825",
            "surface": "#1e1e2e",
            "surface_alt": "#232338",
            "border": "#313244",
            "border_input": "#45475a",
            "text": "#cdd6f4",
            "text_muted": "#9399b2",
            "text_subtle": "#7f849c",
            "text_disabled": "#585b70",
            "accent": "#89b4fa",
            "accent_hover": "#b4befe",
            "accent_text": "#11111b",
            "green_label": "#86efac",
            "red_label": "#fca5a5",
            "input_bg": "#181825",
            "input_text": "#ffffff",
            "btn_cancel_bg": "rgba(255, 255, 255, 0.06)",
            "btn_cancel_hover": "rgba(255, 255, 255, 0.12)",
            "btn_cancel_border": "rgba(255, 255, 255, 0.12)",
            "btn_cancel_text": "#a6adc8",
            "tooltip_bg": "#0f172a",
            "tooltip_text": "#f8fafc",
            "tooltip_border": "#334155",
        }
    return {
        "bg": "#f8fafc",
        "surface": "#ffffff",
        "surface_alt": "#f1f5f9",
        "border": "#e2e8f0",
        "border_input": "#cbd5e1",
        "text": "#0f172a",
        "text_muted": "#475569",
        "text_subtle": "#64748b",
        "text_disabled": "#94a3b8",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_text": "#ffffff",
        "green_label": "#15803d",
        "red_label": "#b91c1c",
        "input_bg": "#ffffff",
        "input_text": "#0f172a",
        "btn_cancel_bg": "#f1f5f9",
        "btn_cancel_hover": "#e2e8f0",
        "btn_cancel_border": "#cbd5e1",
        "btn_cancel_text": "#475569",
        "tooltip_bg": "#feffc4",
        "tooltip_text": "#000000",
        "tooltip_border": "#cbd5e1",
    }


def bind_ctrl_enter_save(dialog: QDialog, on_save, save_btn: QPushButton | None = None) -> list:
    """Bind Ctrl+Return and Ctrl+Enter to trigger `on_save` within `dialog`."""
    if save_btn is not None:
        save_btn.setToolTip(f"{save_btn.text()} (Ctrl+Enter)")
    shortcuts = []
    win_ctx = getattr(Qt.ShortcutContext, "WindowShortcut", None) or getattr(Qt, "WindowShortcut", None)
    for seq in ("Ctrl+Return", "Ctrl+Enter"):
        try:
            sc = QShortcut(QKeySequence(seq), dialog)
            if win_ctx is not None:
                sc.setContext(win_ctx)
            sc.activated.connect(on_save)
            shortcuts.append(sc)
        except Exception:
            pass
    dialog._ctrl_enter_shortcuts = shortcuts
    return shortcuts


def is_ctrl_enter_event(event) -> bool:
    """Return True if `event` corresponds to Ctrl+Return or Ctrl+Enter."""
    ctrl_mod = getattr(Qt.KeyboardModifier, "ControlModifier", None) or getattr(Qt, "ControlModifier", 0)
    key_ret = getattr(Qt.Key, "Key_Return", None) or getattr(Qt, "Key_Return", 0)
    key_ent = getattr(Qt.Key, "Key_Enter", None) or getattr(Qt, "Key_Enter", 0)
    try:
        return bool(event.modifiers() & ctrl_mod) and event.key() in (key_ret, key_ent)
    except Exception:
        return False


def commit_spinboxes(dialog: QDialog) -> None:
    """Commit any uncommitted text in QSpinBox/QDoubleSpinBox children before saving."""
    for sb in dialog.findChildren(QAbstractSpinBox):
        try:
            sb.interpretText()
        except Exception:
            pass


class FatigueSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FatigueSettingsDialog")
        self.setWindowTitle(tr("settings_window_title"))
        self.resize(880, 720)
        self.setMinimumSize(700, 540)
        self.setModal(True)

        cfg = get_config()

        # Root layout
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──
        header_widget = QFrame()
        header_widget.setObjectName("headerContainer")
        header_layout = QVBoxLayout(header_widget)
        header_layout.setContentsMargins(20, 14, 20, 12)
        header_layout.setSpacing(2)

        title = QLabel(tr("settings_header_title"))
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setObjectName("mainTitle")
        header_layout.addWidget(title)

        sub = QLabel(tr("settings_header_sub"))
        sub.setWordWrap(True)
        sub.setObjectName("mainSub")
        header_layout.addWidget(sub)

        root.addWidget(header_widget)

        # ── Tabs ──
        content_wrap = QWidget()
        content_wrap.setObjectName("contentWrap")
        content_layout = QVBoxLayout(content_wrap)
        content_layout.setContentsMargins(16, 12, 16, 12)
        content_layout.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("settingsTabs")
        self.tabs.addTab(self._wrap_tab_scroll(self._build_general_tab(cfg)), tr("settings_tab_general").replace("&", "&&"))
        self.tabs.addTab(self._wrap_tab_scroll(self._build_advanced_tab(cfg)), tr("settings_tab_advanced").replace("&", "&&"))
        content_layout.addWidget(self.tabs)

        root.addWidget(content_wrap, 1)

        # ── Footer ──
        footer = QFrame()
        footer.setObjectName("footerContainer")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(18, 10, 18, 12)
        footer_layout.setSpacing(10)

        btn_reset = QPushButton(tr("btn_reset"))
        btn_reset.setObjectName("btnReset")
        btn_reset.setToolTip(tr("btn_reset_tip"))
        btn_reset.clicked.connect(self._confirm_reset_defaults)
        footer_layout.addWidget(btn_reset)

        footer_layout.addStretch()

        btn_cancel = QPushButton(tr("btn_cancel"))
        btn_cancel.setObjectName("btnCancel")
        btn_cancel.clicked.connect(self.reject)
        footer_layout.addWidget(btn_cancel)

        btn_save = QPushButton(tr("btn_save"))
        btn_save.setObjectName("btnSave")
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save)
        footer_layout.addWidget(btn_save)

        root.addWidget(footer)

        # Apply initial state and theme
        self._last_dark = None
        self._updating_theme = False
        self._on_toggle_fatigue(self.chk_enabled.isChecked())
        self._on_toggle_sfm(self.chk_sfm_enabled.isChecked())
        bind_ctrl_enter_save(self, self._save, btn_save)
        self._apply_tooltip_duration(30000)
        self.update_theme()

    def _apply_tooltip_duration(self, duration_ms: int = 30000):
        """Keep setting explanation tooltips visible longer (30s) so users have time to read them."""
        for w in self.findChildren(QWidget):
            if w.toolTip():
                w.setToolTipDuration(duration_ms)

    # ------------------------------------------------------------------
    # Tab Builders
    # ------------------------------------------------------------------
    def _build_general_tab(self, cfg: dict) -> QWidget:
        tab = QWidget()
        tab.setObjectName("tabPage")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        unit_cards = tr("unit_cards")
        unit_min = tr("unit_min")
        unit_sec = tr("unit_seconds")
        disabled_txt = tr("sfm_action_none")

        # ── Card 1: Fatigue Enable + Frequency & Cooldown (single surface, divider-separated) ──
        self.card_fatigue_general = QFrame()
        self.card_fatigue_general.setObjectName("sectionCard")
        self.card_fatigue_general.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        fg_layout = QVBoxLayout(self.card_fatigue_general)
        fg_layout.setContentsMargins(14, 12, 14, 12)
        fg_layout.setSpacing(10)

        self.chk_enabled = QCheckBox(tr("settings_enable_checkbox"))
        self.chk_enabled.setChecked(cfg.get("enabled", True))
        self.chk_enabled.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        self.chk_enabled.toggled.connect(self._on_toggle_fatigue)
        fg_layout.addWidget(self.chk_enabled)

        divider = QFrame()
        divider.setObjectName("cardDivider")
        divider.setFrameShape(QFrame.Shape.HLine)
        fg_layout.addWidget(divider)

        cool_header = QVBoxLayout()
        cool_header.setSpacing(2)
        cool_title = QLabel(tr("settings_section_cooldown"))
        cool_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        cool_title.setObjectName("cardTitle")
        cool_header.addWidget(cool_title)
        cool_sub = QLabel(tr("settings_section_cooldown_sub"))
        cool_sub.setWordWrap(True)
        cool_sub.setObjectName("cardSub")
        cool_header.addWidget(cool_sub)
        fg_layout.addLayout(cool_header)

        cool_grid = QGridLayout()
        cool_grid.setHorizontalSpacing(18)
        cool_grid.setVerticalSpacing(5)
        cool_grid.setColumnStretch(0, 1)
        cool_grid.setColumnStretch(1, 1)
        cool_grid.setColumnStretch(2, 1)

        self.spin_cooldown_min = self._make_spin(
            1, 120, cfg.get("cooldown_minutes", 15), f" {unit_min}", tr("settings_tip_cooldown_min"), width=155
        )
        self.spin_cooldown_cards = self._make_spin(
            5, 200, cfg.get("cooldown_cards", 20), f" {unit_cards}", tr("settings_tip_cooldown_cards"), width=155
        )
        self.spin_pause_tolerance = self._make_spin(
            1, 30, cfg.get("pause_tolerance_minutes", 2), f" {unit_min}", tr("settings_tip_pause_tol"), width=155
        )

        cool_items = [
            (tr("settings_lbl_cooldown_min"), self.spin_cooldown_min),
            (tr("settings_lbl_cooldown_cards"), self.spin_cooldown_cards),
            (tr("settings_lbl_pause_tol"), self.spin_pause_tolerance),
        ]
        for col_idx, (lbl_text, spin_w) in enumerate(cool_items):
            lbl = QLabel(lbl_text)
            if spin_w.toolTip():
                lbl.setToolTip(spin_w.toolTip())
            cool_grid.addWidget(lbl, 0, col_idx, Qt.AlignmentFlag.AlignLeft)
            cool_grid.addWidget(spin_w, 1, col_idx, Qt.AlignmentFlag.AlignLeft)

        fg_layout.addLayout(cool_grid)
        layout.addWidget(self.card_fatigue_general)

        # ── Speed Focus Master Toggle + Full Menus ──
        sfm_section = QVBoxLayout()
        sfm_section.setSpacing(10)

        master_bar, master_row = self._create_master_bar()
        self.chk_sfm_enabled = QCheckBox(tr("sfm_lbl_enabled"))
        self.chk_sfm_enabled.setChecked(cfg.get("sfm_enabled", True))
        self.chk_sfm_enabled.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        self.chk_sfm_enabled.setToolTip(tr("sfm_tip_enabled"))
        self.chk_sfm_enabled.toggled.connect(self._on_toggle_sfm)
        master_row.addWidget(self.chk_sfm_enabled)
        master_row.addStretch()
        sfm_section.addWidget(master_bar)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)

        # Left Card: Speed Focus Timers & Red/Green columns
        self.card_sfm_timers, timers_body = self._create_card_box(
            tr("sfm_section_title"),
            tr("sfm_section_sub"),
        )
        self.chk_sfm_separate_red = QCheckBox(tr("sfm_lbl_separate_red"))
        self.chk_sfm_separate_red.setChecked(cfg.get("sfm_separate_red_thresholds", True))
        self.chk_sfm_separate_red.setToolTip(tr("sfm_tip_separate_red"))
        self.chk_sfm_separate_red.toggled.connect(self._on_toggle_sfm_separate_red)
        timers_body.addWidget(self.chk_sfm_separate_red)

        self.chk_sfm_hint_enabled = QCheckBox(tr("sfm_lbl_hint_enabled"))
        self.chk_sfm_hint_enabled.setChecked(cfg.get("sfm_hint_enabled", True))
        self.chk_sfm_hint_enabled.setToolTip(tr("sfm_tip_hint_enabled"))
        self.chk_sfm_hint_enabled.toggled.connect(self._on_toggle_sfm_hint)
        timers_body.addWidget(self.chk_sfm_hint_enabled)

        sfm_grid = QGridLayout()
        sfm_grid.setHorizontalSpacing(10)
        sfm_grid.setVerticalSpacing(7)
        sfm_grid.setColumnStretch(0, 1)

        self.lbl_sfm_green_col = QLabel(tr("settings_col_green_short"))
        self.lbl_sfm_green_col.setObjectName("colGreen")
        self.lbl_sfm_green_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sfm_grid.addWidget(self.lbl_sfm_green_col, 0, 1)

        self.lbl_sfm_red_col = QLabel(tr("settings_col_red_short"))
        self.lbl_sfm_red_col.setObjectName("colRed")
        self.lbl_sfm_red_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sfm_grid.addWidget(self.lbl_sfm_red_col, 0, 2)

        self.spin_alert_question = self._make_sec_spin(
            cfg.get("sfm_alert_question_sec", 0), unit_sec, disabled_txt, tr("sfm_tip_alert_question"), width=126
        )
        self.spin_red_alert_question = self._make_sec_spin(
            cfg.get("sfm_red_alert_question_sec", cfg.get("sfm_alert_question_sec", 0)),
            unit_sec, disabled_txt, tr("sfm_tip_alert_question"), width=126
        )
        sfm_grid.addWidget(self._make_tip_label(tr("sfm_lbl_alert_question"), tr("sfm_tip_alert_question")), 1, 0)
        sfm_grid.addWidget(self.spin_alert_question, 1, 1)
        sfm_grid.addWidget(self.spin_red_alert_question, 1, 2)

        self.spin_hint_sec = self._make_spin(
            0, 300, cfg.get("sfm_hint_sec", 10), f" {unit_sec}", tr("sfm_tip_hint_delay"), width=126
        )
        self.spin_hint_sec.setSpecialValueText(tr("sfm_hint_immediate"))
        self.spin_red_hint_sec = self._make_spin(
            0,
            300,
            cfg.get("sfm_red_hint_sec", cfg.get("sfm_hint_sec", 10)),
            f" {unit_sec}",
            tr("sfm_tip_hint_delay"),
            width=126,
        )
        self.spin_red_hint_sec.setSpecialValueText(tr("sfm_hint_immediate"))
        sfm_grid.addWidget(self._make_tip_label(tr("sfm_lbl_hint_delay"), tr("sfm_tip_hint_delay")), 2, 0)
        sfm_grid.addWidget(self.spin_hint_sec, 2, 1)
        sfm_grid.addWidget(self.spin_red_hint_sec, 2, 2)

        self.spin_auto_reveal = self._make_sec_spin(
            cfg.get("sfm_auto_reveal_sec", 25), unit_sec, disabled_txt, tr("sfm_tip_auto_reveal"), width=126
        )
        self.spin_red_auto_reveal = self._make_sec_spin(
            cfg.get("sfm_red_auto_reveal_sec", cfg.get("sfm_auto_reveal_sec", 25)),
            unit_sec, disabled_txt, tr("sfm_tip_auto_reveal"), width=126
        )
        sfm_grid.addWidget(self._make_tip_label(tr("sfm_lbl_auto_reveal"), tr("sfm_tip_auto_reveal")), 3, 0)
        sfm_grid.addWidget(self.spin_auto_reveal, 3, 1)
        sfm_grid.addWidget(self.spin_red_auto_reveal, 3, 2)

        self.spin_alert_answer = self._make_sec_spin(
            cfg.get("sfm_alert_answer_sec", 15), unit_sec, disabled_txt, tr("sfm_tip_alert_answer"), width=126
        )
        self.spin_red_alert_answer = self._make_sec_spin(
            cfg.get("sfm_red_alert_answer_sec", cfg.get("sfm_alert_answer_sec", 15)),
            unit_sec, disabled_txt, tr("sfm_tip_alert_answer"), width=126
        )
        sfm_grid.addWidget(self._make_tip_label(tr("sfm_lbl_alert_answer"), tr("sfm_tip_alert_answer")), 4, 0)
        sfm_grid.addWidget(self.spin_alert_answer, 4, 1)
        sfm_grid.addWidget(self.spin_red_alert_answer, 4, 2)

        self.spin_auto_action_delay = self._make_sec_spin(
            cfg.get("sfm_auto_action_sec", 0), unit_sec, disabled_txt, tr("sfm_tip_auto_action_delay"), width=126
        )
        self.spin_red_auto_action_delay = self._make_sec_spin(
            cfg.get("sfm_red_auto_action_sec", cfg.get("sfm_auto_action_sec", 0)),
            unit_sec, disabled_txt, tr("sfm_tip_auto_action_delay"), width=126
        )
        sfm_grid.addWidget(self._make_tip_label(tr("sfm_lbl_auto_action_delay"), tr("sfm_tip_auto_action_delay")), 5, 0)
        sfm_grid.addWidget(self.spin_auto_action_delay, 5, 1)
        sfm_grid.addWidget(self.spin_red_auto_action_delay, 5, 2)

        self.combo_auto_action = QComboBox()
        self.combo_auto_action.addItem(tr("sfm_action_none"), "none")
        self.combo_auto_action.addItem(tr("sfm_action_again"), "again")
        self.combo_auto_action.addItem(tr("sfm_action_good"), "good")
        self.combo_auto_action.addItem(tr("sfm_action_bury"), "bury")
        cur_action = str(cfg.get("sfm_auto_action", "again")).lower()
        for idx in range(self.combo_auto_action.count()):
            if self.combo_auto_action.itemData(idx) == cur_action:
                self.combo_auto_action.setCurrentIndex(idx)
                break
        self.combo_auto_action.setToolTip(tr("sfm_tip_auto_action"))
        self.combo_auto_action.setFixedWidth(262)
        self.combo_auto_action.currentIndexChanged.connect(self._update_sfm_action_state)
        sfm_grid.addWidget(self._make_tip_label(tr("sfm_lbl_auto_action"), tr("sfm_tip_auto_action")), 6, 0)
        sfm_grid.addWidget(self.combo_auto_action, 6, 1, 1, 2)

        self.chk_auto_skip = QCheckBox(tr("sfm_lbl_auto_skip"))
        self.chk_auto_skip.setChecked(cfg.get("sfm_auto_skip", False))
        self.chk_auto_skip.setToolTip(tr("sfm_tip_auto_skip"))
        sfm_grid.addWidget(self.chk_auto_skip, 7, 0, 1, 3)

        timers_body.addLayout(sfm_grid)

        self.lbl_sfm_timing_warn = QLabel(tr("sfm_timing_warn_hint_ge_reveal"))
        self.lbl_sfm_timing_warn.setObjectName("timingWarningLabel")
        self.lbl_sfm_timing_warn.setWordWrap(True)
        timers_body.addWidget(self.lbl_sfm_timing_warn)

        for sig in (
            self.chk_sfm_enabled.toggled,
            self.chk_sfm_hint_enabled.toggled,
            self.chk_sfm_separate_red.toggled,
            self.spin_hint_sec.valueChanged,
            self.spin_red_hint_sec.valueChanged,
            self.spin_auto_reveal.valueChanged,
            self.spin_red_auto_reveal.valueChanged,
        ):
            sig.connect(self._update_sfm_timing_warning)
        self._update_sfm_timing_warning()

        timers_body.addStretch()
        grid.addWidget(self.card_sfm_timers, 0, 0)

        # Right Card: Notifications & Controls
        self.card_sfm_opts, form_opts = self._create_card(
            tr("sfm_opts_title"),
            tr("sfm_opts_sub"),
        )
        self.chk_sfm_sound = QCheckBox(tr("sfm_lbl_sound"))
        self.chk_sfm_sound.setChecked(cfg.get("sfm_sound_enabled", True))
        self.chk_sfm_sound.setToolTip(tr("sfm_tip_sound"))
        form_opts.addRow(self.chk_sfm_sound)

        self.chk_sfm_visual = QCheckBox(tr("sfm_lbl_visual"))
        self.chk_sfm_visual.setChecked(cfg.get("sfm_visual_enabled", True))
        self.chk_sfm_visual.setToolTip(tr("sfm_tip_visual"))
        form_opts.addRow(self.chk_sfm_visual)

        self.chk_show_more_time = QCheckBox(tr("sfm_lbl_show_button"))
        self.chk_show_more_time.setChecked(cfg.get("sfm_show_more_time_button", True))
        self.chk_show_more_time.setToolTip(tr("sfm_tip_show_button"))
        form_opts.addRow(self.chk_show_more_time)

        self.edit_hotkey = QLineEdit()
        self.edit_hotkey.setMaxLength(16)
        self.edit_hotkey.setFixedWidth(84)
        self.edit_hotkey.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit_hotkey.setText(cfg.get("sfm_hotkey_more_time", "Alt+P"))
        self.edit_hotkey.setToolTip(tr("sfm_tip_hotkey"))
        self._add_form_row_with_tip(form_opts, tr("sfm_lbl_hotkey"), self.edit_hotkey)

        self.edit_hint_hotkey = QLineEdit()
        self.edit_hint_hotkey.setMaxLength(16)
        self.edit_hint_hotkey.setFixedWidth(72)
        self.edit_hint_hotkey.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit_hint_hotkey.setText(cfg.get("sfm_hotkey_show_hint", "c"))
        self.edit_hint_hotkey.setToolTip(tr("sfm_tip_hint_hotkey"))
        self._add_form_row_with_tip(form_opts, tr("sfm_lbl_hint_hotkey"), self.edit_hint_hotkey)

        self.chk_stop_on_typing = QCheckBox(tr("sfm_lbl_stop_typing"))
        self.chk_stop_on_typing.setChecked(cfg.get("sfm_stop_on_typing", True))
        self.chk_stop_on_typing.setToolTip(tr("sfm_tip_stop_typing"))
        form_opts.addRow(self.chk_stop_on_typing)

        self.chk_use_deck_conf = QCheckBox(tr("sfm_lbl_use_deck_conf"))
        self.chk_use_deck_conf.setChecked(cfg.get("sfm_use_deck_conf_overrides", True))
        self.chk_use_deck_conf.setToolTip(tr("sfm_tip_use_deck_conf"))
        form_opts.addRow(self.chk_use_deck_conf)

        grid.addWidget(self.card_sfm_opts, 0, 1)
        sfm_section.addLayout(grid)

        # Bottom Card: Per-card-type Hint Mode settings
        self.card_hint_notetypes, nt_body = self._create_card_box(
            tr("sfm_nt_section_title"),
            tr("sfm_nt_section_sub"),
        )

        nt_row = QHBoxLayout()
        nt_row.setSpacing(10)

        self.combo_hint_notetype = QComboBox()
        self.combo_hint_notetype.setObjectName("comboHintNotetype")
        self.combo_hint_notetype.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.combo_hint_notetype.currentIndexChanged.connect(lambda _idx: self._update_selected_notetype_summary())
        nt_row.addWidget(self.combo_hint_notetype, 1)

        self.btn_configure_notetype = QPushButton(tr("sfm_nt_btn_configure"))
        self.btn_configure_notetype.setObjectName("btnSecondary")
        self.btn_configure_notetype.setToolTip(tr("sfm_nt_btn_configure_tip"))
        self.btn_configure_notetype.clicked.connect(self._open_selected_notetype_dialog)
        nt_row.addWidget(self.btn_configure_notetype)

        nt_body.addLayout(nt_row)

        nt_meta_row = QHBoxLayout()
        nt_meta_row.setSpacing(10)

        self.lbl_notetype_rule_summary = QLabel("")
        self.lbl_notetype_rule_summary.setObjectName("cardSub")
        self.lbl_notetype_rule_summary.setWordWrap(True)
        nt_meta_row.addWidget(self.lbl_notetype_rule_summary, 1)

        self.btn_reset_all_notetype_timings = QPushButton(tr("sfm_nt_btn_reset_timings"))
        self.btn_reset_all_notetype_timings.setObjectName("btnReset")
        self.btn_reset_all_notetype_timings.setToolTip(tr("sfm_nt_btn_reset_timings_tip"))
        self.btn_reset_all_notetype_timings.clicked.connect(self._clear_all_notetype_timings)
        nt_meta_row.addWidget(self.btn_reset_all_notetype_timings)

        nt_body.addLayout(nt_meta_row)

        sfm_section.addWidget(self.card_hint_notetypes)

        self._initial_global_timings = {
            "sfm_alert_question_sec": self.spin_alert_question.value(),
            "sfm_hint_sec": self.spin_hint_sec.value(),
            "sfm_auto_reveal_sec": self.spin_auto_reveal.value(),
            "sfm_red_alert_question_sec": self.spin_red_alert_question.value(),
            "sfm_red_hint_sec": self.spin_red_hint_sec.value(),
            "sfm_red_auto_reveal_sec": self.spin_red_auto_reveal.value(),
        }
        self._populate_hint_notetypes(cfg)

        layout.addLayout(sfm_section)
        layout.addStretch()
        return tab

    def _build_advanced_tab(self, cfg: dict) -> QWidget:
        tab = QWidget()
        tab.setObjectName("tabPage")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        unit_cards = tr("unit_cards")

        # ── Top Card: Thresholds (Green vs Red) ──
        self.card_thresh, thresh_body = self._create_card_box(
            tr("settings_section_thresh"),
            tr("settings_section_thresh_sub"),
        )
        self.chk_separate_red = QCheckBox(tr("settings_lbl_separate_red"))
        self.chk_separate_red.setChecked(cfg.get("separate_red_thresholds", True))
        self.chk_separate_red.setToolTip(tr("settings_tip_separate_red"))
        self.chk_separate_red.toggled.connect(self._on_toggle_separate_red)
        thresh_body.addWidget(self.chk_separate_red)

        thresh_grid = QGridLayout()
        thresh_grid.setHorizontalSpacing(14)
        thresh_grid.setVerticalSpacing(8)
        thresh_grid.setColumnStretch(3, 1)

        self.lbl_thresh_green_col = QLabel(tr("settings_col_green"))
        self.lbl_thresh_green_col.setObjectName("colGreen")
        self.lbl_thresh_green_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thresh_grid.addWidget(self.lbl_thresh_green_col, 0, 1)

        self.lbl_thresh_red_col = QLabel(tr("settings_col_red"))
        self.lbl_thresh_red_col.setObjectName("colRed")
        self.lbl_thresh_red_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thresh_grid.addWidget(self.lbl_thresh_red_col, 0, 2)

        self.spin_time_ratio = self._make_time_ratio_spin(
            cfg.get("time_ratio_threshold", 1.8), tr("unit_x_baseline"), tr("settings_tip_time_ratio")
        )
        self.spin_red_time_ratio = self._make_time_ratio_spin(
            cfg.get("red_time_ratio_threshold", cfg.get("time_ratio_threshold", 2.0)),
            tr("unit_x_baseline"), tr("settings_tip_time_ratio")
        )
        thresh_grid.addWidget(self._make_tip_label(tr("settings_lbl_time_ratio"), tr("settings_tip_time_ratio")), 1, 0)
        thresh_grid.addWidget(self.spin_time_ratio, 1, 1)
        thresh_grid.addWidget(self.spin_red_time_ratio, 1, 2)

        self.spin_error_rate = self._make_error_rate_spin(
            cfg.get("error_rate_threshold", 0.60), tr("settings_tip_error_rate")
        )
        self.spin_red_error_rate = self._make_error_rate_spin(
            cfg.get("red_error_rate_threshold", cfg.get("error_rate_threshold", 0.75)),
            tr("settings_tip_error_rate")
        )
        thresh_grid.addWidget(self._make_tip_label(tr("settings_lbl_error_rate"), tr("settings_tip_error_rate")), 2, 0)
        thresh_grid.addWidget(self.spin_error_rate, 2, 1)
        thresh_grid.addWidget(self.spin_red_error_rate, 2, 2)

        thresh_body.addLayout(thresh_grid)
        layout.addWidget(self.card_thresh)

        # ── Bottom 2-column grid: Detection + Revlog ──
        bottom_grid = QGridLayout()
        bottom_grid.setHorizontalSpacing(12)
        bottom_grid.setVerticalSpacing(12)
        bottom_grid.setColumnStretch(0, 1)
        bottom_grid.setColumnStretch(1, 1)

        self.card_detect, form_detect = self._create_card(
            tr("settings_section_detect"),
            tr("settings_section_detect_sub"),
        )
        self.spin_window = self._make_spin(3, 20, cfg.get("window_size", 5), f" {unit_cards}", tr("settings_tip_window"))
        self._add_form_row_with_tip(form_detect, tr("settings_lbl_window"), self.spin_window)

        self.spin_baseline = self._make_spin(5, 50, cfg.get("baseline_cards", 10), f" {unit_cards}", tr("settings_tip_baseline"))
        self._add_form_row_with_tip(form_detect, tr("settings_lbl_baseline"), self.spin_baseline)

        self.spin_min_cards = self._make_spin(5, 100, cfg.get("min_cards_before_alert", 15), f" {unit_cards}", tr("settings_tip_min_cards"))
        self._add_form_row_with_tip(form_detect, tr("settings_lbl_min_cards"), self.spin_min_cards)
        bottom_grid.addWidget(self.card_detect, 0, 0)

        self.card_revlog, form_revlog = self._create_card(
            tr("settings_section_revlog"),
            tr("settings_section_revlog_sub"),
        )
        self.chk_use_revlog = QCheckBox(tr("settings_lbl_enable_revlog"))
        self.chk_use_revlog.setChecked(cfg.get("use_revlog_baseline", True))
        self.chk_use_revlog.toggled.connect(self._on_toggle_revlog)
        form_revlog.addRow(self.chk_use_revlog)

        self.spin_revlog_days = self._make_spin(1, 90, cfg.get("revlog_baseline_days", 14), f" {tr('unit_days')}", tr("settings_tip_revlog_days"))
        self._add_form_row_with_tip(form_revlog, tr("settings_lbl_revlog_days"), self.spin_revlog_days)
        bottom_grid.addWidget(self.card_revlog, 0, 1)

        layout.addLayout(bottom_grid)
        layout.addStretch()
        return tab

    # ------------------------------------------------------------------
    # Widget Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _wrap_tab_scroll(page: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setObjectName("tabScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        return scroll

    @staticmethod
    def _make_tip_label(text: str, tip: str = "") -> QLabel:
        lbl = QLabel(text)
        if tip:
            lbl.setToolTip(tip)
        return lbl

    @classmethod
    def _add_form_row_with_tip(cls, form: QFormLayout, label_text: str, field: QWidget):
        lbl = cls._make_tip_label(label_text, field.toolTip())
        form.addRow(lbl, field)

    def _create_master_bar(self) -> tuple[QFrame, QHBoxLayout]:
        bar = QFrame()
        bar.setObjectName("masterBar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(8)
        return bar, row

    def _create_card_box(self, title: str, subtitle: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("sectionCard")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header_col = QVBoxLayout()
        header_col.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        t_lbl.setObjectName("cardTitle")
        header_col.addWidget(t_lbl)

        if subtitle:
            s_lbl = QLabel(subtitle)
            s_lbl.setWordWrap(True)
            s_lbl.setObjectName("cardSub")
            header_col.addWidget(s_lbl)

        layout.addLayout(header_col)
        return card, layout

    def _create_card(self, title: str, subtitle: str) -> tuple[QFrame, QFormLayout]:
        card, layout = self._create_card_box(title, subtitle)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        form.setFormAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(8)
        form.setContentsMargins(0, 2, 0, 0)

        layout.addLayout(form)
        layout.addStretch()
        return card, form

    @staticmethod
    def _make_spin(min_val: int, max_val: int, val: int, suffix: str, tip: str, width: int = 145) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(min_val, max_val)
        spin.setValue(val)
        spin.setSuffix(suffix)
        spin.setToolTip(tip)
        spin.setFixedWidth(width)
        return spin

    @staticmethod
    def _make_sec_spin(val: int, unit_sec: str, disabled_txt: str, tip: str, width: int = 145) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(0, 300)
        spin.setValue(val)
        spin.setSpecialValueText(disabled_txt)
        spin.setSuffix(f" {unit_sec}")
        spin.setToolTip(tip)
        spin.setFixedWidth(width)
        return spin

    @staticmethod
    def _make_time_ratio_spin(val: float, unit_suffix: str, tip: str, width: int = 168) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(1.2, 5.0)
        spin.setSingleStep(0.1)
        spin.setDecimals(1)
        spin.setValue(val)
        spin.setSuffix(f" {unit_suffix}")
        spin.setToolTip(tip)
        spin.setFixedWidth(width)
        return spin

    def _make_error_rate_spin(self, val: float, tip: str, width: int = 168) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0.1, 1.0)
        spin.setSingleStep(0.05)
        spin.setDecimals(2)
        spin.setValue(val)
        spin.setToolTip(tip)
        spin.setFixedWidth(width)
        spin.valueChanged.connect(lambda v, s=spin: self._update_error_suffix(s, v))
        self._update_error_suffix(spin, spin.value())
        return spin

    # ------------------------------------------------------------------
    # State Toggles & Formatting
    # ------------------------------------------------------------------
    @staticmethod
    def _update_error_suffix(spin: QDoubleSpinBox, val: float):
        pct = int(round(val * 100))
        spin.setSuffix(f"  ({pct}%)")

    def _on_toggle_fatigue(self, checked: bool):
        for w in (
            self.spin_cooldown_min,
            self.spin_cooldown_cards,
            self.spin_pause_tolerance,
            self.spin_window,
            self.spin_baseline,
            self.spin_min_cards,
            self.chk_separate_red,
            self.lbl_thresh_green_col,
            self.spin_time_ratio,
            self.spin_error_rate,
            self.chk_use_revlog,
        ):
            w.setEnabled(checked)
        self._on_toggle_separate_red(self.chk_separate_red.isChecked())
        self.spin_revlog_days.setEnabled(checked and self.chk_use_revlog.isChecked())

    def _on_toggle_separate_red(self, checked: bool):
        fatigue_on = self.chk_enabled.isChecked()
        red_on = fatigue_on and checked
        self.lbl_thresh_green_col.setText(tr("settings_col_green") if checked else tr("settings_col_all"))
        self.lbl_thresh_red_col.setEnabled(red_on)
        self.spin_red_time_ratio.setEnabled(red_on)
        self.spin_red_error_rate.setEnabled(red_on)

    def _on_toggle_revlog(self, checked: bool):
        self.spin_revlog_days.setEnabled(checked and self.chk_enabled.isChecked())

    def _on_toggle_sfm(self, checked: bool):
        for w in (
            self.chk_sfm_separate_red,
            self.chk_sfm_hint_enabled,
            self.lbl_sfm_green_col,
            self.chk_sfm_sound,
            self.chk_sfm_visual,
            self.spin_alert_question,
            self.spin_hint_sec,
            self.spin_auto_reveal,
            self.spin_alert_answer,
            self.combo_auto_action,
            self.chk_show_more_time,
            self.edit_hotkey,
            self.chk_stop_on_typing,
            self.chk_use_deck_conf,
        ):
            w.setEnabled(checked)
        self._on_toggle_sfm_separate_red(self.chk_sfm_separate_red.isChecked())

    def _on_toggle_sfm_hint(self, _checked: bool = False):
        self._update_sfm_hint_state()

    def _update_sfm_hint_state(self):
        sfm_on = self.chk_sfm_enabled.isChecked()
        sep_red = self.chk_sfm_separate_red.isChecked()
        hint_on = self.chk_sfm_hint_enabled.isChecked()
        self.spin_hint_sec.setEnabled(sfm_on and hint_on)
        self.spin_red_hint_sec.setEnabled(sfm_on and sep_red and hint_on)

    def _on_toggle_sfm_separate_red(self, checked: bool):
        sfm_on = self.chk_sfm_enabled.isChecked()
        red_on = sfm_on and checked
        self.lbl_sfm_green_col.setText(tr("settings_col_green_short") if checked else tr("settings_col_all"))
        self.lbl_sfm_red_col.setEnabled(red_on)
        self.spin_red_alert_question.setEnabled(red_on)
        self.spin_red_auto_reveal.setEnabled(red_on)
        self.spin_red_alert_answer.setEnabled(red_on)
        self._update_sfm_hint_state()
        self._update_sfm_action_state()

    def _update_sfm_timing_warning(self, *_args):
        if not hasattr(self, "lbl_sfm_timing_warn"):
            return
        if not (self.chk_sfm_enabled.isChecked() and self.chk_sfm_hint_enabled.isChecked()):
            self.lbl_sfm_timing_warn.setVisible(False)
            return
        green_warn = (
            self.spin_auto_reveal.value() > 0
            and self.spin_hint_sec.value() >= self.spin_auto_reveal.value()
        )
        red_warn = (
            self.chk_sfm_separate_red.isChecked()
            and self.spin_red_auto_reveal.value() > 0
            and self.spin_red_hint_sec.value() >= self.spin_red_auto_reveal.value()
        )
        self.lbl_sfm_timing_warn.setVisible(green_warn or red_warn)

    def _update_sfm_action_state(self):
        sfm_on = self.chk_sfm_enabled.isChecked()
        sep_red = self.chk_sfm_separate_red.isChecked()
        has_action = self.combo_auto_action.currentData() != "none"
        self.spin_auto_action_delay.setEnabled(sfm_on and has_action)
        self.spin_red_auto_action_delay.setEnabled(sfm_on and sep_red and has_action)
        self.chk_auto_skip.setEnabled(sfm_on and has_action)

    # ------------------------------------------------------------------
    # Per-card-type Hint Mode management
    # ------------------------------------------------------------------
    def _populate_hint_notetypes(self, cfg: dict | None = None):
        from .speed_focus import (
            get_card_notetype_metadata,
            get_card_template_name,
            list_available_card_templates,
        )
        from .config import _canonical_notetype_name

        source_cfg = cfg if cfg is not None else get_config()
        entries = list_available_card_templates(source_cfg)

        active_key = None
        try:
            from aqt import mw
            if mw and getattr(mw, "state", None) == "review":
                reviewer = getattr(mw, "reviewer", None)
                card = getattr(reviewer, "card", None) if reviewer else None
                if card is not None:
                    act_nt, _, _ = get_card_notetype_metadata(card)
                    act_tmpl = get_card_template_name(card)
                    if act_nt:
                        active_key = (_canonical_notetype_name(act_nt), act_tmpl)
        except Exception:
            pass

        self.combo_hint_notetype.blockSignals(True)
        self.combo_hint_notetype.clear()
        select_idx = 0
        for idx, entry in enumerate(entries):
            nt_name = entry["notetype"]
            tmpl_name = entry["template"]
            label = f"{nt_name} — {tmpl_name}" if tmpl_name else nt_name
            self.combo_hint_notetype.addItem(label, entry)
            if active_key and (_canonical_notetype_name(nt_name), tmpl_name) == active_key:
                select_idx = idx

        has_entries = len(entries) > 0
        if not has_entries:
            self.combo_hint_notetype.addItem(tr("sfm_nt_none_available"), None)
        else:
            self.combo_hint_notetype.setCurrentIndex(select_idx)
        self.combo_hint_notetype.setEnabled(has_entries)
        self.btn_configure_notetype.setEnabled(has_entries)
        self.combo_hint_notetype.blockSignals(False)

        self._update_selected_notetype_summary(source_cfg)

    def _update_selected_notetype_summary(self, cfg: dict | None = None):
        source_cfg = cfg if cfg is not None else get_config()
        override_count = count_hint_timing_overrides(source_cfg)
        self.btn_reset_all_notetype_timings.setVisible(override_count > 0)

        entry = self.combo_hint_notetype.currentData()
        if not isinstance(entry, dict):
            self.lbl_notetype_rule_summary.setText("")
            return

        rule = get_hint_notetype_rule(
            entry["notetype"],
            cfg=source_cfg,
            template_name=entry.get("template", ""),
            front_fields=entry.get("front_fields") or None,
        )
        parts = []
        if rule.get("hint_enabled") is False:
            parts.append(tr("sfm_nt_summary_disabled"))

        timing_bits = []
        unit_s = tr("unit_seconds")
        if rule.get("alert_question_sec") is not None:
            timing_bits.append(f"{tr('sfm_lbl_alert_question').rstrip(' :')} {rule['alert_question_sec']} {unit_s}")
        if rule.get("hint_sec") is not None:
            h_txt = tr("sfm_hint_immediate") if rule["hint_sec"] == 0 else f"{rule['hint_sec']} {unit_s}"
            timing_bits.append(f"{tr('sfm_label_hint')} {h_txt}")
        if rule.get("auto_reveal_sec") is not None:
            timing_bits.append(f"{tr('sfm_label_reveal')} {rule['auto_reveal_sec']} {unit_s}")

        if timing_bits:
            parts.append(tr("sfm_nt_summary_custom", details=", ".join(timing_bits)))
        else:
            parts.append(tr("sfm_nt_summary_global"))

        if override_count > 0:
            parts.append(tr("sfm_nt_summary_overrides_count", count=override_count))

        self.lbl_notetype_rule_summary.setText("  ·  ".join(parts))

    def _open_selected_notetype_dialog(self):
        entry = self.combo_hint_notetype.currentData()
        if not isinstance(entry, dict):
            return

        from .config import _canonical_notetype_name
        from .hint_config_dialog import HintConfigDialog
        from .speed_focus import get_card_notetype_metadata, get_card_template_name

        reviewer = None
        card = None
        try:
            from aqt import mw
            if mw and getattr(mw, "state", None) == "review":
                rev = getattr(mw, "reviewer", None)
                rev_card = getattr(rev, "card", None) if rev else None
                if rev_card is not None:
                    rev_nt, _, _ = get_card_notetype_metadata(rev_card)
                    rev_tmpl = get_card_template_name(rev_card)
                    if (
                        _canonical_notetype_name(rev_nt) == _canonical_notetype_name(entry["notetype"])
                        and rev_tmpl == entry.get("template", "")
                    ):
                        reviewer = rev
                        card = rev_card
        except Exception:
            pass

        dlg = HintConfigDialog(
            self,
            reviewer,
            entry["notetype"],
            entry.get("field_names", []),
            entry.get("front_fields", []),
            card=card,
            template_name=entry.get("template", ""),
        )
        if dlg.exec():
            self._update_selected_notetype_summary(get_config())

    def _clear_all_notetype_timings(self):
        cfg = get_config()
        cleared = clear_hint_timing_overrides(cfg)
        if cleared > 0:
            save_config(cfg)
            log(f"Settings: cleared per-card-type timing overrides on {cleared} rule(s).")
        self._update_selected_notetype_summary(cfg)

    # ------------------------------------------------------------------
    # Theme & Stylesheet
    # ------------------------------------------------------------------
    def changeEvent(self, event):
        if event.type() == QEvent.Type.PaletteChange and not self._updating_theme:
            if is_dark_theme() != self._last_dark:
                self.update_theme()
        super().changeEvent(event)

    def update_theme(self):
        if self._updating_theme:
            return
        self._updating_theme = True
        try:
            dark = is_dark_theme()
            self._last_dark = dark
            c = get_theme_colors(dark)
            warn_color = "#fbbf24" if dark else "#d97706"
            self.setStyleSheet(f"""
            QDialog#FatigueSettingsDialog {{
                background-color: {c['bg']};
            }}
            QFrame#headerContainer {{
                background-color: {c['surface']};
                border-bottom: 1px solid {c['border']};
            }}
            QDialog#FatigueSettingsDialog QLabel {{
                color: {c['text']};
                font-size: 12px;
            }}
            QDialog#FatigueSettingsDialog QLabel#mainTitle {{
                color: {c['text']};
                font-size: 15px;
            }}
            QDialog#FatigueSettingsDialog QLabel#mainSub {{
                color: {c['text_muted']};
                font-size: 12px;
            }}
            QWidget#contentWrap, QWidget#tabPage,
            QScrollArea#tabScroll, QScrollArea#tabScroll > QWidget > QWidget {{
                background-color: {c['bg']};
                border: none;
            }}
            QTabWidget#settingsTabs::pane {{
                border: 1px solid {c['border']};
                border-radius: 8px;
                background-color: {c['bg']};
                top: -1px;
            }}
            QTabBar::tab {{
                background-color: {c['surface_alt']};
                color: {c['text_muted']};
                border: 1px solid {c['border']};
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                padding: 8px 18px;
                margin-right: 4px;
                font-weight: 600;
                font-size: 12px;
            }}
            QTabBar::tab:selected {{
                background-color: {c['surface']};
                color: {c['accent']};
                border-bottom: 2px solid {c['accent']};
            }}
            QTabBar::tab:hover:!selected {{
                color: {c['text']};
            }}
            QFrame#masterBar, QFrame#sectionCard {{
                background-color: {c['surface']};
                border: 1px solid {c['border']};
                border-radius: 8px;
            }}
            QFrame#cardDivider {{
                background-color: {c['border']};
                max-height: 1px;
                border: none;
            }}
            QDialog#FatigueSettingsDialog QLabel#cardTitle {{
                color: {c['text']};
                font-size: 13px;
            }}
            QDialog#FatigueSettingsDialog QLabel#timingWarningLabel {{
                color: {warn_color};
                font-size: 11px;
            }}
            QDialog#FatigueSettingsDialog QLabel#cardSub {{
                color: {c['text_subtle']};
                font-size: 11px;
            }}
            QDialog#FatigueSettingsDialog QLabel#colGreen {{
                color: {c['green_label']};
                font-weight: 600;
                font-size: 11px;
            }}
            QDialog#FatigueSettingsDialog QLabel#colRed {{
                color: {c['red_label']};
                font-weight: 600;
                font-size: 11px;
            }}
            QDialog#FatigueSettingsDialog QLabel#colGreen:disabled,
            QDialog#FatigueSettingsDialog QLabel#colRed:disabled {{
                color: {c['text_disabled']};
            }}
            QToolTip, CustomLabel, QLabel[customTooltip="true"] {{
                background-color: {c['tooltip_bg']};
                color: {c['tooltip_text']};
                border: 1px solid {c['tooltip_border']};
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
            }}
            QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {{
                background-color: {c['input_bg']};
                border: 1px solid {c['border_input']};
                border-radius: 6px;
                color: {c['input_text']};
                padding: 4px 8px;
                font-weight: 600;
                font-size: 12px;
                min-height: 22px;
            }}
            QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus {{
                border: 1px solid {c['accent']};
            }}
            QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled, QLineEdit:disabled {{
                background-color: {c['surface_alt']};
                color: {c['text_disabled']};
                border-color: {c['border']};
            }}
            QCheckBox {{
                color: {c['text']};
                spacing: 8px;
                font-size: 12px;
            }}
            QCheckBox:disabled {{
                color: {c['text_disabled']};
            }}
            QFrame#footerContainer {{
                background-color: {c['surface']};
                border-top: 1px solid {c['border']};
            }}
            QPushButton#btnSave {{
                background-color: {c['accent']};
                color: {c['accent_text']};
                font-weight: bold;
                border-radius: 6px;
                padding: 7px 18px;
                border: none;
                font-size: 12px;
            }}
            QPushButton#btnSave:hover {{
                background-color: {c['accent_hover']};
            }}
            QPushButton#btnCancel, QPushButton#btnSecondary {{
                background-color: {c['btn_cancel_bg']};
                color: {c['btn_cancel_text']};
                border: 1px solid {c['btn_cancel_border']};
                border-radius: 6px;
                padding: 6px 14px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#btnCancel:hover, QPushButton#btnSecondary:hover {{
                background-color: {c['btn_cancel_hover']};
                color: {c['text']};
            }}
            QPushButton#btnSecondary:disabled {{
                color: {c['text_disabled']};
                border-color: {c['border']};
            }}
            QPushButton#btnReset {{
                background-color: transparent;
                color: {c['text_subtle']};
                border: 1px solid {c['border']};
                border-radius: 6px;
                padding: 7px 14px;
                font-size: 12px;
            }}
            QPushButton#btnReset:hover {{
                background-color: {c['surface_alt']};
                color: {c['text']};
            }}
        """)
        finally:
            self._updating_theme = False

    def keyPressEvent(self, event):
        if is_ctrl_enter_event(event):
            event.accept()
            self._save()
            return
        super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Save & Reset
    # ------------------------------------------------------------------
    def _save(self):
        commit_spinboxes(self)
        cfg = get_config()
        cfg["enabled"] = self.chk_enabled.isChecked()
        cfg["window_size"] = self.spin_window.value()
        cfg["baseline_cards"] = self.spin_baseline.value()
        cfg["min_cards_before_alert"] = self.spin_min_cards.value()
        cfg["separate_red_thresholds"] = self.chk_separate_red.isChecked()
        cfg["time_ratio_threshold"] = round(self.spin_time_ratio.value(), 1)
        cfg["error_rate_threshold"] = round(self.spin_error_rate.value(), 2)
        cfg["red_time_ratio_threshold"] = round(self.spin_red_time_ratio.value(), 1)
        cfg["red_error_rate_threshold"] = round(self.spin_red_error_rate.value(), 2)
        cfg["cooldown_minutes"] = self.spin_cooldown_min.value()
        cfg["cooldown_cards"] = self.spin_cooldown_cards.value()
        cfg["pause_tolerance_minutes"] = self.spin_pause_tolerance.value()
        cfg["use_revlog_baseline"] = self.chk_use_revlog.isChecked()
        cfg["revlog_baseline_days"] = self.spin_revlog_days.value()

        # Speed Focus Mode
        cfg["sfm_enabled"] = self.chk_sfm_enabled.isChecked()
        cfg["sfm_sound_enabled"] = self.chk_sfm_sound.isChecked()
        cfg["sfm_visual_enabled"] = self.chk_sfm_visual.isChecked()
        cfg["sfm_separate_red_thresholds"] = self.chk_sfm_separate_red.isChecked()
        cfg["sfm_hint_enabled"] = self.chk_sfm_hint_enabled.isChecked()
        cfg["sfm_alert_question_sec"] = self.spin_alert_question.value()
        cfg["sfm_hint_sec"] = self.spin_hint_sec.value()
        cfg["sfm_auto_reveal_sec"] = self.spin_auto_reveal.value()
        cfg["sfm_alert_answer_sec"] = self.spin_alert_answer.value()
        cfg["sfm_auto_action_sec"] = self.spin_auto_action_delay.value()
        cfg["sfm_red_alert_question_sec"] = self.spin_red_alert_question.value()
        cfg["sfm_red_hint_sec"] = self.spin_red_hint_sec.value()
        cfg["sfm_red_auto_reveal_sec"] = self.spin_red_auto_reveal.value()
        cfg["sfm_red_alert_answer_sec"] = self.spin_red_alert_answer.value()
        cfg["sfm_red_auto_action_sec"] = self.spin_red_auto_action_delay.value()
        cfg.pop("sfm_auto_reveal_hint_mode", None)
        cfg.pop("sfm_hint_auto_flip_sec", None)
        cfg.pop("sfm_red_hint_auto_flip_sec", None)
        cfg["sfm_auto_action"] = str(self.combo_auto_action.currentData() or "again").lower()
        cfg["sfm_auto_skip"] = self.chk_auto_skip.isChecked()
        cfg["sfm_show_more_time_button"] = self.chk_show_more_time.isChecked()
        raw_hk = self.edit_hotkey.text().strip()
        cfg["sfm_hotkey_more_time"] = (raw_hk.lower() if len(raw_hk) == 1 else raw_hk) or "Alt+P"
        raw_hint_hk = self.edit_hint_hotkey.text().strip()
        cfg["sfm_hotkey_show_hint"] = (raw_hint_hk.lower() if len(raw_hint_hk) == 1 else raw_hint_hk) or "c"
        cfg["sfm_stop_on_typing"] = self.chk_stop_on_typing.isChecked()
        cfg["sfm_use_deck_conf_overrides"] = self.chk_use_deck_conf.isChecked()

        # Propagate global timing changes made in the central menu by clearing
        # matching per-card-type overrides so the new global values take effect immediately.
        global_to_rule = (
            ("sfm_alert_question_sec", "alert_question_sec"),
            ("sfm_hint_sec", "hint_sec"),
            ("sfm_auto_reveal_sec", "auto_reveal_sec"),
            ("sfm_red_alert_question_sec", "red_alert_question_sec"),
            ("sfm_red_hint_sec", "red_hint_sec"),
            ("sfm_red_auto_reveal_sec", "red_auto_reveal_sec"),
        )
        changed_rule_keys = [
            rule_key
            for global_key, rule_key in global_to_rule
            if cfg[global_key] != self._initial_global_timings.get(global_key)
        ]
        if changed_rule_keys:
            clear_hint_timing_overrides(cfg, keys=changed_rule_keys)

        save_config(cfg)
        log("Settings: saved by user.")
        self.accept()

    def _confirm_reset_defaults(self):
        reply = QMessageBox.question(
            self,
            tr("btn_reset_confirm_title"),
            tr("btn_reset_confirm_msg"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._reset_defaults()

    def _reset_defaults(self):
        self.chk_enabled.setChecked(DEFAULTS.get("enabled", True))
        self.spin_window.setValue(DEFAULTS["window_size"])
        self.spin_baseline.setValue(DEFAULTS["baseline_cards"])
        self.spin_min_cards.setValue(DEFAULTS["min_cards_before_alert"])
        self.chk_separate_red.setChecked(DEFAULTS.get("separate_red_thresholds", True))
        self.spin_time_ratio.setValue(DEFAULTS["time_ratio_threshold"])
        self.spin_error_rate.setValue(DEFAULTS["error_rate_threshold"])
        self.spin_red_time_ratio.setValue(DEFAULTS.get("red_time_ratio_threshold", 2.0))
        self.spin_red_error_rate.setValue(DEFAULTS.get("red_error_rate_threshold", 0.75))
        self.spin_cooldown_min.setValue(DEFAULTS["cooldown_minutes"])
        self.spin_cooldown_cards.setValue(DEFAULTS["cooldown_cards"])
        self.spin_pause_tolerance.setValue(DEFAULTS["pause_tolerance_minutes"])
        self.chk_use_revlog.setChecked(DEFAULTS["use_revlog_baseline"])
        self.spin_revlog_days.setValue(DEFAULTS["revlog_baseline_days"])

        # Speed Focus Mode
        self.chk_sfm_enabled.setChecked(DEFAULTS.get("sfm_enabled", True))
        self.chk_sfm_sound.setChecked(DEFAULTS.get("sfm_sound_enabled", True))
        self.chk_sfm_visual.setChecked(DEFAULTS.get("sfm_visual_enabled", True))
        self.chk_sfm_separate_red.setChecked(DEFAULTS.get("sfm_separate_red_thresholds", True))
        self.chk_sfm_hint_enabled.setChecked(DEFAULTS.get("sfm_hint_enabled", True))
        self.spin_alert_question.setValue(DEFAULTS.get("sfm_alert_question_sec", 0))
        self.spin_hint_sec.setValue(DEFAULTS.get("sfm_hint_sec", 10))
        self.spin_auto_reveal.setValue(DEFAULTS.get("sfm_auto_reveal_sec", 25))
        self.spin_alert_answer.setValue(DEFAULTS.get("sfm_alert_answer_sec", 15))
        self.spin_auto_action_delay.setValue(DEFAULTS.get("sfm_auto_action_sec", 0))
        self.spin_red_alert_question.setValue(DEFAULTS.get("sfm_red_alert_question_sec", 0))
        self.spin_red_hint_sec.setValue(DEFAULTS.get("sfm_red_hint_sec", 10))
        self.spin_red_auto_reveal.setValue(DEFAULTS.get("sfm_red_auto_reveal_sec", 25))
        self.spin_red_alert_answer.setValue(DEFAULTS.get("sfm_red_alert_answer_sec", 15))
        self.spin_red_auto_action_delay.setValue(DEFAULTS.get("sfm_red_auto_action_sec", 0))
        def_action = str(DEFAULTS.get("sfm_auto_action", "again")).lower()
        for idx in range(self.combo_auto_action.count()):
            if self.combo_auto_action.itemData(idx) == def_action:
                self.combo_auto_action.setCurrentIndex(idx)
                break
        self.chk_auto_skip.setChecked(DEFAULTS.get("sfm_auto_skip", False))
        self.chk_show_more_time.setChecked(DEFAULTS.get("sfm_show_more_time_button", True))
        self.edit_hotkey.setText(DEFAULTS.get("sfm_hotkey_more_time", "Alt+P"))
        self.edit_hint_hotkey.setText(DEFAULTS.get("sfm_hotkey_show_hint", "c"))
        self.chk_stop_on_typing.setChecked(DEFAULTS.get("sfm_stop_on_typing", True))
        self.chk_use_deck_conf.setChecked(DEFAULTS.get("sfm_use_deck_conf_overrides", True))

        self._on_toggle_fatigue(self.chk_enabled.isChecked())
        self._on_toggle_sfm(self.chk_sfm_enabled.isChecked())
