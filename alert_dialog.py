"""
Alert dialog for Fatigue Alert addon.
3-button feedback design with modern native styling:
  - Take a break   → true_positive
  - Continue       → weak_positive
  - Algo was wrong → false_positive
"""
from aqt.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QWidget, Qt, QFont, QPropertyAnimation, QEasingCurve,
    QGraphicsOpacityEffect, QTimer, pyqtSignal
)
from .i18n import tr
from .settings_dialog import get_theme_colors, is_dark_theme


class FatigueAlertDialog(QDialog):
    """
    Non-modal popup shown when fatigue is detected.
    Emits a feedback signal: 'true_positive' | 'weak_positive' | 'false_positive'
    Stays on top of Anki and adheres to Anki's dark/light theme.
    """

    feedback_given = pyqtSignal(str)

    def __init__(self, parent, stats: dict):
        super().__init__(parent)
        self.setObjectName("FatigueAlertDialog")
        self.stats = stats
        self._feedback_signal = None
        self._dark = is_dark_theme()
        self._setup_ui()
        self._setup_animation()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _setup_ui(self):
        self.setWindowTitle(tr("alert_window_title"))
        self.setModal(False)
        self.setFixedWidth(490)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        self._apply_stylesheet()

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        # ── Header ──────────────────────────────────────────────────
        title_lbl = QLabel(tr("alert_header_title"))
        title_lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title_lbl.setObjectName("alertMainTitle")
        root.addWidget(title_lbl)

        # ── Separator ───────────────────────────────────────────────
        root.addWidget(self._make_sep())

        # ── Stats Card (flat surface with thin vertical dividers) ───
        stats_frame = QFrame()
        stats_frame.setObjectName("statCardContainer")
        sf_layout = QVBoxLayout(stats_frame)
        sf_layout.setContentsMargins(14, 12, 14, 12)
        sf_layout.setSpacing(10)

        stats_title = QLabel(tr("alert_current_session"))
        stats_title.setObjectName("statSectionHeader")
        sf_layout.addWidget(stats_title)

        c = get_theme_colors(self._dark)
        alert_color = "#f87171" if self._dark else "#dc2626"
        neutral_color = c["text"]
        baseline_color = c["text_muted"]

        time_triggered = bool(self.stats.get("time_fatigue", False))
        error_triggered = bool(self.stats.get("error_fatigue", False))
        card_mode = self.stats.get("card_mode")

        time_val_color = alert_color if time_triggered else neutral_color
        err_val_color = alert_color if error_triggered else neutral_color

        err_display = "—" if card_mode == "red" else f"{self.stats.get('window_error_rate', 0):.0f}%"

        grid = QHBoxLayout()
        grid.setSpacing(6)
        grid.addWidget(self._stat_metric(
            tr("alert_stat_recent_time"),
            f"{self.stats.get('window_mean_time', 0):.1f}s",
            time_val_color,
        ), 1)
        grid.addWidget(self._make_vsep())
        grid.addWidget(self._stat_metric(
            tr("alert_stat_baseline_time"),
            f"{self.stats.get('baseline_mean_time', 0):.1f}s",
            baseline_color,
        ), 1)
        grid.addWidget(self._make_vsep())
        grid.addWidget(self._stat_metric(
            tr("alert_stat_error_rate"),
            err_display,
            err_val_color,
        ), 1)
        sf_layout.addLayout(grid)

        # Baseline source & adaptations
        src = self.stats.get("baseline_source", "none")
        if src == "global":
            src_text = tr("baseline_src_global")
        elif src == "deck":
            src_text = tr("baseline_src_deck")
        elif src == "session_only":
            src_text = tr("baseline_src_session")
        elif str(src).startswith("mixed:"):
            pct = src.replace("mixed:", "").replace("%deck", "").strip()
            src_text = tr("baseline_src_mixed", percent=pct)
        else:
            src_text = tr("baseline_src_none")

        adj_t = self.stats.get("time_ratio_adj", 0)
        adj_e = self.stats.get("error_rate_adj", 0)
        adj_str = ""
        if abs(adj_t) > 0.01 or abs(adj_e) > 0.01:
            adj_str = " — " + tr("thresholds_adapted", t=f"{adj_t:+.2f}", e=f"{adj_e:+.2f}")

        mode_str = ""
        if card_mode == "red":
            mode_str = " · " + tr("alert_mode_red")
        elif card_mode == "green":
            mode_str = " · " + tr("alert_mode_green")

        meta_lbl = QLabel(src_text + adj_str + mode_str)
        meta_lbl.setObjectName("statMetaLabel")
        sf_layout.addWidget(meta_lbl)

        root.addWidget(stats_frame)

        # ── Cards count ─────────────────────────────────────────────
        cards_lbl = QLabel(
            tr("alert_cards_seen", count=self.stats.get("total_cards", 0))
        )
        cards_lbl.setTextFormat(Qt.TextFormat.RichText)
        cards_lbl.setObjectName("cardsCountLabel")
        root.addWidget(cards_lbl)

        root.addWidget(self._make_sep())

        # ── Feedback question ────────────────────────────────────────
        q_lbl = QLabel(tr("alert_question"))
        q_lbl.setObjectName("questionLabel")
        root.addWidget(q_lbl)

        # ── 3 Feedback buttons ───────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_break = QPushButton(tr("btn_take_break"))
        btn_break.setObjectName("btnBreak")
        btn_break.setAutoDefault(False)
        btn_break.setDefault(False)
        btn_break.setToolTip(tr("btn_take_break_tip"))
        btn_break.clicked.connect(lambda: self._submit("true_positive"))
        btn_row.addWidget(btn_break)

        btn_weak = QPushButton(tr("btn_continue"))
        btn_weak.setObjectName("btnWeak")
        btn_weak.setAutoDefault(False)
        btn_weak.setDefault(False)
        btn_weak.setToolTip(tr("btn_continue_tip"))
        btn_weak.clicked.connect(lambda: self._submit("weak_positive"))
        btn_row.addWidget(btn_weak)

        btn_false = QPushButton(tr("btn_false_alert"))
        btn_false.setObjectName("btnFalse")
        btn_false.setAutoDefault(False)
        btn_false.setDefault(False)
        btn_false.setToolTip(tr("btn_false_alert_tip"))
        btn_false.clicked.connect(lambda: self._submit("false_positive"))
        btn_row.addWidget(btn_false)

        root.addLayout(btn_row)
        self._apply_tooltip_duration(30000)

    def _apply_tooltip_duration(self, duration_ms: int = 30000):
        """Keep button tooltips visible longer (30s) so users have time to read them."""
        for w in self.findChildren(QWidget):
            if w.toolTip():
                w.setToolTipDuration(duration_ms)

    # ------------------------------------------------------------------
    # Stylesheet
    # ------------------------------------------------------------------
    def _apply_stylesheet(self):
        c = get_theme_colors(self._dark)
        if self._dark:
            title_color = "#f38ba8"
            break_bg = "#e06c75"
            break_hover = "#ee7881"
            break_border = "#be5046"
        else:
            title_color = "#e11d48"
            break_bg = "#e11d48"
            break_hover = "#be123c"
            break_border = "#9f1239"

        self.setStyleSheet(f"""
            QDialog#FatigueAlertDialog {{
                background-color: {c['bg']};
            }}
            QDialog#FatigueAlertDialog QLabel#alertMainTitle {{
                color: {title_color};
                font-weight: bold;
                background: transparent;
            }}
            QDialog#FatigueAlertDialog QLabel#statSectionHeader {{
                color: {c['text_muted']};
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 0.8px;
                background: transparent;
            }}
            QDialog#FatigueAlertDialog QLabel#statMetaLabel {{
                color: {c['text_subtle']};
                font-size: 10px;
                background: transparent;
            }}
            QDialog#FatigueAlertDialog QLabel#cardsCountLabel {{
                color: {c['text_muted']};
                font-size: 11px;
                background: transparent;
            }}
            QDialog#FatigueAlertDialog QLabel#questionLabel {{
                color: {c['text']};
                font-size: 12px;
                font-weight: bold;
                background: transparent;
            }}
            QFrame#statCardContainer {{
                background: {c['surface']};
                border-radius: 8px;
                border: 1px solid {c['border']};
            }}
            QToolTip, CustomLabel, QLabel[customTooltip="true"] {{
                background-color: {c['tooltip_bg']};
                color: {c['tooltip_text']};
                border: 1px solid {c['tooltip_border']};
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
            }}
            QDialog#FatigueAlertDialog QPushButton {{
                border-radius: 6px;
                padding: 8px 8px;
                font-size: 11px;
                font-weight: bold;
                border: 1px solid {c['border_input']};
                background: {c['surface_alt']};
                color: {c['text']};
            }}
            QDialog#FatigueAlertDialog QPushButton:hover {{
                background: {c['border']};
            }}
            QDialog#FatigueAlertDialog QPushButton#btnBreak {{
                background: {break_bg};
                color: #ffffff;
                border-color: {break_border};
            }}
            QDialog#FatigueAlertDialog QPushButton#btnBreak:hover {{
                background: {break_hover};
                border-color: {break_bg};
            }}
            QDialog#FatigueAlertDialog QPushButton#btnWeak {{
                background: {c['surface_alt']};
                color: {c['text']};
                border-color: {c['border_input']};
            }}
            QDialog#FatigueAlertDialog QPushButton#btnWeak:hover {{
                background: {c['border']};
            }}
            QDialog#FatigueAlertDialog QPushButton#btnFalse {{
                background: {c['btn_cancel_bg']};
                color: {c['btn_cancel_text']};
                border-color: {c['btn_cancel_border']};
            }}
            QDialog#FatigueAlertDialog QPushButton#btnFalse:hover {{
                background: {c['btn_cancel_hover']};
                color: {c['text']};
            }}
        """)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _make_sep(self) -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep_color = get_theme_colors(self._dark)["border"]
        sep.setStyleSheet(f"background: {sep_color}; max-height: 1px; border: none;")
        return sep

    def _make_vsep(self) -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep_color = get_theme_colors(self._dark)["border"]
        sep.setStyleSheet(f"background: {sep_color}; max-width: 1px; border: none;")
        return sep

    def _stat_metric(self, label: str, value: str, color: str) -> QWidget:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(3)

        val = QLabel(value)
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val.setStyleSheet(
            f"color: {color}; font-size: 18px; font-weight: bold; background: transparent;"
        )
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setWordWrap(True)
        lbl_color = get_theme_colors(self._dark)["text_muted"]
        lbl.setStyleSheet(f"color: {lbl_color}; font-size: 9px; background: transparent;")

        layout.addWidget(val)
        layout.addWidget(lbl)
        return box

    # ------------------------------------------------------------------
    # Animation
    # ------------------------------------------------------------------
    def _setup_animation(self):
        self._eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._eff)
        self._eff.setOpacity(0.0)
        self._anim = QPropertyAnimation(self._eff, b"opacity")
        self._anim.setDuration(200)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(25, self._anim.start)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _submit(self, signal: str):
        self._feedback_signal = signal
        self.feedback_given.emit(signal)
        self.accept()

    def get_feedback(self) -> str | None:
        return self._feedback_signal
