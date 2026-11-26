"""
FatigueAnalyzer — core detection logic for Alerte Fatigue addon.

Baseline strategy (3-level progressive autonomy):
  Level 1 — deck has < MIN_DECK_REVIEWS revlog entries:
             baseline = global mean across ALL decks (last N days)
  Level 2 — deck has >= MIN_DECK_REVIEWS but < MATURE_DECK_REVIEWS:
             baseline = weighted mix: (1-w)*global + w*deck_specific
             where w = reviews_in_deck / MATURE_DECK_REVIEWS
  Level 3 — deck is mature (>= MATURE_DECK_REVIEWS):
             baseline = 100% deck-specific

Recalculated fresh at each session start.

Detection (sliding window):
  - time fatigue  : window_median >= baseline * (time_ratio_threshold + deck_adj)
  - error fatigue : error_rate    >= (error_rate_threshold + deck_adj)
  Either condition alone suffices to trigger an alert.

Feedback loop:
  - Per-deck threshold adjustments loaded from FeedbackStore at session start.
"""
import time
import statistics
from collections import deque
from .logger import log, log_error
from .config import get_config
from .deck_utils import get_deck_family, get_deck_name, get_card_color_mode

# Thresholds for baseline autonomy
MIN_DECK_REVIEWS    = 20    # below → pure global baseline
MATURE_DECK_REVIEWS = 100   # above → pure deck-specific baseline


def is_card_mature(card) -> bool:
    """
    Check if a card is mature (interval >= 21 days).
    Uses lastIvl (interval before answer) or ivl (new interval) to be resilient across scheduler versions.
    """
    try:
        if card is None:
            return False
        last_ivl = getattr(card, "lastIvl", 0) or 0
        ivl = getattr(card, "ivl", 0) or 0
        return last_ivl >= 21 or ivl >= 21
    except Exception:
        return False


class FatigueAnalyzer:
    def __init__(self):
        self._reset_state()

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------
    def _reset_state(self):
        self.session_events    = []       # All (time_taken, ease, is_mature, card_mode) this session
        self.window            = deque()  # Sliding window (time_taken, ease, is_mature)
        self.mature_window     = deque()  # Sliding window of mature cards only (time_taken, ease)
        self.green_window        = deque()  # Sliding window of green/review cards (time_taken, ease, is_mature)
        self.green_mature_window = deque()  # Sliding window of mature green cards (time_taken, ease)
        self.red_window          = deque()  # Sliding window of red/learning cards (time_taken, ease)
        self.baseline_mean       = None     # Float seconds, None = not ready
        self.green_baseline_mean = None     # Float seconds for review (green) cards
        self.red_baseline_mean   = None     # Float seconds for learning/relearning (red) cards
        self.baseline_source     = "none"   # "global" | "mixed:XX%" | "deck" | "session_only"
        self.session_deck_id   = None
        self.session_deck_name = ""
        self.last_alert_time   = None
        self.last_alert_card_count = 0
        self.total_cards       = 0
        self.ignore_cooldown   = False
        self._last_time_fatigue  = False
        self._last_error_fatigue = False
        self._last_check_mode    = "all"
        # Learned adjustments for current deck (loaded at session start)
        self._time_ratio_adj   = 0.0
        self._error_rate_adj   = 0.0
        log("FatigueAnalyzer: state reset.")

    # ------------------------------------------------------------------
    # Session lifecycle
    # ------------------------------------------------------------------
    def start_session(self, deck_id: int):
        self._reset_state()
        self.session_deck_id = deck_id

        from aqt import mw
        if mw and mw.col:
            self.session_deck_name = get_deck_name(mw.col, deck_id)

        log(f"FatigueAnalyzer: session started — deck '{self.session_deck_name}' (id={deck_id}).")

        self._load_baseline(deck_id)
        self._load_feedback_adjustments(deck_id)

    def _load_feedback_adjustments(self, deck_id: int):
        """Load learned per-deck threshold adjustments from FeedbackStore."""
        try:
            from .feedback_store import get_deck_threshold_adjustments
            adj = get_deck_threshold_adjustments(deck_id)
            self._time_ratio_adj = adj["time_ratio_adj"]
            self._error_rate_adj = adj["error_rate_adj"]
            if adj["count"] > 0:
                log(
                    f"FatigueAnalyzer: loaded feedback adjustments — "
                    f"time_adj={self._time_ratio_adj:+.3f} "
                    f"error_adj={self._error_rate_adj:+.3f} "
                    f"(from {adj['count']} feedback events)"
                )
        except Exception as e:
            log_error(f"FatigueAnalyzer._load_feedback_adjustments error: {e}")

    # ------------------------------------------------------------------
    # Baseline computation (3-level)
    # ------------------------------------------------------------------
    def _load_baseline(self, deck_id: int):
        """
        Compute baseline using the 3-level strategy.
        Recalculated fresh every session, for overall, green (REV), and red (LRN/RELRN) cards.
        """
        try:
            cfg = get_config()
            if not cfg.get("use_revlog_baseline", True):
                log("FatigueAnalyzer: revlog baseline disabled.")
                return

            from aqt import mw
            col = mw.col
            if col is None:
                return

            days = cfg.get("revlog_baseline_days", 14)
            since_ms = int((time.time() - days * 86400) * 1000)

            # --- Deck-specific & global rows (r.time, r.type) ---
            deck_rows = self._query_deck_rows(col, deck_id, since_ms)
            global_rows = self._query_global_rows(col, since_ms)

            baseline_mean, baseline_source = self._compute_3level_baseline(deck_rows, global_rows)
            if baseline_mean is None:
                log("FatigueAnalyzer: not enough data anywhere — will use session baseline.")
                return

            self.baseline_mean = baseline_mean
            self.baseline_source = baseline_source

            # Mode-specific baselines: REVLOG_REV=1 (green), REVLOG_LRN=0 / REVLOG_RELRN=2 (red)
            green_deck = [r for r in deck_rows if len(r) > 1 and r[1] == 1]
            green_global = [r for r in global_rows if len(r) > 1 and r[1] == 1]
            self.green_baseline_mean, _ = self._compute_3level_baseline(green_deck, green_global)

            red_deck = [r for r in deck_rows if len(r) > 1 and r[1] in (0, 2)]
            red_global = [r for r in global_rows if len(r) > 1 and r[1] in (0, 2)]
            self.red_baseline_mean, _ = self._compute_3level_baseline(red_deck, red_global)

            log(
                f"FatigueAnalyzer: baseline ({self.baseline_source}) = {self.baseline_mean:.1f}s | "
                f"green={self.green_baseline_mean or 0:.1f}s | red={self.red_baseline_mean or 0:.1f}s"
            )

        except Exception as e:
            log_error(f"FatigueAnalyzer._load_baseline error: {e}")

    @classmethod
    def _compute_3level_baseline(cls, deck_rows, global_rows):
        """Return (baseline_mean_or_None, source_str) using the 3-level weighting."""
        deck_mean, deck_count = cls._trimmed_mean(deck_rows)
        global_mean, global_count = cls._trimmed_mean(global_rows)

        if global_count < 5 and deck_count < 5:
            return None, "none"

        if deck_count < MIN_DECK_REVIEWS:
            if global_count >= 5:
                return global_mean, "global"
            return deck_mean, "deck"
        if deck_count < MATURE_DECK_REVIEWS:
            w = deck_count / MATURE_DECK_REVIEWS
            if global_count >= 5:
                mixed = (1 - w) * global_mean + w * deck_mean
            else:
                mixed = deck_mean
                w = 1.0
            return mixed, f"mixed:{int(w * 100)}%deck"
        return deck_mean, "deck"

    def _query_deck_rows(self, col, deck_id: int, since_ms: int):
        """Return raw (time_ms, revlog_type) rows for the deck family."""
        try:
            family = get_deck_family(col, deck_id)
            placeholders = ",".join("?" * len(family))
            return col.db.all(
                f"""
                SELECT r.time, r.type
                FROM revlog r
                JOIN cards c ON r.cid = c.id
                WHERE (c.did IN ({placeholders}) OR c.odid IN ({placeholders}))
                  AND r.id >= ?
                  AND r.time > 1000
                  AND r.time < 120000
                """,
                *(list(family) * 2), since_ms
            )
        except Exception as e:
            log_error(f"FatigueAnalyzer._query_deck_rows error: {e}")
            return []

    def _query_global_rows(self, col, since_ms: int):
        """Return raw (time_ms, revlog_type) rows across ALL decks."""
        try:
            return col.db.all(
                """
                SELECT r.time, r.type
                FROM revlog r
                WHERE r.id >= ?
                  AND r.time > 1000
                  AND r.time < 120000
                """,
                since_ms
            )
        except Exception as e:
            log_error(f"FatigueAnalyzer._query_global_rows error: {e}")
            return []

    def _query_deck_mean(self, col, deck_id: int, since_ms: int):
        """Return (mean_seconds, count) for the deck family."""
        return self._trimmed_mean(self._query_deck_rows(col, deck_id, since_ms))

    def _query_global_mean(self, col, since_ms: int):
        """Return (mean_seconds, count) across ALL decks."""
        return self._trimmed_mean(self._query_global_rows(col, since_ms))

    @staticmethod
    def _trimmed_mean(rows):
        """Return (mean_seconds, count) with top-10% outliers removed."""
        if not rows:
            return 0.0, 0
        times = sorted(r[0] / 1000.0 for r in rows)
        cutoff = max(1, int(len(times) * 0.90))
        trimmed = times[:cutoff]
        return sum(trimmed) / len(trimmed), len(rows)

    # ------------------------------------------------------------------
    # Per-card recording
    # ------------------------------------------------------------------
    def record(self, card, ease: int, time_taken_sec: float, card_mode: str | None = None) -> bool:
        """
        Record a card answer.
        Returns True if a fatigue alert should be shown.
        """
        try:
            cfg = get_config()
            if not cfg.get("enabled", True):
                return False

            self.total_cards += 1
            mode = card_mode if card_mode in ("red", "green") else get_card_color_mode(card)
            mature = False if mode == "red" else is_card_mature(card)
            self.session_events.append((time_taken_sec, ease, mature, mode))

            window_size = cfg.get("window_size", 5)

            # Unified sliding windows
            self.window.append((time_taken_sec, ease, mature))
            while len(self.window) > window_size:
                self.window.popleft()

            if mature:
                self.mature_window.append((time_taken_sec, ease))
                while len(self.mature_window) > window_size:
                    self.mature_window.popleft()

            # Mode-specific sliding windows (red vs green)
            if mode == "red":
                self.red_window.append((time_taken_sec, ease))
                while len(self.red_window) > window_size:
                    self.red_window.popleft()
            else:
                self.green_window.append((time_taken_sec, ease, mature))
                while len(self.green_window) > window_size:
                    self.green_window.popleft()
                if mature:
                    self.green_mature_window.append((time_taken_sec, ease))
                    while len(self.green_mature_window) > window_size:
                        self.green_mature_window.popleft()

            # If no revlog baseline yet, build one from session start
            baseline_cards = cfg.get("baseline_cards", 10)
            if (self.baseline_mean is None
                    and len(self.session_events) >= baseline_cards):
                times = [e[0] for e in self.session_events[:baseline_cards]]
                self.baseline_mean   = sum(times) / len(times)
                self.baseline_source = "session_only"
                log(f"FatigueAnalyzer: session baseline = {self.baseline_mean:.1f}s "
                    f"(from first {baseline_cards} cards)")

            if self.green_baseline_mean is None:
                green_times = [e[0] for e in self.session_events if e[3] == "green"]
                if len(green_times) >= baseline_cards:
                    sample = green_times[:baseline_cards]
                    self.green_baseline_mean = sum(sample) / len(sample)

            if self.red_baseline_mean is None:
                red_times = [e[0] for e in self.session_events if e[3] == "red"]
                if len(red_times) >= baseline_cards:
                    sample = red_times[:baseline_cards]
                    self.red_baseline_mean = sum(sample) / len(sample)

            log(
                f"FatigueAnalyzer: card #{self.total_cards} | mode={mode} | mature={mature} | "
                f"time={time_taken_sec:.1f}s | ease={ease} | "
                f"baseline={self.baseline_mean or 0:.1f}s | "
                f"window={len(self.window)}/{window_size} | "
                f"red={len(self.red_window)} green={len(self.green_window)}"
            )

            return self._check_fatigue(cfg, mode)

        except Exception as e:
            log_error(f"FatigueAnalyzer.record error: {e}")
            return False

    # ------------------------------------------------------------------
    # Fatigue check
    # ------------------------------------------------------------------
    def _check_fatigue(self, cfg: dict, card_mode: str = "green") -> bool:
        min_cards   = cfg.get("min_cards_before_alert", 15)
        window_size = cfg.get("window_size", 5)

        if self.total_cards < min_cards:
            return False

        # Cooldown
        if not self.ignore_cooldown:
            cooldown_min   = cfg.get("cooldown_minutes", 15)
            cooldown_cards = cfg.get("cooldown_cards", 20)
            if self.last_alert_time is not None:
                elapsed_min  = (time.time() - self.last_alert_time) / 60.0
                cards_since  = self.total_cards - self.last_alert_card_count
                if elapsed_min < cooldown_min and cards_since < cooldown_cards:
                    return False

        separate_red = bool(cfg.get("separate_red_thresholds", True))

        if not separate_red:
            if len(self.window) < window_size:
                return False
            baseline = self.baseline_mean
            if baseline is None or baseline <= 0:
                return False
            pace_window = self.window
            raw_time_thr = cfg.get("time_ratio_threshold", 1.8)
            raw_err_thr = cfg.get("error_rate_threshold", 0.6)
            err_window = self.mature_window
            require_mature_min = True
            self._last_check_mode = "all"
        elif card_mode == "red":
            if len(self.red_window) < window_size:
                return False
            baseline = self.red_baseline_mean or self.baseline_mean
            if baseline is None or baseline <= 0:
                return False
            pace_window = self.red_window
            raw_time_thr = cfg.get("red_time_ratio_threshold", cfg.get("time_ratio_threshold", 1.8))
            raw_err_thr = cfg.get("red_error_rate_threshold", cfg.get("error_rate_threshold", 0.6))
            err_window = ()
            require_mature_min = False
            self._last_check_mode = "red"
        else:
            if len(self.green_window) < window_size:
                return False
            baseline = self.green_baseline_mean or self.baseline_mean
            if baseline is None or baseline <= 0:
                return False
            pace_window = self.green_window
            raw_time_thr = cfg.get("time_ratio_threshold", 1.8)
            raw_err_thr = cfg.get("error_rate_threshold", 0.6)
            err_window = self.green_mature_window
            require_mature_min = True
            self._last_check_mode = "green"

        # Window pace stats (median is robust to AFK / card freezes)
        w_times   = [e[0] for e in pace_window]
        w_median  = statistics.median(w_times)
        w_mean    = sum(w_times) / len(w_times)
        ratio     = w_median / baseline

        # Effective thresholds (base + learned adjustment)
        eff_time_thr  = raw_time_thr + self._time_ratio_adj
        eff_error_thr = raw_err_thr  + self._error_rate_adj

        # Clamp effective thresholds to spinbox bounds
        eff_time_thr  = max(1.2, min(5.0, eff_time_thr))
        eff_error_thr = max(0.1, min(1.0, eff_error_thr))

        # Time fatigue condition
        time_fatigue  = ratio >= eff_time_thr

        # Error fatigue condition (mature review cards only; disabled for red learning cards)
        min_sample = min(3, window_size) if require_mature_min else window_size
        if card_mode != "red" and len(err_window) >= min_sample:
            eases = [e[1] for e in err_window]
            err_rate = eases.count(1) / len(eases)
            error_fatigue = (err_rate >= eff_error_thr) and (eases.count(1) >= 2)
        else:
            err_rate = 0.0
            error_fatigue = False

        self._last_time_fatigue  = time_fatigue
        self._last_error_fatigue = error_fatigue

        log(
            f"FatigueAnalyzer: check ({self._last_check_mode}) | "
            f"w_median={w_median:.1f}s (w_mean={w_mean:.1f}s) ratio={ratio:.2f} (thr={eff_time_thr:.2f}) | "
            f"err={err_rate:.0%} (thr={eff_error_thr:.0%}, err_count={len(err_window)})"
        )

        if time_fatigue or error_fatigue:
            self.last_alert_time       = time.time()
            self.last_alert_card_count = self.total_cards
            self.ignore_cooldown       = False
            log(
                f"FatigueAnalyzer: ALERT ({self._last_check_mode}) | "
                f"time_fatigue={time_fatigue} error_fatigue={error_fatigue} | "
                f"baseline_source={self.baseline_source}"
            )
            return True

        return False

    # ------------------------------------------------------------------
    # Feedback handling
    # ------------------------------------------------------------------
    def clear_window(self):
        """Clear sliding windows so old alert cards do not leak into future checks."""
        self.window.clear()
        self.mature_window.clear()
        self.green_window.clear()
        self.green_mature_window.clear()
        self.red_window.clear()
        log("FatigueAnalyzer: sliding windows cleared.")

    def handle_feedback(self, signal: str):
        """
        Process user feedback from the alert dialog.
        signal: 'true_positive' | 'weak_positive' | 'false_positive'
        """
        try:
            from .feedback_store import record_alert_feedback
            stats = self.get_stats()
            record_alert_feedback(
                deck_id=self.session_deck_id or 0,
                deck_name=self.session_deck_name,
                signal=signal,
                stats=stats,
            )

            # Reload updated threshold adjustments into memory immediately
            if self.session_deck_id:
                self._load_feedback_adjustments(self.session_deck_id)

            # Strictly enforce cooldown upon feedback (never ignore cooldown on false_positive)
            self.last_alert_time       = time.time()
            self.last_alert_card_count = self.total_cards
            self.ignore_cooldown       = False

            # Clear sliding windows to avoid notification loops
            self.clear_window()

            log(
                f"FatigueAnalyzer: feedback recorded — '{signal}' "
                f"(cooldown active at card #{self.total_cards}, windows cleared)"
            )
        except Exception as e:
            log_error(f"FatigueAnalyzer.handle_feedback error: {e}")

    # ------------------------------------------------------------------
    # Stats / lifecycle
    # ------------------------------------------------------------------
    def get_stats(self) -> dict:
        mode = getattr(self, "_last_check_mode", "all")
        if mode == "red":
            pace_win = self.red_window or self.window
            err_win = ()
            baseline = self.red_baseline_mean or self.baseline_mean
        elif mode == "green":
            pace_win = self.green_window or self.window
            err_win = self.green_mature_window
            baseline = self.green_baseline_mean or self.baseline_mean
        else:
            pace_win = self.window
            err_win = self.mature_window
            baseline = self.baseline_mean

        w_times   = [e[0] for e in pace_win] if pace_win else []
        all_t     = [e[0] for e in self.session_events]
        err_eases = [e[1] for e in err_win] if err_win else []
        err_rate  = round(err_eases.count(1) / len(err_eases) * 100) if err_eases else 0
        w_median  = round(statistics.median(w_times), 1) if w_times else 0

        return {
            "total_cards":        self.total_cards,
            "card_mode":          mode,
            "baseline_mean_time": round(baseline or 0, 1),
            "baseline_source":    self.baseline_source,
            "window_median_time": w_median,
            "window_mean_time":   w_median,  # Kept as alias to window_median_time for backward compatibility
            "window_error_rate":  err_rate,
            "session_mean_time":  round(sum(all_t) / len(all_t), 1) if all_t else 0,
            "time_ratio_adj":     round(self._time_ratio_adj, 3),
            "error_rate_adj":     round(self._error_rate_adj, 3),
            "time_fatigue":       getattr(self, "_last_time_fatigue", False),
            "error_fatigue":      getattr(self, "_last_error_fatigue", False),
            "mature_cards_count": len(err_win),
        }

    def end_session(self):
        s = self.get_stats()
        log(
            f"FatigueAnalyzer: session ended | "
            f"cards={s['total_cards']} | "
            f"session_mean={s['session_mean_time']}s | "
            f"baseline={s['baseline_mean_time']}s ({s['baseline_source']})"
        )
        self._reset_state()


# Singleton
_analyzer = FatigueAnalyzer()

def get_analyzer() -> FatigueAnalyzer:
    return _analyzer
