/* In-browser Python with Pyodide. Loads on the first Run click. */
(function () {
  var PY = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";
  var loading = null;
  function getPy() {
    if (loading) return loading;
    loading = new Promise(function (res, rej) {
      var s = document.createElement("script"); s.src = PY + "pyodide.js";
      s.onload = function () { window.loadPyodide({ indexURL: PY }).then(res, rej); };
      s.onerror = rej; document.head.appendChild(s);
    });
    return loading;
  }
  function norm(t) { return t.replace(/\r/g, "").split("\n").map(function (l) { return l.replace(/\s+$/, ""); }).join("\n").replace(/^\n+|\n+$/g, ""); }
  function friendly(msg) {
    var lines = String(msg).split("\n").filter(function (l) { return l.trim(); });
    var keep = [], seen = false;
    lines.forEach(function (l) {
      if (/File "<exec>"/.test(l)) { seen = true; keep.push(l.replace('File "<exec>", ', "")); return; }
      if (seen && !/^\s*File "\/lib\//.test(l)) keep.push(l);
    });
    return (keep.length ? keep : lines.slice(-1)).join("\n");
  }
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".runner").forEach(function (box) {
      var ta = box.querySelector("textarea"); if (!ta) return;
      var start = ta.value, expect = box.getAttribute("data-expect");
      ta.spellcheck = false; ta.setAttribute("aria-label", "Python code");
      ta.rows = Math.max(3, start.split("\n").length + 1);
      var bar = document.createElement("div"); bar.className = "bar";
      bar.innerHTML = '<button type="button" class="run">Run</button><button type="button" class="reset">Reset</button><span class="status"></span>';
      var out = document.createElement("pre"); out.className = "out"; out.setAttribute("aria-live", "polite"); out.textContent = "Output shows here.";
      var verdict = document.createElement("div"); verdict.className = "verdict"; verdict.hidden = true;
      box.appendChild(bar); box.appendChild(out); box.appendChild(verdict);
      var status = bar.querySelector(".status");
      ta.addEventListener("keydown", function (e) {
        if (e.key === "Tab" && !e.shiftKey) { e.preventDefault(); var a = ta.selectionStart; ta.value = ta.value.slice(0, a) + "    " + ta.value.slice(ta.selectionEnd); ta.selectionStart = ta.selectionEnd = a + 4; }
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
      });
      bar.querySelector(".reset").addEventListener("click", function () { ta.value = start; out.textContent = "Output shows here."; out.classList.remove("err"); verdict.hidden = true; });
      bar.querySelector(".run").addEventListener("click", run);
      function run() {
        status.textContent = loading ? "Running..." : "Loading Python (first run only)...";
        out.classList.remove("err"); verdict.hidden = true;
        getPy().then(function (py) {
          var buf = [];
          py.setStdout({ batched: function (s) { buf.push(s); } });
          py.setStderr({ batched: function (s) { buf.push(s); } });
          var g = py.toPy({});
          return py.runPythonAsync(ta.value, { globals: g }).then(function () {
            var text = buf.join("\n"); out.textContent = text || "(no output)"; status.textContent = "";
            if (expect !== null) {
              var ok = norm(text) === norm(expect.replace(/\\n/g, "\n"));
              verdict.hidden = false; verdict.className = "verdict " + (ok ? "ok" : "no");
              verdict.textContent = ok ? "That's right. Nice work." : "Not quite yet. Expected: " + expect.replace(/\\n/g, " / ");
            }
          }, function (err) {
            out.textContent = (buf.length ? buf.join("\n") + "\n" : "") + friendly(err.message); out.classList.add("err"); status.textContent = "";
          }).finally(function () { g.destroy && g.destroy(); });
        }, function () { status.textContent = "Python could not load. Check your connection and try again."; loading = null; });
      }
    });
  });
})();
