// sidebar open / close on small screens
const menuButton = document.getElementById("menu-button");
const shade = document.getElementById("sidebar-shade");

function setMenu(open) {
  document.body.classList.toggle("sidebar-open", open);
  if (menuButton) {
    menuButton.setAttribute("aria-expanded", String(open));
  }
}

if (menuButton) {
  menuButton.addEventListener("click", function () {
    setMenu(!document.body.classList.contains("sidebar-open"));
  });
}
if (shade) {
  shade.addEventListener("click", function () {
    setMenu(false);
  });
}
document.addEventListener("keydown", function (event) {
  if (event.key === "Escape") setMenu(false);
});

// ask before deleting anything
document.querySelectorAll("form[data-confirm]").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });
});

// stop double clicks while a form is saving
document.querySelectorAll('form[method="post"]').forEach(function (form) {
  if (form.id === "assistant-form") return;

  form.addEventListener("submit", function (event) {
    if (event.defaultPrevented) return;

    const button = event.submitter;
    if (button) {
      button.dataset.originalText = button.textContent;
      button.textContent = "Saving…";
      button.disabled = true;
    }
  });
});

window.addEventListener("pageshow", function () {
  document.querySelectorAll("button[data-original-text]").forEach(function (button) {
    button.textContent = button.dataset.originalText;
    button.disabled = false;
    delete button.dataset.originalText;
  });
});

// running timer on the sessions page
document.querySelectorAll(".elapsed-time").forEach(function (timer) {
  const started = new Date(timer.dataset.start).getTime();

  function elapsedSeconds() {
    return Math.max(0, Math.floor((Date.now() - started) / 1000));
  }

  function updateTimer() {
    const seconds = elapsedSeconds();
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor(seconds / 60) % 60;
    const remainder = seconds % 60;

    const clock = [minutes, remainder]
      .map(function (n) { return String(n).padStart(2, "0"); })
      .join(":");

    timer.textContent = hours ? hours + ":" + clock : clock;
  }

  updateTimer();
  window.setInterval(updateTimer, 1000);

  const form = timer.closest("form");
  form.querySelector(".use-elapsed").addEventListener("click", function () {
    const minutes = Math.ceil(elapsedSeconds() / 60);
    form.elements.actual_minutes.value = Math.min(1440, Math.max(1, minutes));
  });
});

// charts
function chartData(id) {
  const el = document.getElementById(id);
  return el ? JSON.parse(el.textContent) : null;
}

if (window.Chart) {
  const weekly = chartData("weekly-data");
  const weeklyCanvas = document.getElementById("weekly-chart");

  if (weekly && weeklyCanvas) {
    new Chart(weeklyCanvas, {
      type: "bar",
      data: {
        labels: weekly.labels,
        datasets: [{
          label: "Study hours",
          data: weekly.values,
          backgroundColor: [
            "#6366f1", "#06b6d4", "#10b981", "#f59e0b",
            "#f97316", "#ec4899", "#a855f7"
          ],
          borderRadius: 8,
          maxBarThickness: 38
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          x: {
            grid: { display: false },
            border: { display: false },
            ticks: { color: "#64748b" }
          },
          y: {
            beginAtZero: true,
            suggestedMax: 2,
            grid: { color: "#e2e8f0" },
            border: { display: false },
            ticks: { color: "#64748b", maxTicksLimit: 5 }
          }
        }
      }
    });
  }

  const scores = chartData("score-data");
  const scoreCanvas = document.getElementById("score-chart");

  if (scores && scoreCanvas) {
    new Chart(scoreCanvas, {
      type: "line",
      data: {
        labels: scores.labels,
        datasets: [{
          label: "Practice score (%)",
          data: scores.values,
          borderColor: "#db2777",
          backgroundColor: "#fbcfe8",
          pointBackgroundColor: "#9333ea",
          pointBorderColor: "#ffffff",
          pointRadius: 5,
          fill: true,
          tension: 0.3
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: "#64748b" }
          },
          y: {
            min: 0,
            max: 100,
            grid: { color: "#e2e8f0" },
            ticks: { color: "#64748b" }
          }
        }
      }
    });
  }
}

// study assistant chat
const assistant = document.getElementById("assistant-form");
const log = document.getElementById("chat-log");

function bubble(label, text, className) {
  const box = document.createElement("div");
  box.className = "chat-bubble " + className;

  const title = document.createElement("strong");
  title.textContent = label;

  const body = document.createElement("p");
  body.textContent = text;

  box.append(title, body);
  log.append(box);
  log.scrollTop = log.scrollHeight;
  return body;
}

async function requestAnswer(data, timeout) {
  const controller = new AbortController();
  const timer = window.setTimeout(function () {
    controller.abort();
  }, timeout);

  try {
    const response = await fetch(assistant.action, {
      method: "POST",
      body: data,
      signal: controller.signal
    });
    if (!response.ok) {
      throw new Error("The assistant could not complete the request.");
    }
    return await response.json();
  } finally {
    window.clearTimeout(timer);
  }
}

if (assistant) {
  assistant.addEventListener("submit", async function (event) {
    event.preventDefault();

    const data = new FormData(assistant);
    const text = String(data.get("text") || "").trim();
    if (!text) return;

    bubble("You", text, "user-bubble");
    const reply = bubble("Study assistant", "Working on it…", "assistant-bubble");

    const button = assistant.querySelector("button[type=submit]");
    button.disabled = true;

    try {
      let result;
      let usedLocalFallback = false;

      try {
        result = await requestAnswer(data, data.has("use_ai") ? 25000 : 30000);
      } catch (error) {
        if (!data.has("use_ai")) throw error;

        // AI failed, try the local tools instead
        reply.textContent = "Trying local study tools…";
        data.delete("use_ai");
        result = await requestAnswer(data, 30000);
        usedLocalFallback = true;
      }

      reply.textContent = result.answer + "\n\nSource: " + result.source;
      const box = reply.parentElement;

      if (result.ai_fallback || usedLocalFallback) {
        const note = document.createElement("p");
        note.className = "assistant-note";
        note.textContent = "Generative AI was unavailable. Local NLP was used.";
        box.append(note);
      }

      if (result.key_terms && result.key_terms.length) {
        const terms = document.createElement("p");
        terms.className = "assistant-note";
        terms.textContent = "Key terms: " + result.key_terms.join(", ");
        box.append(terms);
      }

      if (result.related_topics && result.related_topics.length) {
        const related = document.createElement("div");
        related.className = "related-topics";

        const label = document.createElement("span");
        label.textContent = "Related syllabus topics";
        related.append(label);

        result.related_topics.forEach(function (topic) {
          const select = document.createElement("button");
          select.type = "button";
          select.className = "btn btn-secondary";
          select.textContent = topic.label;
          select.addEventListener("click", function () {
            assistant.elements.topic_id.value = String(topic.id);
            assistant.elements.text.focus();
          });
          related.append(select);
        });

        box.append(related);
      }

      if (assistant.elements.text.value.trim() === text) {
        assistant.elements.text.value = "";
      }
    } catch (error) {
      if (error.name === "AbortError") {
        reply.textContent = "The request took too long. Please try again. Your question is still in the box.";
      } else {
        reply.textContent = "Could not reach the study assistant. Check that the app is running and try again.";
      }
    } finally {
      button.disabled = false;
      log.scrollTop = log.scrollHeight;
    }
  });
}