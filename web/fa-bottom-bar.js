/* Speed Focus Mode for Alerte Fatigue (Anki EDN) */

var faSfmAutoAlertQTimeout = null;
var faSfmAutoAlertATimeout = null;
var faSfmHintTimeout = null;
var faSfmAutoRevealTimeout = null;
var faSfmAutoActionTimeout = null;
var faSfmCurrentTimeout = null;
var faSfmCurrentAction = null;
var faSfmCurrentInterval = null;
var faSfmTimeLeft = 0;
var faSfmRevealStart = 0;
var faSfmRevealMs = 0;

function faSfmEnsureBottomStyles() {
  if (document.getElementById("fa-sfm-bottom-style")) return;
  var style = document.createElement("style");
  style.id = "fa-sfm-bottom-style";
  style.textContent = `
    .fa-sfm-btn {
      cursor: pointer;
      padding: 3px 9px;
      font-size: 11px;
      font-weight: 500;
      border-radius: 5px;
      border: 1px solid rgba(100, 116, 139, 0.35);
      background: rgba(248, 250, 252, 0.9);
      color: #1e293b;
      transition: background-color 120ms ease, opacity 120ms ease;
    }
    .fa-sfm-btn:hover {
      background: rgba(226, 232, 240, 0.95);
    }
    .fa-sfm-btn.fa-sfm-stopped {
      opacity: 0.65;
    }
    .nightMode .fa-sfm-btn,
    .night_mode .fa-sfm-btn {
      background: rgba(49, 50, 68, 0.85);
      border-color: rgba(148, 163, 184, 0.25);
      color: #cdd6f4;
    }
    .nightMode .fa-sfm-btn:hover,
    .night_mode .fa-sfm-btn:hover {
      background: rgba(69, 71, 90, 0.95);
    }
  `;
  document.head.appendChild(style);
}

function faSfmSetBtnStopped(stopped) {
  var btn = document.querySelector("#faSfmControls .fa-sfm-btn");
  if (!btn) return;
  if (stopped) {
    btn.classList.add("fa-sfm-stopped");
  } else {
    btn.classList.remove("fa-sfm-stopped");
  }
}

function faSfmReset() {
  if (faSfmCurrentInterval !== null) {
    clearInterval(faSfmCurrentInterval);
    faSfmCurrentInterval = null;
  }
  faSfmCurrentTimeout = null;
  faSfmCurrentAction = null;
}

function faSfmUpdateTime() {
  var timeNode = document.getElementById("faSfmTime");
  if (!timeNode) return;

  if (faSfmTimeLeft <= 0) {
    timeNode.textContent = "";
    return;
  }
  var time = Math.max(faSfmTimeLeft, 0);
  var m = Math.floor(time / 60);
  var s = time % 60;
  if (s < 10) {
    s = "0" + s;
  }
  var actionStr = faSfmCurrentAction ? (faSfmCurrentAction + " ") : "";
  timeNode.textContent = actionStr + m + ":" + s;
  faSfmTimeLeft = time - 1;
}

function faSfmSetCurrentTimer(timeout, action, ms) {
  faSfmReset();
  faSfmSetBtnStopped(false);
  faSfmCurrentAction = action;
  faSfmCurrentTimeout = timeout;
  faSfmTimeLeft = Math.round(ms / 1000);
  faSfmUpdateTime();
  faSfmCurrentInterval = setInterval(function () {
    faSfmUpdateTime();
  }, 1000);
}

function faSfmClearCurrentTimeout(notifyPython) {
  if (faSfmCurrentTimeout !== null) {
    clearTimeout(faSfmCurrentTimeout);
    faSfmCurrentTimeout = null;
  }
  if (faSfmAutoAlertQTimeout !== null) {
    clearTimeout(faSfmAutoAlertQTimeout);
    faSfmAutoAlertQTimeout = null;
  }
  if (faSfmAutoAlertATimeout !== null) {
    clearTimeout(faSfmAutoAlertATimeout);
    faSfmAutoAlertATimeout = null;
  }
  if (faSfmHintTimeout !== null) {
    clearTimeout(faSfmHintTimeout);
    faSfmHintTimeout = null;
  }
  if (faSfmAutoRevealTimeout !== null) {
    clearTimeout(faSfmAutoRevealTimeout);
    faSfmAutoRevealTimeout = null;
  }
  if (faSfmAutoActionTimeout !== null) {
    clearTimeout(faSfmAutoActionTimeout);
    faSfmAutoActionTimeout = null;
  }
  if (faSfmCurrentInterval !== null) {
    clearInterval(faSfmCurrentInterval);
    faSfmCurrentInterval = null;
  }
  faSfmCurrentAction = null;

  var timeNode = document.getElementById("faSfmTime");
  if (timeNode) {
    timeNode.textContent = window.faSfmLabelStopped || "Arrêté";
  }
  faSfmSetBtnStopped(true);

  if (notifyPython === true && typeof pycmd !== "undefined") {
    pycmd("fa_sfm:timer_stopped");
  }
}

function faSfmCancelHintTimer() {
  var wasCurrent = (faSfmHintTimeout !== null && faSfmCurrentTimeout === faSfmHintTimeout);
  if (faSfmHintTimeout !== null) {
    clearTimeout(faSfmHintTimeout);
    faSfmHintTimeout = null;
  }
  if (wasCurrent) {
    if (faSfmAutoRevealTimeout !== null && faSfmRevealMs > 0) {
      var elapsed = Date.now() - faSfmRevealStart;
      var remMs = Math.max(faSfmRevealMs - elapsed, 1000);
      var revLabel = window.faSfmLabelReveal || "Réponse";
      faSfmSetCurrentTimer(faSfmAutoRevealTimeout, revLabel, remMs);
    } else {
      faSfmReset();
      var timeNode = document.getElementById("faSfmTime");
      if (timeNode) {
        timeNode.textContent = "";
      }
    }
  }
}

window.faSfmCancelHintTimer = faSfmCancelHintTimer;

function faSfmClearQuestionTimers() {
  if (faSfmAutoAlertQTimeout !== null) {
    clearTimeout(faSfmAutoAlertQTimeout);
    faSfmAutoAlertQTimeout = null;
  }
  if (faSfmHintTimeout !== null) {
    clearTimeout(faSfmHintTimeout);
    faSfmHintTimeout = null;
  }
  if (faSfmAutoRevealTimeout !== null) {
    clearTimeout(faSfmAutoRevealTimeout);
    faSfmAutoRevealTimeout = null;
  }
}

function faSfmClearAnswerTimers() {
  if (faSfmAutoAlertATimeout !== null) {
    clearTimeout(faSfmAutoAlertATimeout);
    faSfmAutoAlertATimeout = null;
  }
  if (faSfmAutoActionTimeout !== null) {
    clearTimeout(faSfmAutoActionTimeout);
    faSfmAutoActionTimeout = null;
  }
}

function faSfmClearAlertQuestion() {
  faSfmClearQuestionTimers();
}

window.faSfmClearQuestionTimers = faSfmClearQuestionTimers;
window.faSfmClearAnswerTimers = faSfmClearAnswerTimers;

function faSfmSetAutoAlertQuestion(ms, sec) {
  faSfmClearAlertQuestion();
  faSfmAutoAlertQTimeout = setTimeout(function () {
    if (typeof pycmd !== "undefined") {
      pycmd("fa_sfm:alert_question:" + sec);
    }
  }, ms);
}

function faSfmSetAutoAlertAnswer(ms, sec, showCountdown) {
  // Ensure any question alert timeout is strictly canceled
  faSfmClearAlertQuestion();
  if (faSfmAutoAlertATimeout !== null) {
    clearTimeout(faSfmAutoAlertATimeout);
  }
  faSfmAutoAlertATimeout = setTimeout(function () {
    if (typeof pycmd !== "undefined") {
      pycmd("fa_sfm:alert_answer:" + sec);
    }
  }, ms);

  if (showCountdown && faSfmCurrentAction === null) {
    var label = window.faSfmLabelReading || "Lecture";
    faSfmSetCurrentTimer(faSfmAutoAlertATimeout, label, ms);
  }
}

function faSfmSetQuestionTimers(hintMs, revealMs) {
  faSfmReset();
  if (faSfmHintTimeout !== null) {
    clearTimeout(faSfmHintTimeout);
    faSfmHintTimeout = null;
  }
  if (faSfmAutoRevealTimeout !== null) {
    clearTimeout(faSfmAutoRevealTimeout);
    faSfmAutoRevealTimeout = null;
  }

  var hMs = hintMs && hintMs > 0 ? hintMs : 0;
  var rMs = revealMs && revealMs > 0 ? revealMs : 0;
  var revealStart = Date.now();
  faSfmRevealStart = revealStart;
  faSfmRevealMs = rMs;

  if (rMs > 0) {
    faSfmAutoRevealTimeout = setTimeout(function () {
      faSfmReset();
      faSfmAutoRevealTimeout = null;
      var timeNode = document.getElementById("faSfmTime");
      if (timeNode) {
        timeNode.textContent = "";
      }
      if (typeof pycmd !== "undefined") {
        pycmd("fa_sfm:auto_reveal");
      }
    }, rMs);
  }

  if (hMs > 0 && (rMs <= 0 || hMs < rMs)) {
    faSfmHintTimeout = setTimeout(function () {
      faSfmHintTimeout = null;
      if (typeof pycmd !== "undefined") {
        pycmd("fa_sfm:show_hint");
      }
      if (rMs > hMs && faSfmAutoRevealTimeout !== null) {
        var elapsed = Date.now() - revealStart;
        var remMs = Math.max(rMs - elapsed, 1000);
        var revLabel = window.faSfmLabelReveal || "Réponse";
        faSfmSetCurrentTimer(faSfmAutoRevealTimeout, revLabel, remMs);
      } else {
        faSfmReset();
        var timeNode = document.getElementById("faSfmTime");
        if (timeNode) {
          timeNode.textContent = window.faSfmLabelHint || "Indice";
        }
      }
    }, hMs);

    var hintLabel = window.faSfmLabelHint || "Indice";
    faSfmSetCurrentTimer(faSfmHintTimeout, hintLabel, hMs);
  } else if (rMs > 0) {
    var revealLabel = window.faSfmLabelReveal || "Réponse";
    faSfmSetCurrentTimer(faSfmAutoRevealTimeout, revealLabel, rMs);
  } else {
    var timeNode = document.getElementById("faSfmTime");
    if (timeNode) {
      timeNode.textContent = "";
    }
  }
}

window.faSfmSetQuestionTimers = faSfmSetQuestionTimers;

function faSfmSetAutoAction(ms, action) {
  faSfmReset();
  if (faSfmAutoActionTimeout !== null) {
    clearTimeout(faSfmAutoActionTimeout);
  }
  faSfmAutoActionTimeout = setTimeout(function () {
    if (typeof pycmd !== "undefined") {
      pycmd("fa_sfm:action:" + action);
    }
  }, ms);
  faSfmSetCurrentTimer(faSfmAutoActionTimeout, action, ms);
}

function faSfmHide() {
  var el = document.getElementById("faSfmControls");
  if (el) el.style.display = "none";
}

function faSfmShow() {
  var el = document.getElementById("faSfmControls");
  if (el) el.style.display = "";
}

function faSfmInitButton() {
  var existing = document.getElementById("faSfmControls");
  if (existing) {
    existing.remove();
  }
  if (!window.faSfmShowButton) {
    return;
  }
  var middle = document.getElementById("middle");
  if (!middle) {
    setTimeout(faSfmInitButton, 50);
    return;
  }

  var btnTitle = (window.faSfmLabelBtnTitle || "Plus de temps") + 
    (window.faSfmHotkey ? " (" + window.faSfmHotkey.toUpperCase() + ")" : "");
  var btnText = window.faSfmLabelBtnText || "Plus de temps";

  faSfmEnsureBottomStyles();

  var html = [
    '<td id="faSfmControls" align="center" valign="top" class="stat" style="display:none; padding: 0 4px;">',
    '<button class="fa-sfm-btn" title="' + btnTitle + '" onclick="faSfmClearCurrentTimeout(true);">',
    btnText,
    ' <span id="faSfmTime" class="stattxt" style="font-weight: bold; margin-left: 3px;"></span>',
    '</button>',
    '</td>'
  ].join('');

  middle.insertAdjacentHTML("afterend", html);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", faSfmInitButton);
} else {
  faSfmInitButton();
}
