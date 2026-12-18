"use strict";
var $ = function (s) {
  return document.querySelector(s);
};
var LS = function (k, v) {
  if (v === undefined) {
    return JSON.parse(localStorage.getItem("kb_" + k) || "null");
  }
  localStorage.setItem("kb_" + k, JSON.stringify(v));
};
var state = {
  verify: false,
  agent: false,
  obs: false,
  style: false,
  sound: true,
  busy: false,
  log: [],
  model: "auto",
  reason: 2,
  project: null,
};
var REASONS = ["Низкий", "Средний", "Высокий"];
var api = null,
  taskTimer = null,
  slashSel = 0;
var MDESC = {
  auto: "Автоподбор модели под задачу",
  "qwen3.7:9b": "Флагман: чат, документы, анализ",
  "qwen2.5-coder:7b": "Код, рефакторинг, отладка",
  "deepseek-coder:6.7b": "Код с длинным контекстом",
  "deepseek-r1:7b": "Рассуждения, математика, логика",
  "qwen3-vl:8b": "Сканы, фото, vision-разбор",
};
var PRESETS = [
  {
    name: "Tech & Code Hub",
    model: "qwen2.5-coder:7b",
    agent: true,
    desc: "код, репозитории, архитектура",
  },
  {
    name: "Методички",
    style: true,
    model: "qwen3.7:9b",
    desc: "обучающие материалы, стиль методичек",
  },
  {
    name: "Юрист",
    verify: true,
    model: "qwen3.7:9b",
    desc: "документы с проверкой по источникам",
  },
  {
    name: "Аналитик",
    model: "deepseek-r1:7b",
    desc: "рассуждения, таблицы, графики",
  },
];
var CMDS = [
  ["/docx", "Создай документ Word: "],
  ["/pdf", "Создай PDF: "],
  ["/xlsx", "Сделай таблицу Excel: "],
  ["/pptx", "Сделай презентацию: "],
  ["/md", "Создай markdown: "],
  ["/zip", "Упакуй в архив: "],
  ["/chart", "Построй график: "],
  ["/table", "Сделай таблицу: "],
  ["/svg", "SVG-макет: "],
  ["/research", "Глубокое исследование: "],
  ["/code", "Напиши код: "],
  ["/vision", "Проанализируй изображение: "],
  ["/obs", "Найди в Obsidian: "],
  ["/repo", "Проанализируй репозиторий: "],
];
var IDEAS = [
  "Составь методичку по Docker для новичка: 6 глав с примерами",
  "Спроектируй REST API для учёта багажа: схемы, таблицы, код",
  "Сделай таблицу сравнения 5 моделей LLM и график баллов",
  "Напиши договор оказания услуг и проверь по источникам",
  "Разбери мой репозиторий и предложи правки с бэкапами",
  "Сгенерируй презентацию на 8 слайдов про космос",
  "Построй график расходов за год из прикреплённого xlsx",
  "Составь контент-план на месяц для Telegram-канала",
  "Объясни по шагам, как настроить автозапуск службы в Windows",
  "Сделай SVG-макет лендинга в стиле хайтек и экспорт в Figma",
];
var mock = {
  state: async function () {
    return {
      models: [
        "qwen3.7:9b",
        "qwen2.5-coder:7b",
        "deepseek-r1:7b",
        "qwen3-vl:8b",
      ],
      model: "qwen3.7:9b",
      settings: {
        autostart: false,
        to_tray: true,
        sound: true,
        image_backend: "off",
      },
      history: [],
      files: [],
    };
  },
  attach: async function () {
    return ["methodichka.pdf"];
  },
  clear_files: async function () {
    return [];
  },
  _t: null,
  _o: null,
  start: async function (t, p, o) {
    mock._t = t;
    mock._o = o || {};
    return "demo";
  },
  poll: async function () {
    await new Promise(function (r) {
      setTimeout(r, 700);
    });
    if (mock._t === "obs") {
      return {
        status: "done",
        items: [{ name: "Ollama", text: "Локальный запуск моделей." }],
      };
    }
    if (mock._t === "gsearch") {
      return {
        status: "done",
        groups: {
          chats: [{ name: "текущий чат", snippet: "RAG — поиск…" }],
          obsidian: [],
          library: [],
          web: [],
        },
      };
    }
    if (mock._o && mock._o.agent) {
      return {
        status: "done",
        text: "Готово.",
        steps: ["now_time -> ok"],
        info: "Агент · шагов: 1",
      };
    }
    return {
      status: "done",
      text: "```python\ndef hello():\n    return 42\n```\nОтвет: демо-режим.",
      info: "Готово · demo",
    };
  },
  tasks: async function () {
    return [{ id: "1", title: "Демо", status: "done", info: "Готово" }];
  },
  skills: async function () {
    return [
      { name: "now_time", description: "дата и время", args: {} },
      {
        name: "text_stats",
        description: "статистика текста",
        args: { text: "str" },
      },
    ];
  },
  gsearch: async function () {
    return { chats: [], obsidian: [], library: [], web: [] };
  },
  chats: async function () {
    return ["chat_20261214_200000.md"];
  },
  new_chat: async function () {
    return [];
  },
  load_chat: async function () {
    return [];
  },
  rename_chat: async function (o, n) {
    return { name: n + ".md" };
  },
  delete_chat: async function () {
    return { ok: true };
  },
  export: async function () {
    return { path: "data/export/demo.md" };
  },
  export_chat: async function () {
    return { path: "data/export/chat.md" };
  },
  export_visual: async function () {
    return { path: "data/export/demo.svg" };
  },
  import_chat: async function () {
    return { count: 0 };
  },
  obsidian_save: async function () {
    return { path: "vault/Заметка.md" };
  },
  obsidian_search: async function () {
    return [{ name: "Ollama", text: "Локально." }];
  },
  set_settings: async function (s) {
    return s;
  },
  hide: async function () {},
};
function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
}
function toast(t) {
  var e = $("#toast");
  e.textContent = t;
  e.classList.add("on");
  setTimeout(function () {
    e.classList.remove("on");
  }, 2600);
}
function blip(f) {
  if (!state.sound) {
    return;
  }
  try {
    var c = new (window.AudioContext || window.webkitAudioContext)();
    var o = c.createOscillator(),
      g = c.createGain();
    o.frequency.value = f || 880;
    g.gain.setValueAtTime(0.05, c.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + 0.15);
    o.connect(g);
    g.connect(c.destination);
    o.start();
    o.stop(c.currentTime + 0.18);
  } catch (e) {}
}
function place(el, x, y) {
  el.style.left = Math.min(Math.max(8, x), innerWidth - 280) + "px";
  el.style.top = Math.min(Math.max(8, y), innerHeight - 90) + "px";
  el.classList.add("on");
}
function closeMenus() {
  document.querySelectorAll(".menu").forEach(function (m) {
    m.classList.remove("on");
  });
}
function chartSVG(sp) {
  var W = 620,
    H = 320,
    P = 46;
  var C = ["#4d9fff", "#6ee7ff", "#85e0a3", "#ffd166", "#e8ecf1", "#7d8791"];
  var L = sp.labels || [],
    S = sp.series || [{ name: "", values: [] }];
  var V = S.flatMap(function (s) {
    return s.values || [];
  }).filter(function (v) {
    return typeof v === "number";
  });
  var mx = Math.max.apply(null, V.concat([1])),
    mn = Math.min.apply(null, V.concat([0]));
  var X = function (i) {
    return P + (W - 62) * (L.length > 1 ? i / (L.length - 1) : 0.5);
  };
  var Y = function (v) {
    return 30 + (H - 76) * (1 - (v - mn) / (mx - mn || 1));
  };
  var s =
    '<svg viewBox="0 0 ' +
    W +
    " " +
    H +
    '" class="csvg"><text x="' +
    P +
    '" y="20" fill="currentColor" font-size="13">' +
    esc(sp.title || "") +
    "</text>";
  if (sp.type === "pie") {
    var tot =
      V.reduce(function (a, b) {
        return a + b;
      }, 0) || 1;
    var a0 = -Math.PI / 2,
      cx = W / 2,
      cy = H / 2 + 6,
      R = Math.min(W - 62, H - 76) / 2;
    (S[0].values || []).forEach(function (v, i) {
      var a1 = a0 + (2 * Math.PI * v) / tot;
      s +=
        '<path d="M' +
        cx +
        " " +
        cy +
        " L" +
        (cx + R * Math.cos(a0)).toFixed(1) +
        " " +
        (cy + R * Math.sin(a0)).toFixed(1) +
        " A" +
        R +
        " " +
        R +
        " 0 " +
        (a1 - a0 > Math.PI ? 1 : 0) +
        " 1 " +
        (cx + R * Math.cos(a1)).toFixed(1) +
        " " +
        (cy + R * Math.sin(a1)).toFixed(1) +
        ' Z" fill="' +
        C[i % 6] +
        '" opacity=".9"/>';
      a0 = a1;
    });
    L.forEach(function (l, i) {
      s +=
        '<text x="' +
        (P + i * 90) +
        '" y="' +
        (H - 6) +
        '" fill="' +
        C[i % 6] +
        '" font-size="11">' +
        esc(l) +
        "</text>";
    });
  } else {
    s +=
      '<line x1="' +
      P +
      '" y1="' +
      Y(0) +
      '" x2="' +
      (W - 16) +
      '" y2="' +
      Y(0) +
      '" stroke="currentColor" opacity=".3"/>';
    S.forEach(function (se, si) {
      var v = se.values || [],
        c = C[si % 6];
      if (sp.type === "bar") {
        var bw = ((W - 62) / Math.max(L.length, 1) / S.length) * 0.8;
        v.forEach(function (val, i) {
          var bx =
            P +
            ((W - 62) * (i + 0.5)) / L.length -
            (bw * S.length) / 2 +
            si * bw;
          s +=
            '<rect x="' +
            bx.toFixed(1) +
            '" y="' +
            Y(Math.max(val, 0)).toFixed(1) +
            '" width="' +
            bw.toFixed(1) +
            '" height="' +
            Math.abs(Y(val) - Y(0)).toFixed(1) +
            '" fill="' +
            c +
            '"/>';
        });
      } else if (sp.type === "scatter") {
        v.forEach(function (val, i) {
          s +=
            '<circle cx="' +
            X(i) +
            '" cy="' +
            Y(val) +
            '" r="4" fill="' +
            c +
            '"/>';
        });
      } else {
        var d = "";
        v.forEach(function (val, i) {
          d += (i ? "L" : "M") + X(i) + " " + Y(val) + " ";
        });
        s +=
          '<path d="' +
          d +
          '" fill="none" stroke="' +
          c +
          '" stroke-width="2"/>';
        v.forEach(function (val, i) {
          s +=
            '<circle cx="' +
            X(i) +
            '" cy="' +
            Y(val) +
            '" r="3" fill="' +
            c +
            '"/>';
        });
      }
    });
    L.forEach(function (l, i) {
      s +=
        '<text x="' +
        X(i) +
        '" y="' +
        (H - 8) +
        '" fill="currentColor" opacity=".6" font-size="10" text-anchor="middle">' +
        esc(l) +
        "</text>";
    });
  }
  return s + "</svg>";
}
function drawingSVG(sp) {
  var W = sp.width || 640,
    H = sp.height || 360;
  var s =
    '<svg viewBox="0 0 ' +
    W +
    " " +
    H +
    '" class="csvg"><rect width="' +
    W +
    '" height="' +
    H +
    '" fill="' +
    (sp.bg || "none") +
    '"/>';
  (sp.items || []).forEach(function (it) {
    if (it.type === "rect") {
      s +=
        '<rect x="' +
        it.x +
        '" y="' +
        it.y +
        '" width="' +
        it.w +
        '" height="' +
        it.h +
        '" rx="' +
        (it.r || 0) +
        '" fill="' +
        (it.fill || "#4d9fff") +
        '"/>';
    } else if (it.type === "circle") {
      s +=
        '<circle cx="' +
        it.cx +
        '" cy="' +
        it.cy +
        '" r="' +
        it.r +
        '" fill="' +
        (it.fill || "#6ee7ff") +
        '"/>';
    } else if (it.type === "line") {
      s +=
        '<line x1="' +
        it.x1 +
        '" y1="' +
        it.y1 +
        '" x2="' +
        it.x2 +
        '" y2="' +
        it.y2 +
        '" stroke="' +
        (it.stroke || "currentColor") +
        '" stroke-width="2"/>';
    } else if (it.type === "text") {
      s +=
        '<text x="' +
        it.x +
        '" y="' +
        it.y +
        '" font-size="' +
        (it.size || 14) +
        '" fill="' +
        (it.fill || "currentColor") +
        '">' +
        esc(it.text || "") +
        "</text>";
    }
  });
  return s + "</svg>";
}
function tableHTML(sp) {
  var c = function (r) {
    return r
      .map(function (x) {
        return "<td>" + esc(x) + "</td>";
      })
      .join("");
  };
  return (
    '<table class="mtab"><thead><tr>' +
    (sp.header || [])
      .map(function (h) {
        return "<th>" + esc(h) + "</th>";
      })
      .join("") +
    "</tr></thead><tbody>" +
    (sp.rows || [])
      .map(function (r) {
        return "<tr>" + c(r) + "</tr>";
      })
      .join("") +
    "</tbody></table>"
  );
}
function hl(code) {
  var h = esc(code);
  h = h.replace(/(#[^\n]*|\/\/[^\n]*)/g, '<span class="com">$1</span>');
  h = h.replace(/("[^"\n]*"|'[^'\n]*')/g, '<span class="str">$1</span>');
  h = h.replace(
    /\b(def|class|return|if|elif|else|for|while|import|from|as|with|try|except|finally|raise|lambda|yield|pass|break|continue|and|or|not|in|is|None|True|False|function|const|let|var|new|async|await|public|private|static|void|int|string|bool|select|where|join)\b/g,
    '<span class="kw">$1</span>',
  );
  h = h.replace(/\b(\d+(?:\.\d+)?)\b/g, '<span class="num">$1</span>');
  return h;
}
function inline(t) {
  var h = esc(t);
  h = h.replace(/((?:^\|.+\|$\n?)+)/gm, function (b) {
    var rows = b
      .trim()
      .split("\n")
      .filter(function (r) {
        return !/^[\|\s:\-]+$/.test(r);
      });
    if (!rows.length) {
      return b;
    }
    var cells = function (r) {
      return r
        .split("|")
        .slice(1, -1)
        .map(function (x) {
          return x.trim();
        });
    };
    return (
      '<table class="mtab"><thead><tr>' +
      cells(rows[0])
        .map(function (x) {
          return "<th>" + esc(x) + "</th>";
        })
        .join("") +
      "</tr></thead><tbody>" +
      rows
        .slice(1)
        .map(function (r) {
          return (
            "<tr>" +
            cells(r)
              .map(function (x) {
                return "<td>" + esc(x) + "</td>";
              })
              .join("") +
            "</tr>"
          );
        })
        .join("") +
      "</tbody></table>"
    );
  });
  h = h
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^## (.+)$/gm, "<h2>$1</h2>")
    .replace(/^# (.+)$/gm, "<h1>$1</h1>");
  h = h.replace(/^[-*] (.+)$/gm, "<li>$1</li>");
  h = h.replace(/(?:<li>[\s\S]*?<\/li>(?:\n|$)?)+/g, function (s) {
    return "<ul>" + s.replace(/\n/g, "") + "</ul>";
  });
  h = h
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
  h = h.replace(/\n/g, "<br>");
  h = h
    .replace(/<br>(<\/?(?:h[123]|ul|table))/g, "$1")
    .replace(/(<\/(?:h[123]|ul|table)>)<br>/g, "$1");
  return h;
}
function textBlock(t) {
  var out = "",
    re = /```(\w*)[ \t]*\n([\s\S]*?)```/g,
    last = 0,
    m;
  while ((m = re.exec(t))) {
    out += inline(t.slice(last, m.index));
    var id = "c" + Math.random().toString(36).slice(2, 8);
    window.__code = window.__code || {};
    window.__code[id] = m[2];
    out +=
      '<div class="code"><button class="cp" data-c="' +
      id +
      '">copy</button>' +
      hl(m[2]) +
      "</div>";
    last = re.lastIndex;
  }
  return out + inline(t.slice(last));
}
function visualBlock(kind, sp) {
  var id = "v" + Math.random().toString(36).slice(2, 8);
  window.__vis = window.__vis || {};
  window.__visK = window.__visK || {};
  window.__vis[id] = sp;
  window.__visK[id] = kind;
  var inner =
    kind === "chart"
      ? chartSVG(sp)
      : kind === "drawing"
        ? drawingSVG(sp)
        : tableHTML(sp);
  var b = "";
  if (kind === "chart") {
    b +=
      '<button class="btn ghost" style="padding:3px 9px;font-size:11px" data-v="' +
      id +
      '" data-f="PNG">PNG</button><button class="btn ghost" style="padding:3px 9px;font-size:11px" data-v="' +
      id +
      '" data-f="SVG">SVG</button>';
  }
  if (kind === "table") {
    b +=
      '<button class="btn ghost" style="padding:3px 9px;font-size:11px" data-v="' +
      id +
      '" data-f="XLSX">XLSX</button><button class="btn ghost" style="padding:3px 9px;font-size:11px" data-v="' +
      id +
      '" data-f="MD">MD</button>';
  }
  if (kind === "drawing") {
    b +=
      '<button class="btn ghost" style="padding:3px 9px;font-size:11px" data-v="' +
      id +
      '" data-f="SVG">SVG</button>';
  }
  return (
    '<div class="vis">' +
    inner +
    '<div style="display:flex;gap:6px;margin-top:8px">' +
    b +
    "</div></div>"
  );
}
function renderRich(t) {
  var re = /```(chart|table|drawing)\s*(\{[\s\S]*?\})\s*```/g;
  var out = "",
    last = 0,
    m;
  while ((m = re.exec(t))) {
    out += textBlock(t.slice(last, m.index));
    var sp = null;
    try {
      sp = JSON.parse(m[2]);
    } catch (e) {
      sp = null;
    }
    if (sp) {
      out += visualBlock(m[1], sp);
    }
    last = re.lastIndex;
  }
  return out + textBlock(t.slice(last));
}
function copyText(t) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(t);
    return;
  }
  var ta = document.createElement("textarea");
  ta.value = t;
  document.body.appendChild(ta);
  ta.select();
  document.execCommand("copy");
  ta.remove();
}
function showChat(on) {
  $("#hero").hidden = on;
  $("#chatView").hidden = !on;
  (on ? $("#dock") : $("#heroComposer")).appendChild($("#composer"));
}
function addMsg(role, text, meta) {
  showChat(true);
  var d = document.createElement("div");
  d.className = "msg " + role;
  d.dataset.i = state.log.length;
  state.log.push({ role: role, text: text });
  var bub = document.createElement("div");
  bub.className = "bub";
  bub.innerHTML =
    (meta ? '<div class="meta">' + meta + "</div>" : "") +
    (role === "a"
      ? '<div class="mtxt">' + renderRich(text) + "</div>"
      : esc(text).replace(/\n/g, "<br>"));
  d.appendChild(bub);
  var act = document.createElement("div");
  act.className = "mact";
  var mk = function (t, fn, tt) {
    var b = document.createElement("button");
    b.textContent = t;
    b.title = tt || "";
    b.onclick = fn;
    return b;
  };
  act.append(
    mk("⧉", function () {
      copyText(text);
      toast("Скопировано");
    }),
  );
  if (role === "u") {
    act.append(
      mk("✎", function () {
        $("#prompt").value = text;
        $("#prompt").focus();
      }),
    );
    act.append(
      mk("↻", function () {
        sendText(text, true);
      }),
    );
  } else {
    act.append(
      mk(
        "🔄",
        function () {
          var j = +d.dataset.i;
          while (j >= 0 && state.log[j].role !== "u") {
            j--;
          }
          if (j < 0) {
            toast("Нет запроса");
            return;
          }
          d.remove();
          sendText(state.log[j].text, false);
        },
        "Перегенерировать",
      ),
    );
  }
  act.append(
    mk("🗑", function () {
      d.remove();
    }),
  );
  d.appendChild(act);
  $("#msgs").appendChild(d);
  $("#msgs").scrollTop = 1e9;
  return d;
}
function renderFiles(fs) {
  $("#fileChips").innerHTML = fs
    .map(function (f) {
      return '<span class="filechip">📎 ' + esc(f) + "</span>";
    })
    .join("");
}
async function waitJob(id, onPart) {
  var r = await api.poll(id);
  while (r.status === "running") {
    if (onPart && r.partial) {
      onPart(r.partial);
    }
    await new Promise(function (s) {
      setTimeout(s, 250);
    });
    r = await api.poll(id);
  }
  return r;
}
async function sendText(p, addUser) {
  if (!p || state.busy) {
    return;
  }
  state.busy = true;
  $("#send").disabled = true;
  if (addUser) {
    addMsg("u", p);
  }
  $("#prompt").value = "";
  blip(660);
  var th = document.createElement("div");
  th.className = "msg a";
  th.innerHTML =
    '<div class="bub thinking"><div class="dots"><i></i><i></i><i></i></div><span class="thtxt">размышляю…</span></div>';
  showChat(true);
  $("#msgs").appendChild(th);
  $("#msgs").scrollTop = 1e9;
  var id = await api.start("ask", p, {
    verify: state.verify,
    agent: state.agent,
    obs: state.obs,
    style: state.style,
    model: state.model,
    reason: REASONS[state.reason],
  });
  var r = await waitJob(id, function (part) {
    var b = th.querySelector(".bub");
    b.className = "bub";
    b.innerHTML =
      '<div class="mtxt streamtxt">' +
      esc(part) +
      '<span class="cursor"></span></div>';
    $("#msgs").scrollTop = 1e9;
  });
  th.remove();
  state.busy = false;
  $("#send").disabled = false;
  if (r.error) {
    addMsg("a", "Ошибка: " + r.error);
    blip(220);
    toast(r.error);
    return;
  }
  var node = addMsg("a", r.text, r.info);
  if (r.image_b64) {
    var img = document.createElement("img");
    img.src = "data:image/png;base64," + r.image_b64;
    node.querySelector(".bub").appendChild(img);
  }
  if (r.steps) {
    toast("Агент: шагов " + r.steps.length);
  }
  blip(1320);
  toast(r.info || "Готово");
}
async function send() {
  var p = $("#prompt").value.trim();
  if ($("#slash").classList.contains("on")) {
    pickSlash(slashSel);
    return;
  }
  if (!p || state.busy) {
    return;
  }
  sendText(p, true);
}
async function renderChats(filter) {
  filter = filter || "";
  var all = await api.chats();
  var pins = LS("pins") || [];
  var f = function (n) {
    return n.toLowerCase().includes(filter.toLowerCase());
  };
  var row = function (n) {
    var base = n.replace(/\.md$/, "");
    return (
      '<div class="crow-i" data-c="' +
      esc(n) +
      '"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1">' +
      esc(base) +
      "</span>" +
      '<span class="acts"><button data-pin="' +
      esc(n) +
      '" title="Закрепить">✦</button><button data-rn="' +
      esc(n) +
      '" title="Переименовать">✎</button><button data-del="' +
      esc(n) +
      '" title="Удалить">🗑</button></span></div>'
    );
  };
  $("#pinList").innerHTML =
    all
      .filter(function (n) {
        return pins.includes(n) && f(n);
      })
      .map(row)
      .join("") ||
    '<div style="color:var(--mut);font-size:11px;padding:2px 10px 6px">нет закреплённых</div>';
  $("#chatList").innerHTML =
    all
      .filter(function (n) {
        return !pins.includes(n) && f(n);
      })
      .map(row)
      .join("") ||
    '<div style="color:var(--mut);font-size:11px;padding:2px 10px 6px">пусто</div>';
  document.querySelectorAll("[data-c]").forEach(function (b) {
    b.onclick = function (e) {
      if (e.target.closest(".acts")) {
        return;
      }
      loadChat(b.dataset.c);
    };
  });
  document.querySelectorAll("[data-pin]").forEach(function (b) {
    b.onclick = function (e) {
      e.stopPropagation();
      var n = b.dataset.pin;
      var pins2 = LS("pins") || [];
      pins2 = pins2.includes(n)
        ? pins2.filter(function (x) {
            return x !== n;
          })
        : pins2.concat(n);
      LS("pins", pins2);
      renderChats($("#chatF").value);
    };
  });
  document.querySelectorAll("[data-rn]").forEach(function (b) {
    b.onclick = function (e) {
      e.stopPropagation();
      var nn = prompt("Новое имя:", b.dataset.rn);
      if (!nn) {
        return;
      }
      api.rename_chat(b.dataset.rn, nn).then(function (r) {
        toast(r.name || r.error);
        renderChats($("#chatF").value);
      });
    };
  });
  document.querySelectorAll("[data-del]").forEach(function (b) {
    b.onclick = function (e) {
      e.stopPropagation();
      if (!confirm("Удалить чат?")) {
        return;
      }
      api.delete_chat(b.dataset.del).then(function () {
        renderChats($("#chatF").value);
      });
    };
  });
}
async function loadChat(n) {
  var pairs = await api.load_chat(n);
  $("#msgs").innerHTML = "";
  state.log = [];
  showChat(true);
  pairs.forEach(function (pa) {
    addMsg("u", pa[0]);
    addMsg("a", pa[1]);
  });
  toast("Чат загружен");
}
function renderProjects() {
  var custom = LS("projects") || [];
  var all = PRESETS.concat(custom);
  $("#projList").innerHTML =
    all
      .map(function (p) {
        return (
          '<div class="crow-i' +
          (state.project === p.name ? " on" : "") +
          '" data-p="' +
          esc(p.name) +
          '"><span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' +
          esc(p.name) +
          "</span>" +
          (state.project === p.name ? '<span class="dot"></span>' : "") +
          "</div>"
        );
      })
      .join("") +
    '<div class="crow-i" data-p="__new" style="color:var(--mut)">＋ Новый проект</div>';
  document.querySelectorAll("#projList [data-p]").forEach(function (b) {
    b.onclick = function () {
      if (b.dataset.p === "__new") {
        newProject();
        return;
      }
      applyPreset(
        all.find(function (x) {
          return x.name === b.dataset.p;
        }),
      );
    };
  });
  $("#projMenu").innerHTML =
    all
      .map(function (p) {
        return (
          '<button data-pm="' +
          esc(p.name) +
          '">' +
          esc(p.name) +
          '<span class="desc">' +
          esc(p.desc || "") +
          "</span></button>"
        );
      })
      .join("") +
    '<div class="grp"></div><button data-pm="__new">＋ Новый проект</button>';
  document.querySelectorAll("[data-pm]").forEach(function (b) {
    b.onclick = function () {
      closeMenus();
      if (b.dataset.pm === "__new") {
        newProject();
        return;
      }
      applyPreset(
        all.find(function (x) {
          return x.name === b.dataset.pm;
        }),
      );
    };
  });
}
function applyPreset(p) {
  if (!p) {
    return;
  }
  state.project = p.name;
  state.verify = !!p.verify;
  state.style = !!p.style;
  state.agent = !!p.agent;
  state.obs = !!p.obs;
  if (p.model) {
    state.model = p.model;
  }
  syncToggles();
  syncModelLbl();
  renderProjects();
  newChat();
  toast("Проект: " + p.name);
}
function newProject() {
  var name = prompt("Название проекта:");
  if (!name) {
    return;
  }
  var model = prompt("Модель (пусто = авто):", "") || "auto";
  var custom = LS("projects") || [];
  custom.push({ name: name, model: model, desc: "пользовательский" });
  LS("projects", custom);
  renderProjects();
  applyPreset(custom[custom.length - 1]);
}
function newChat() {
  $("#msgs").innerHTML = "";
  state.log = [];
  showChat(false);
  $("#prompt").value = "";
}
function syncToggles() {
  [
    ["#tVerify", "verify"],
    ["#tObs", "obs"],
    ["#tStyle", "style"],
    ["#tAgent", "agent"],
  ].forEach(function (pr) {
    $(pr[0]).classList.toggle("on", state[pr[1]]);
  });
}
function syncModelLbl() {
  $("#modelLbl").textContent =
    state.model === "auto" ? "Авто" : state.model.split(":")[0];
  $("#reasonLbl").textContent = "· " + REASONS[state.reason];
}
function openR(name) {
  $("#rdrawer").classList.add("on");
  document.querySelectorAll("[data-rd]").forEach(function (b) {
    b.classList.toggle("on", b.dataset.rd === name);
  });
  var T = {
    tasks: "Центр задач",
    plugins: "Плагины и навыки",
    inspo: "Вдохновение",
    obs: "Obsidian",
    set: "Настройки",
  };
  $("#rtitle").textContent = T[name] || "";
  clearInterval(taskTimer);
  if (name === "tasks") {
    renderTasks();
    renderSkills();
    taskTimer = setInterval(renderTasks, 1500);
    return;
  }
  if (name === "plugins") {
    api.skills().then(function (ss) {
      $("#rbody").innerHTML =
        ss
          .map(function (s) {
            return (
              '<div class="task"><b style="font-family:JetBrains Mono;color:var(--acc2)">' +
              esc(s.name) +
              "</b><small style='display:block;color:var(--mut);margin-top:3px'>" +
              esc(s.description) +
              "</small></div>"
            );
          })
          .join("") || "<small>нет плагинов</small>";
    });
    return;
  }
  if (name === "inspo") {
    $("#rbody").innerHTML = IDEAS.map(function (i) {
      return '<div class="idea">' + esc(i) + "</div>";
    }).join("");
    Array.from($("#rbody").children).forEach(function (el, i) {
      el.onclick = function () {
        $("#prompt").value = IDEAS[i];
        $("#prompt").focus();
        $("#rdrawer").classList.remove("on");
      };
    });
    return;
  }
  if (name === "obs") {
    $("#rbody").innerHTML =
      '<div class="row"><input type="text" id="spQ" placeholder="запрос…"><button class="btn ghost" id="spGo">Найти</button></div><div id="spRes"></div><div class="row" style="margin-top:10px"><select id="spKind"><option>Заметка</option><option>Ссылка</option><option>Книга</option></select><button class="btn" id="spSave">Сохранить ответ</button></div>';
    $("#spGo").onclick = async function () {
      toast("Ищу в Obsidian…");
      var id = await api.start("obs", $("#spQ").value);
      var r = await waitJob(id);
      var it = r.items || [];
      $("#spRes").innerHTML = r.error
        ? '<small style="color:var(--err)">' + esc(r.error) + "</small>"
        : it
            .map(function (n) {
              return (
                '<div class="src"><b>' +
                esc(n.name) +
                "</b><small>" +
                esc(n.text) +
                "</small></div>"
              );
            })
            .join("") || "<small>ничего</small>";
    };
    $("#spSave").onclick = async function () {
      var r = await api.obsidian_save($("#spKind").value);
      toast(r.path || r.error);
    };
    return;
  }
  if (name === "set") {
    $("#rbody").innerHTML =
      '<label class="tglbox"><input type="checkbox" id="sAuto"> Автозапуск с Windows</label><label class="tglbox"><input type="checkbox" id="sTray"> В трей при закрытии</label><label class="tglbox"><input type="checkbox" id="sSound"> Звуковые сигналы</label><div class="ssec" style="padding-left:0">Изображения</div><select id="sImg" style="width:100%"><option value="off">выключено</option><option value="a1111">локально A1111</option><option value="openai">облако</option></select>';
    var save = async function () {
      state.sound = $("#sSound").checked;
      await api.set_settings({
        autostart: $("#sAuto").checked,
        to_tray: $("#sTray").checked,
        sound: $("#sSound").checked,
        image_backend: $("#sImg").value,
      });
    };
    ["sAuto", "sTray", "sSound"].forEach(function (id) {
      $(id).onchange = save;
    });
    $("#sImg").onchange = async function () {
      await api.set_settings({ image_backend: $("#sImg").value });
      toast("Бэкенд: " + $("#sImg").value);
    };
  }
}
async function renderTasks() {
  if (!$("#rdrawer").classList.contains("on")) {
    return;
  }
  var ts = await api.tasks();
  $("#rbody").innerHTML =
    '<div class="ssec" style="padding-left:0">Задачи</div>' +
    ts
      .map(function (t) {
        return (
          '<div class="task"><span class="st ' +
          t.status +
          '">' +
          t.status +
          "</span> · " +
          esc(t.title || "") +
          (t.info
            ? "<small style='display:block;color:var(--mut)'>" +
              esc(t.info) +
              "</small>"
            : "") +
          (t.error
            ? "<small style='display:block;color:var(--err)'>" +
              esc(t.error) +
              "</small>"
            : "") +
          "</div>"
        );
      })
      .join("") +
    '<div id="skillBox"></div>';
}
async function renderSkills() {
  var ss = await api.skills();
  var box = $("#skillBox");
  if (!box) {
    return;
  }
  box.innerHTML =
    '<div class="ssec" style="padding-left:0">Навыки</div>' +
    ss
      .map(function (s) {
        return (
          '<div class="task"><b style="font-family:JetBrains Mono;color:var(--acc2)">' +
          esc(s.name) +
          "</b><small style='display:block;color:var(--mut);margin-top:3px'>" +
          esc(s.description) +
          "</small></div>"
        );
      })
      .join("");
}
function slashList() {
  var q = $("#prompt").value.slice(1).toLowerCase();
  var cmds = CMDS.filter(function (c) {
    return c[0].slice(1).includes(q);
  }).map(function (c) {
    return { k: c[0], d: "шаблон: " + c[1] };
  });
  var skills = (window.__skills || [])
    .filter(function (s) {
      return s.name.includes(q);
    })
    .map(function (s) {
      return { k: "/" + s.name, d: "навык: " + s.description };
    });
  return cmds.concat(skills);
}
function drawSlash() {
  var list = slashList();
  slashSel = Math.min(slashSel, Math.max(list.length - 1, 0));
  if (!$("#prompt").value.startsWith("/") || !list.length) {
    $("#slash").classList.remove("on");
    return;
  }
  $("#slash").innerHTML = list
    .map(function (x, i) {
      return (
        '<div class="si' +
        (i === slashSel ? " sel" : "") +
        '" data-s="' +
        i +
        '"><b>' +
        esc(x.k) +
        "</b><small>" +
        esc(x.d) +
        "</small></div>"
      );
    })
    .join("");
  $("#slash").classList.add("on");
  Array.from($("#slash").children).forEach(function (el, i) {
    el.onmousedown = function (e) {
      e.preventDefault();
      pickSlash(i);
    };
  });
}
function pickSlash(i) {
  var list = slashList();
  var x = list[i];
  if (!x) {
    return;
  }
  $("#slash").classList.remove("on");
  if (x.k === "/research") {
    state.verify = true;
    state.agent = true;
    syncToggles();
    $("#prompt").value = "Глубокое исследование: ";
  } else if (x.k === "/code") {
    state.model = "qwen2.5-coder:7b";
    syncModelLbl();
    $("#prompt").value = "Напиши код: ";
  } else if (x.k === "/obs") {
    state.obs = true;
    syncToggles();
    $("#prompt").value = "Найди в Obsidian: ";
  } else if (x.k === "/repo") {
    $("#prompt").value = "";
    startRepo();
  } else if (
    (window.__skills || []).some(function (s) {
      return "/" + s.name === x.k;
    })
  ) {
    $("#prompt").value = "Используй навык " + x.k.slice(1) + ": ";
  } else {
    var t = CMDS.find(function (c) {
      return c[0] === x.k;
    });
    $("#prompt").value = t ? t[1] : "";
  }
  $("#prompt").focus();
}
async function startRepo() {
  var id = await api.start(
    "repo",
    state.model === "auto" ? "qwen2.5-coder:7b" : state.model,
  );
  if (!id) {
    return;
  }
  toast("Анализ репозитория…");
  var r = await waitJob(id);
  if (r.error) {
    toast(r.error);
  } else {
    addMsg("a", r.text, r.info);
  }
}
$("#collapse").onclick = function () {
  $("#app").classList.toggle("col");
};
$("#navNew").onclick = function () {
  newChat();
  blip(760);
};
$("#navSlides").onclick = function () {
  $("#prompt").value = "Сделай презентацию (pptx) на тему: ";
  showChat(false);
  $("#prompt").focus();
};
$("#navMore").onclick = function (e) {
  e.stopPropagation();
  closeMenus();
  var r = e.currentTarget.getBoundingClientRect();
  place($("#moreMenu"), r.right + 8, r.top);
};
document.querySelectorAll("[data-rd]").forEach(function (b) {
  b.onclick = function () {
    openR(b.dataset.rd);
  };
});
$("#gear").onclick = function () {
  openR("set");
};
$("#plugBtn").onclick = function () {
  openR("plugins");
};
$("#rclose").onclick = function () {
  $("#rdrawer").classList.remove("on");
  clearInterval(taskTimer);
};
$("#chatFind").onclick = function () {
  var i = $("#chatF");
  i.style.display = i.style.display === "none" ? "block" : "none";
  if (i.style.display === "block") {
    i.focus();
  }
};
$("#chatF").oninput = function () {
  renderChats($("#chatF").value);
};
[
  ["#tVerify", "verify"],
  ["#tObs", "obs"],
  ["#tStyle", "style"],
  ["#tAgent", "agent"],
].forEach(function (pr) {
  $(pr[0]).onclick = function () {
    state[pr[1]] = !state[pr[1]];
    syncToggles();
    blip(980);
  };
});
$("#modelBtn").onclick = function (e) {
  e.stopPropagation();
  closeMenus();
  var r = e.currentTarget.getBoundingClientRect();
  var html = '<div class="grp">Модель</div>';
  html += ["auto"]
    .concat(window.__models || [])
    .map(function (m) {
      return (
        '<button data-mm="' +
        m +
        '">' +
        (m === "auto" ? "🤖 Авто" : esc(m)) +
        '<span class="desc">' +
        esc(MDESC[m] || "Локальная модель") +
        "</span></button>"
      );
    })
    .join("");
  html +=
    '<div class="grp">Интенсивность рассуждений</div><button id="reasonRow">' +
    REASONS[state.reason] +
    " <small>› цикл</small></button>";
  $("#modelMenu").innerHTML = html;
  place($("#modelMenu"), r.left - 40, r.top - 280);
  document.querySelectorAll("[data-mm]").forEach(function (b) {
    b.onclick = function () {
      state.model = b.dataset.mm;
      syncModelLbl();
      closeMenus();
      toast("Модель: " + b.dataset.mm);
    };
  });
  $("#reasonRow").onclick = function () {
    state.reason = (state.reason + 1) % 3;
    syncModelLbl();
    $("#reasonRow").innerHTML =
      REASONS[state.reason] + " <small>› цикл</small>";
  };
};
$("#projBtn").onclick = function (e) {
  e.stopPropagation();
  closeMenus();
  var r = e.currentTarget.getBoundingClientRect();
  place($("#projMenu"), r.left, r.top - 260);
};
$("#inspoBtn").onclick = function () {
  $("#prompt").value = IDEAS[Math.floor(Math.random() * IDEAS.length)];
  $("#prompt").focus();
};
$("#send").onclick = send;
$("#prompt").addEventListener("keydown", function (e) {
  var on = $("#slash").classList.contains("on");
  if (e.key === "ArrowDown" && on) {
    e.preventDefault();
    slashSel++;
    drawSlash();
  } else if (e.key === "ArrowUp" && on) {
    e.preventDefault();
    slashSel--;
    drawSlash();
  } else if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    send();
  } else if (e.key === "Escape") {
    $("#slash").classList.remove("on");
    closeMenus();
  }
});
$("#prompt").addEventListener("input", function () {
  var p = $("#prompt");
  p.style.height = "auto";
  p.style.height = Math.min(p.scrollHeight, 180) + "px";
  slashSel = 0;
  drawSlash();
});
$("#attach").onclick = async function () {
  renderFiles(await api.attach());
};
$("#mic").onclick = function () {
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    toast("Голос недоступен в этом окружении");
    return;
  }
  var r = new SR();
  r.lang = "ru-RU";
  r.onresult = function (e) {
    $("#prompt").value += e.results[0][0].transcript;
  };
  r.onerror = function () {
    toast("Микрофон: ошибка");
  };
  r.start();
  toast("Слушаю…");
};
$("#searchBtn").onclick = function () {
  $("#searchOverlay").classList.add("on");
  $("#gq").focus();
};
$("#gclose").onclick = function () {
  $("#searchOverlay").classList.remove("on");
};
$("#ggo").onclick = async function () {
  toast("Масштабный поиск…");
  var id = await api.start("gsearch", $("#gq").value, $("#gweb").checked);
  var r = await waitJob(id);
  var g = r.groups || {};
  var grp = function (t, arr) {
    if (!arr || !arr.length) {
      return "";
    }
    return (
      "<div class='ssec' style='padding-left:0'>" +
      t +
      "</div>" +
      arr
        .map(function (x) {
          return (
            '<div class="src"><b>' +
            esc(x.name) +
            "</b><small>" +
            esc(x.snippet) +
            "</small></div>"
          );
        })
        .join("")
    );
  };
  $("#gres").innerHTML =
    grp("Чаты", g.chats) +
      grp("Obsidian", g.obsidian) +
      grp("Методички", g.library) +
      grp("Интернет", g.web) || "<small>ничего не найдено</small>";
};
$("#exportBtn").onclick = function (e) {
  e.stopPropagation();
  closeMenus();
  var r = e.currentTarget.getBoundingClientRect();
  place($("#exportMenu"), r.right - 260, r.top - 340);
};
document.querySelectorAll("#exportMenu button").forEach(function (b) {
  b.onclick = async function () {
    closeMenus();
    var k = b.dataset.x;
    var r;
    if (k === "CHATMD") {
      r = await api.export_chat("md");
    } else if (k === "CHATTXT") {
      r = await api.export_chat("txt");
    } else {
      r = await api.export(k);
    }
    toast(r.path || r.error);
    blip(r.path ? 1400 : 240);
  };
});
document.querySelectorAll("#moreMenu button").forEach(function (b) {
  b.onclick = function () {
    closeMenus();
    var m = b.dataset.m;
    if (m === "set") {
      openR("set");
      return;
    }
    if (m === "research") {
      state.verify = true;
      state.agent = true;
      syncToggles();
      $("#prompt").value = "Глубокое исследование: ";
    }
    if (m === "app") {
      state.agent = true;
      state.model = "qwen2.5-coder:7b";
      syncToggles();
      syncModelLbl();
      $("#prompt").value = "Спроектируй и создай приложение: ";
    }
    if (m === "docs") {
      $("#prompt").value = "Создай документ (docx): ";
    }
    if (m === "tables") {
      $("#prompt").value = "Сделай таблицу (xlsx): ";
    }
    if (m === "design") {
      $("#prompt").value = "Сделай SVG-макет: ";
    }
    if (m === "code") {
      state.agent = true;
      state.model = "qwen2.5-coder:7b";
      syncToggles();
      syncModelLbl();
      $("#prompt").value = "Проанализируй репозиторий и предложи правки: ";
    }
    if (m === "work") {
      $("#prompt").value = "Оформи пакет офисных документов: ";
    }
    $("#prompt").focus();
  };
});
document.addEventListener("click", function (e) {
  if (
    !e.target.closest(".menu") &&
    !e.target.closest("#navMore") &&
    !e.target.closest("#modelBtn") &&
    !e.target.closest("#projBtn")
  ) {
    closeMenus();
  }
  var b = e.target.closest("[data-v]");
  if (b) {
    api
      .export_visual(
        window.__visK[b.dataset.v],
        JSON.stringify(window.__vis[b.dataset.v]),
        b.dataset.f,
      )
      .then(function (r) {
        toast(r.path || r.error);
        blip(r.path ? 1400 : 240);
      });
    return;
  }
  var c = e.target.closest(".cp[data-c]");
  if (c) {
    copyText((window.__code && window.__code[c.dataset.c]) || "");
    toast("Код скопирован");
  }
});
$("#bannerX").onclick = function () {
  $("#banner").style.display = "none";
};
var CHIPS = [
  ["⚗ Глубокое исследование", "research"],
  ["▤ Слайды", "slides"],
  ["⚒ Создать приложение", "app"],
  ["📄 Документы", "docs"],
  ["📊 Таблицы", "tables"],
  ["✏ Дизайн", "design"],
];
$("#chips").innerHTML = CHIPS.map(function (c, i) {
  return '<button class="chip" data-ch="' + i + '">' + c[0] + "</button>";
}).join("");
document.querySelectorAll("[data-ch]").forEach(function (b) {
  b.onclick = function () {
    var k = CHIPS[+b.dataset.ch][1];
    if (k === "slides") {
      $("#navSlides").onclick();
      return;
    }
    var m = document.querySelector('#moreMenu [data-m="' + k + '"]');
    if (m) {
      m.click();
    }
  };
});
function whenApi(cb) {
  if (window.pywebview && window.pywebview.api) {
    cb();
    return;
  }
  window.addEventListener("pywebviewready", cb, { once: true });
}
whenApi(async function init() {
  api = window.pywebview && window.pywebview.api ? window.pywebview.api : mock;
  var s = await api.state();
  window.__models = s.models;
  window.__skills = await api.skills();
  state.sound = s.settings.sound;
  $("#bannerTxt").innerHTML =
    "Локальный режим · <b>" +
    s.models.length +
    "</b> моделей доступно · Ollama активна";
  syncModelLbl();
  syncToggles();
  renderProjects();
  renderChats();
  renderFiles(s.files || []);
  if (s.history.length) {
    s.history.forEach(function (pa) {
      addMsg("u", pa[0]);
      addMsg("a", pa[1]);
    });
  } else {
    $("#heroComposer").appendChild($("#composer"));
    showChat(false);
  }
  if (!window.pywebview) {
    toast("Демо-режим браузера");
  }
});
