"""
Per-notetype Hint Mode configuration dialog for Alerte Fatigue.
Allows configuring visible/redacted/hidden fields, first-letter hint, banner visibility,
and activation / auto-flip timing rules for the active card mode.
"""
from aqt.qt import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QEvent,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QFont,
    Qt,
)
from .config import (
    get_config,
    get_hint_notetype_rule,
    save_config,
    update_hint_notetype_rule,
)
from .i18n import tr
from .settings_dialog import (
    bind_ctrl_enter_save,
    commit_spinboxes,
    get_theme_colors,
    is_ctrl_enter_event,
    is_dark_theme,
)
from .speed_focus import (
    _notify_menu_sync,
    _resolve_effective_field_mode,
    clear_reviewer_visual,
    get_card_template_name,
    get_sfm_config_for_card,
    is_hint_active,
    rearm_reveal_after_hint_if_active,
    refresh_redacted_hint,
    set_question_timeouts,
)


class HintConfigDialog(QDialog):
    """Modal dialog to configure Hint Mode per card template ('style de carte') and timing rules."""

    def __init__(
        self,
        parent,
        reviewer,
        notetype_name: str,
        field_names: list[str],
        front_fields: list[str],
        card=None,
        template_name: str = "",
    ):
        super().__init__(parent)
        self.setObjectName("HintConfigDialog")
        self.reviewer = reviewer
        self.notetype_name = notetype_name
        self.template_name = str(template_name or (get_card_template_name(card) if card is not None else "") or "")
        self.field_names = list(field_names or [])
        self.front_fields = list(front_fields or [])
        self.card = card

        display_name = (
            f"{notetype_name} — {self.template_name}"
            if (notetype_name and self.template_name)
            else (notetype_name or "Anki")
        )
        self.setWindowTitle(tr("sfm_hint_dlg_title", name=display_name))
        self.setMinimumWidth(520)
        self.setModal(True)

        rule = get_hint_notetype_rule(
            notetype_name,
            template_name=self.template_name,
            front_fields=self.front_fields,
        )
        if not self.field_names and isinstance(rule.get("fields"), dict):
            self.field_names = list(rule["fields"].keys())

        cfg = get_config()
        params = dict(get_sfm_config_for_card(card))
        self.separate_red = bool(cfg.get("sfm_separate_red_thresholds", True))
        self.use_red = params.get("card_mode") == "red"
        self._global_hint_enabled = bool(cfg.get("sfm_hint_enabled", True))
        self._rule = rule

        # When opened from central settings (card=None), merge the selected rule's overrides
        if card is None:
            for k in ("alert_question_sec", "hint_sec", "auto_reveal_sec"):
                if rule.get(k) is not None:
                    params[k] = int(rule[k])

        if rule.get("hint_enabled") is not None:
            card_hint_enabled = bool(rule["hint_enabled"])
        else:
            card_hint_enabled = bool(params.get("hint_enabled", True)) if self._global_hint_enabled else True

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header
        header = QFrame()
        header.setObjectName("headerContainer")
        h_lay = QVBoxLayout(header)
        h_lay.setContentsMargins(18, 12, 18, 10)
        h_lay.setSpacing(2)

        title = QLabel(tr("sfm_ctx_menu_title"))
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setObjectName("mainTitle")
        h_lay.addWidget(title)

        sub_text = (
            tr("sfm_ctx_cardtemplate_header", notetype=notetype_name, template=self.template_name)
            if self.template_name
            else tr("sfm_ctx_notetype_header", name=notetype_name)
        )
        sub = QLabel(sub_text)
        sub.setObjectName("mainSub")
        h_lay.addWidget(sub)
        root.addWidget(header)

        # Body
        body_wrap = QWidget()
        body_wrap.setObjectName("contentWrap")
        body = QVBoxLayout(body_wrap)
        body.setContentsMargins(16, 12, 16, 12)
        body.setSpacing(10)

        # Section 1: Fields
        fields_card = QFrame()
        fields_card.setObjectName("sectionCard")
        fc_lay = QVBoxLayout(fields_card)
        fc_lay.setContentsMargins(12, 10, 12, 10)
        fc_lay.setSpacing(6)

        f_title = QLabel(tr("sfm_hint_dlg_fields_title"))
        f_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        f_title.setObjectName("cardTitle")
        fc_lay.addWidget(f_title)

        grid_host = QWidget()
        grid_host.setObjectName("fieldsGridHost")
        grid = QGridLayout(grid_host)
        grid.setContentsMargins(0, 4, 16 if len(self.field_names) > 6 else 0, 4)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(0, 1)

        col_headers = (
            (1, tr("sfm_ctx_field_visible")),
            (2, tr("sfm_ctx_field_redacted")),
            (3, tr("sfm_ctx_field_hidden")),
        )
        for col, htxt in col_headers:
            hl = QLabel(htxt)
            hl.setObjectName("colHeader")
            hl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(hl, 0, col)

        self.field_groups: dict[str, QButtonGroup] = {}
        for row_idx, fname in enumerate(self.field_names, start=1):
            label_text = f"{fname} [{tr('sfm_ctx_field_on_front')}]" if fname in self.front_fields else fname
            lbl = QLabel(label_text)
            grid.addWidget(lbl, row_idx, 0)

            grp = QButtonGroup(self)
            eff = _resolve_effective_field_mode(fname, rule, self.front_fields)
            for col_idx, mode_key in ((1, "visible"), (2, "redacted"), (3, "hidden")):
                rb = QRadioButton()
                rb.setProperty("modeKey", mode_key)
                rb.setChecked(eff == mode_key)
                grp.addButton(rb)
                grid.addWidget(rb, row_idx, col_idx, Qt.AlignmentFlag.AlignCenter)
            self.field_groups[fname] = grp

        if len(self.field_names) > 6:
            scroll = QScrollArea()
            scroll.setObjectName("fieldsScroll")
            scroll.setWidgetResizable(True)
            scroll.setWidget(grid_host)
            scroll.setMinimumHeight(220)
            scroll.setMaximumHeight(300)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            fc_lay.addWidget(scroll)
        else:
            fc_lay.addWidget(grid_host)

        body.addWidget(fields_card)

        # Section 2: Display options
        opts_card = QFrame()
        opts_card.setObjectName("sectionCard")
        oc_lay = QVBoxLayout(opts_card)
        oc_lay.setContentsMargins(12, 10, 12, 10)
        oc_lay.setSpacing(6)

        o_title = QLabel(tr("sfm_hint_dlg_display_title"))
        o_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        o_title.setObjectName("cardTitle")
        oc_lay.addWidget(o_title)

        self.chk_first_letter = QCheckBox(tr("sfm_ctx_first_letter"))
        self.chk_first_letter.setChecked(bool(rule.get("show_first_letter", False)))
        oc_lay.addWidget(self.chk_first_letter)

        self.chk_show_divider = QCheckBox(tr("sfm_ctx_show_divider").replace("&", "&&"))
        self.chk_show_divider.setChecked(bool(rule.get("show_divider", True)))
        oc_lay.addWidget(self.chk_show_divider)

        body.addWidget(opts_card)

        # Section 3: Timing rules
        timing_card = QFrame()
        timing_card.setObjectName("sectionCard")
        tc_lay = QVBoxLayout(timing_card)
        tc_lay.setContentsMargins(12, 10, 12, 10)
        tc_lay.setSpacing(6)

        if not self.separate_red:
            mode_label = tr("sfm_hint_dlg_timing_all")
        else:
            mode_label = tr("settings_col_red_short") if self.use_red else tr("settings_col_green_short")
        t_title = QLabel(tr("sfm_hint_dlg_timing_title", mode=mode_label))
        t_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        t_title.setObjectName("cardTitle")
        tc_lay.addWidget(t_title)

        enable_lbl = tr("sfm_hint_dlg_enable_ct") if self.template_name else tr("sfm_hint_dlg_enable_nt")
        self.chk_hint_enabled = QCheckBox(enable_lbl)
        self.chk_hint_enabled.setChecked(card_hint_enabled)
        self.chk_hint_enabled.setToolTip(tr("sfm_tip_hint_enabled"))
        self.chk_hint_enabled.toggled.connect(self._on_toggle_hint_enabled)
        tc_lay.addWidget(self.chk_hint_enabled)

        self.lbl_global_hint_warn = QLabel(tr("sfm_hint_dlg_global_disabled_warn"))
        self.lbl_global_hint_warn.setObjectName("timingWarningLabel")
        self.lbl_global_hint_warn.setWordWrap(True)
        self.lbl_global_hint_warn.setVisible(not self._global_hint_enabled)
        tc_lay.addWidget(self.lbl_global_hint_warn)

        t_grid = QGridLayout()
        t_grid.setHorizontalSpacing(12)
        t_grid.setVerticalSpacing(6)
        t_grid.setColumnStretch(0, 1)

        self.spin_alert_q = self._make_sec_spin(params["alert_question_sec"], tr("sfm_tip_alert_question"))
        self.spin_hint = self._make_sec_spin(params.get("hint_sec", 10), tr("sfm_tip_hint_delay"), allow_zero_sec=True)
        self.spin_hint.setSpecialValueText(tr("sfm_hint_immediate"))
        self.spin_auto_rev = self._make_sec_spin(params["auto_reveal_sec"], tr("sfm_tip_auto_reveal"))
        self.spin_hint.setEnabled(self.chk_hint_enabled.isChecked())

        self._timing_reset = False
        self._modified_timings: set[str] = set()
        self._initial_timing_values = {
            "alert_question_sec": self.spin_alert_q.value(),
            "hint_sec": self.spin_hint.value(),
            "auto_reveal_sec": self.spin_auto_rev.value(),
        }

        def _mark_timing_dirty(key: str):
            self._timing_reset = False
            self._modified_timings.add(key)

        self.chk_hint_enabled.toggled.connect(lambda _c: setattr(self, "_timing_reset", False))
        self.spin_alert_q.valueChanged.connect(lambda _v: _mark_timing_dirty("alert_question_sec"))
        self.spin_hint.valueChanged.connect(lambda _v: _mark_timing_dirty("hint_sec"))
        self.spin_auto_rev.valueChanged.connect(lambda _v: _mark_timing_dirty("auto_reveal_sec"))

        for row_idx, (lbl_key, spin_w) in enumerate((
            ("sfm_lbl_alert_question", self.spin_alert_q),
            ("sfm_lbl_hint_delay", self.spin_hint),
            ("sfm_lbl_auto_reveal", self.spin_auto_rev),
        )):
            row_lbl = QLabel(tr(lbl_key))
            if spin_w.toolTip():
                row_lbl.setToolTip(spin_w.toolTip())
            t_grid.addWidget(row_lbl, row_idx, 0)
            t_grid.addWidget(spin_w, row_idx, 1)

        tc_lay.addLayout(t_grid)

        self.lbl_timing_warn = QLabel(tr("sfm_timing_warn_hint_ge_reveal"))
        self.lbl_timing_warn.setObjectName("timingWarningLabel")
        self.lbl_timing_warn.setWordWrap(True)
        tc_lay.addWidget(self.lbl_timing_warn)

        self.chk_hint_enabled.toggled.connect(self._update_timing_warning)
        self.spin_hint.valueChanged.connect(self._update_timing_warning)
        self.spin_auto_rev.valueChanged.connect(self._update_timing_warning)
        self._update_timing_warning()

        body.addWidget(timing_card)

        root.addWidget(body_wrap, 1)

        # Footer
        footer = QFrame()
        footer.setObjectName("footerContainer")
        f_lay = QHBoxLayout(footer)
        f_lay.setContentsMargins(16, 10, 16, 10)
        f_lay.setSpacing(8)

        btn_reset = QPushButton(tr("btn_reset"))
        btn_reset.setObjectName("btnReset")
        btn_reset.clicked.connect(self._reset_fields)
        f_lay.addWidget(btn_reset)

        f_lay.addStretch()

        btn_cancel = QPushButton(tr("btn_cancel"))
        btn_cancel.setObjectName("btnCancel")
        btn_cancel.clicked.connect(self.reject)
        f_lay.addWidget(btn_cancel)

        btn_save = QPushButton(tr("btn_save"))
        btn_save.setObjectName("btnSave")
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save)
        f_lay.addWidget(btn_save)

        root.addWidget(footer)
        self._last_dark = None
        self._updating_theme = False
        bind_ctrl_enter_save(self, self._save, btn_save)
        self._apply_tooltip_duration(30000)
        self._apply_theme()

    def _apply_tooltip_duration(self, duration_ms: int = 30000):
        """Keep setting explanation tooltips visible longer (30s)."""
        for w in self.findChildren(QWidget):
            if w.toolTip():
                w.setToolTipDuration(duration_ms)

    @staticmethod
    def _make_sec_spin(val: int, tip: str, allow_zero_sec: bool = False) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(0, 300)
        spin.setValue(int(val))
        if not allow_zero_sec:
            spin.setSpecialValueText(tr("sfm_action_none"))
        spin.setSuffix(f" {tr('unit_seconds')}")
        spin.setToolTip(tip)
        spin.setFixedWidth(130)
        return spin

    def _on_toggle_hint_enabled(self, checked: bool):
        self.spin_hint.setEnabled(checked)

    def _update_timing_warning(self, *_args):
        if not hasattr(self, "lbl_timing_warn"):
            return
        show = (
            self.chk_hint_enabled.isChecked()
            and self.spin_auto_rev.value() > 0
            and self.spin_hint.value() >= self.spin_auto_rev.value()
        )
        self.lbl_timing_warn.setVisible(show)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.PaletteChange and not getattr(self, "_updating_theme", False):
            if is_dark_theme() != getattr(self, "_last_dark", None):
                self._apply_theme()
        super().changeEvent(event)

    def _reset_fields(self):
        empty_rule = {"fields": {}}
        for fname, grp in self.field_groups.items():
            default_mode = _resolve_effective_field_mode(fname, empty_rule, self.front_fields)
            for btn in grp.buttons():
                if btn.property("modeKey") == default_mode:
                    btn.setChecked(True)
                    break
        self.chk_first_letter.setChecked(False)
        self.chk_show_divider.setChecked(True)
        cfg = get_config()
        self.chk_hint_enabled.setChecked(bool(cfg.get("sfm_hint_enabled", True)))
        if self.use_red:
            self.spin_alert_q.setValue(int(cfg.get("sfm_red_alert_question_sec", cfg.get("sfm_alert_question_sec", 0))))
            self.spin_hint.setValue(int(cfg.get("sfm_red_hint_sec", cfg.get("sfm_hint_sec", 10))))
            self.spin_auto_rev.setValue(int(cfg.get("sfm_red_auto_reveal_sec", cfg.get("sfm_auto_reveal_sec", 25))))
        else:
            self.spin_alert_q.setValue(int(cfg.get("sfm_alert_question_sec", 0)))
            self.spin_hint.setValue(int(cfg.get("sfm_hint_sec", 10)))
            self.spin_auto_rev.setValue(int(cfg.get("sfm_auto_reveal_sec", 25)))
        self._timing_reset = True

    def keyPressEvent(self, event):
        if is_ctrl_enter_event(event):
            event.accept()
            self._save()
            return
        super().keyPressEvent(event)

    def _save(self):
        commit_spinboxes(self)
        field_updates = {}
        for fname, grp in self.field_groups.items():
            checked = grp.checkedButton()
            if checked is not None:
                field_updates[fname] = str(checked.property("modeKey"))

        tmpl_kwargs = {"template_name": self.template_name} if self.template_name else {}
        if self._timing_reset:
            update_hint_notetype_rule(
                self.notetype_name,
                field_updates=field_updates,
                show_first_letter=self.chk_first_letter.isChecked(),
                show_divider=self.chk_show_divider.isChecked(),
                reset_timing=True,
                **tmpl_kwargs,
            )
        else:
            prefix = "red_" if self.use_red else ""
            spin_map = (
                ("alert_question_sec", self.spin_alert_q),
                ("hint_sec", self.spin_hint),
                ("auto_reveal_sec", self.spin_auto_rev),
            )
            timing_updates = {}
            for base_key, spin_w in spin_map:
                rule_key = f"{prefix}{base_key}"
                already_set = self._rule.get(rule_key) is not None
                changed = (
                    base_key in self._modified_timings
                    or spin_w.value() != self._initial_timing_values.get(base_key)
                )
                if already_set or changed:
                    timing_updates[rule_key] = spin_w.value()

            update_hint_notetype_rule(
                self.notetype_name,
                field_updates=field_updates,
                show_first_letter=self.chk_first_letter.isChecked(),
                show_divider=self.chk_show_divider.isChecked(),
                hint_enabled=self.chk_hint_enabled.isChecked(),
                timing_updates=timing_updates or None,
                **tmpl_kwargs,
            )

        _notify_menu_sync()

        if self.reviewer is not None:
            if not self.chk_hint_enabled.isChecked() and is_hint_active(self.reviewer):
                clear_reviewer_visual(self.reviewer)
                set_question_timeouts(self.reviewer)
            elif refresh_redacted_hint(self.reviewer):
                rearm_reveal_after_hint_if_active(self.reviewer)
            else:
                set_question_timeouts(self.reviewer)

        self.accept()

    def _apply_theme(self):
        if getattr(self, "_updating_theme", False):
            return
        self._updating_theme = True
        try:
            dark = is_dark_theme()
            self._last_dark = dark
            c = get_theme_colors(dark)
            warn_color = "#fbbf24" if dark else "#d97706"
            self.setStyleSheet(f"""
        QDialog#HintConfigDialog {{
            background-color: {c['bg']};
        }}
        QFrame#headerContainer {{
            background-color: {c['surface']};
            border-bottom: 1px solid {c['border']};
        }}
        QDialog#HintConfigDialog QLabel {{
            color: {c['text']};
            font-size: 12px;
        }}
        QDialog#HintConfigDialog QLabel#mainTitle {{
            color: {c['text']};
            font-size: 14px;
        }}
        QDialog#HintConfigDialog QLabel#mainSub {{
            color: {c['text_muted']};
            font-size: 12px;
        }}
        QDialog#HintConfigDialog QLabel#cardTitle {{
            color: {c['text']};
            font-size: 13px;
        }}
        QDialog#HintConfigDialog QLabel#colHeader {{
            color: {c['text_muted']};
            font-size: 11px;
            font-weight: 600;
        }}
        QDialog#HintConfigDialog QLabel#timingWarningLabel {{
            color: {warn_color};
            font-size: 11px;
        }}
        QWidget#contentWrap {{
            background-color: {c['bg']};
        }}
        QFrame#sectionCard {{
            background-color: {c['surface']};
            border: 1px solid {c['border']};
            border-radius: 8px;
        }}
        QScrollArea#fieldsScroll,
        QScrollArea#fieldsScroll > QWidget > QWidget,
        QWidget#fieldsGridHost {{
            background-color: {c['surface']};
            border: none;
        }}
        QToolTip, CustomLabel, QLabel[customTooltip="true"] {{
            background-color: {c['tooltip_bg']};
            color: {c['tooltip_text']};
            border: 1px solid {c['tooltip_border']};
            border-radius: 6px;
            padding: 8px 12px;
            font-size: 12px;
        }}
        QSpinBox {{
            background-color: {c['input_bg']};
            border: 1px solid {c['border_input']};
            border-radius: 6px;
            color: {c['input_text']};
            padding: 4px 8px;
            font-weight: 600;
            font-size: 12px;
        }}
        QCheckBox {{
            color: {c['text']};
            spacing: 8px;
            font-size: 12px;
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
            padding: 7px 16px;
            border: none;
            font-size: 12px;
        }}
        QPushButton#btnSave:hover {{
            background-color: {c['accent_hover']};
        }}
        QPushButton#btnCancel {{
            background-color: {c['btn_cancel_bg']};
            color: {c['btn_cancel_text']};
            border: 1px solid {c['btn_cancel_border']};
            border-radius: 6px;
            padding: 7px 14px;
            font-size: 12px;
        }}
        QPushButton#btnReset {{
            background-color: transparent;
            color: {c['text_subtle']};
            border: 1px solid {c['border']};
            border-radius: 6px;
            padding: 7px 14px;
            font-size: 12px;
        }}
        """)
        finally:
            self._updating_theme = False
