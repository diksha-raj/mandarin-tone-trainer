const state = { mode: "listen_tone", current: null, answered: false };

const els = {
  play: document.getElementById("play-btn"),
  hint: document.getElementById("hint"),
  reveal: document.getElementById("reveal"),
  options: document.getElementById("options"),
  feedback: document.getElementById("feedback"),
  next: document.getElementById("next-btn"),
  modeTone: document.getElementById("mode-tone"),
  modePinyin: document.getElementById("mode-pinyin"),
  statsBody: document.getElementById("stats-body"),
};

const TONE_ORDINAL = { 1: "1st", 2: "2nd", 3: "3rd", 4: "4th" };

// Small SVG stroke that echoes the shape of each pinyin tone mark.
function toneGlyph(tone) {
  const paths = {
    1: "M3,10 L21,10",
    2: "M3,16 Q11,16 21,4",
    3: "M3,5 Q8,17 12,17 Q16,17 21,4",
    4: "M3,4 L21,16",
    5: "M11,10 a1.6,1.6 0 1,0 0.1,0",
  };
  return `<svg viewBox="0 0 24 20"><path d="${paths[tone]}" stroke="currentColor" stroke-width="2.5" fill="none" stroke-linecap="round"/></svg>`;
}

function glyphsForOption(optionText, mode) {
  // For listen_tone options text is like "2-3"; for listen_pinyin it's numbered pinyin "ping2 guo3"
  let tones;
  if (mode === "listen_tone") {
    tones = optionText.split("-").map(Number);
  } else {
    tones = optionText.split(" ").map(tok => {
      const match = tok.match(/(\d)$/);
      return match ? Number(match[1]) : 5;
    });
  }
  return tones.map(toneGlyph).join("");
}

async function loadNext() {
  state.answered = false;
  els.feedback.textContent = "";
  els.feedback.className = "feedback";
  els.next.classList.remove("visible");
  els.reveal.innerHTML = "";
  els.hint.textContent = "Tap the seal to listen, then pick the tone";

  const res = await fetch(`/api/quiz/next?mode=${state.mode}`);
  const question = await res.json();
  state.current = question;

  els.options.innerHTML = "";
  question.options.forEach(opt => {
    const btn = document.createElement("button");
    btn.className = "option";
    btn.innerHTML = `${glyphsForOption(opt, state.mode)}<span>${opt}</span>`;
    btn.onclick = () => submitAnswer(opt, btn);
    els.options.appendChild(btn);
  });
}

async function playAudio() {
  if (!state.current) return;
  els.play.classList.add("playing");
  const audio = new Audio(state.current.audio_url);
  audio.play();
  audio.onended = () => els.play.classList.remove("playing");
}

async function submitAnswer(chosen, btnEl) {
  if (state.answered) return;
  state.answered = true;
  document.querySelectorAll(".option").forEach(b => (b.disabled = true));

  const res = await fetch("/api/quiz/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ word_id: state.current.word_id, mode: state.mode, chosen_answer: chosen }),
  });
  const result = await res.json();

  btnEl.classList.add(result.is_correct ? "correct" : "incorrect");
  if (!result.is_correct) {
    document.querySelectorAll(".option").forEach(b => {
      if (b.textContent.includes(result.correct_answer)) b.classList.add("correct");
    });
  }

  els.feedback.textContent = result.is_correct ? "Correct!" : "Not quite.";
  els.feedback.className = `feedback ${result.is_correct ? "correct" : "incorrect"}`;
  els.reveal.innerHTML = `
    <div class="hanzi">${result.hanzi}</div>
    <div class="pinyin">${result.pinyin}</div>
    <div class="english">${result.english}</div>`;
  els.next.classList.add("visible");

  refreshStats();
}

function renderStats(data) {
  if (!data.total_attempts) {
    els.statsBody.innerHTML = `<div class="empty-stats">Answer a few questions to see your stats here.</div>`;
    return;
  }

  let confusionHtml = "";
  const pairs = [];
  for (const [correct, chosenMap] of Object.entries(data.tone_confusion_matrix)) {
    for (const [chosen, count] of Object.entries(chosenMap)) {
      pairs.push({ correct, chosen, count });
    }
  }
  pairs.sort((a, b) => b.count - a.count);
  if (pairs.length) {
    confusionHtml = pairs
      .slice(0, 4)
      .map(p => `<span class="confusion-tag">${TONE_ORDINAL[p.correct] || p.correct} → heard as ${TONE_ORDINAL[p.chosen] || p.chosen} × ${p.count}</span>`)
      .join("");
  }

  let weakestHtml = "";
  if (data.weakest_words.length) {
    weakestHtml = data.weakest_words
      .slice(0, 5)
      .map(w => `<div class="stats-row"><span class="label">${w.hanzi} ${w.pinyin}</span><span class="value">${Math.round(w.accuracy * 100)}%</span></div>`)
      .join("");
  }

  els.statsBody.innerHTML = `
    <div class="stats-row"><span class="label">Attempts</span><span class="value">${data.total_attempts}</span></div>
    <div class="stats-row"><span class="label">Accuracy</span><span class="value">${Math.round(data.accuracy * 100)}%</span></div>
    ${confusionHtml ? `<div class="stats-row" style="display:block; padding-top:10px;"><span class="label">You mix up</span><div style="margin-top:6px;">${confusionHtml}</div></div>` : ""}
    ${weakestHtml ? `<div style="margin-top:6px;"><div class="label" style="font-size:12.5px; margin-bottom:2px;">Weakest words</div>${weakestHtml}</div>` : ""}
  `;
}

async function refreshStats() {
  const res = await fetch("/api/stats");
  renderStats(await res.json());
}

els.play.onclick = playAudio;
els.next.onclick = loadNext;
els.modeTone.onclick = () => switchMode("listen_tone");
els.modePinyin.onclick = () => switchMode("listen_pinyin");

function switchMode(mode) {
  state.mode = mode;
  els.modeTone.classList.toggle("active", mode === "listen_tone");
  els.modePinyin.classList.toggle("active", mode === "listen_pinyin");
  loadNext();
}

loadNext();
refreshStats();
