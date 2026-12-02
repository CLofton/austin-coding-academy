(function () {
  var C = window.ACA_CONFIG, COURSES = window.ACA_COURSES || [];
  var B = C.base || "";
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[m]; }); }
  function qs(k) { return new URLSearchParams(location.search).get(k); }
  function safeNext(n) { return n && n.indexOf(B + "/learn/") === 0 && n.indexOf("//") === -1 ? n.slice(B.length) : null; }
  function validEmail(e) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e); }
  function allLessons() { var out = []; COURSES.forEach(function (c) { c.lessons.forEach(function (l) { out.push({ course: c, lesson: l }); }); }); return out; }

  ACA.ready.then(function () {
    var auth = ACA.auth, user = auth.current();

    // Header account slot
    var slot = $("#nav-account");
    if (slot) {
      slot.innerHTML = user
        ? '<a href="' + B + '/account/">My progress</a>'
        : '<a href="' + B + '/login/">Log in</a>';
    }
    if (user) $$(".hide-when-in").forEach(function (el) { el.hidden = true; });
    $$(".show-when-in").forEach(function (el) { el.hidden = !user; });
    $$("[data-user-name]").forEach(function (el) { if (user) el.textContent = user.name || user.email; });

    // Google buttons only when the provider supports it
    $$(".google").forEach(function (b) {
      var or = b.nextElementSibling;
      if (!auth.supportsGoogle) { b.hidden = true; if (or && or.classList.contains("or")) or.hidden = true; return; }
      b.hidden = false;
      if (or && or.classList.contains("or")) or.hidden = false;
      b.addEventListener("click", function () { auth.google({ next: safeNext(qs("next")) }); });
    });

    // Sign up
    var su = $("#signup-form");
    if (su) {
      if (user) { var cont = ACA.getLast(); $("#signup-msg").innerHTML = 'You are signed in. <a href="' + (cont ? cont.href : B + C.firstLesson) + '">Keep learning</a>.'; }
      su.addEventListener("submit", function (e) {
        e.preventDefault();
        var name = su.name.value.trim(), email = su.email.value.trim(), msg = $("#signup-msg");
        if (!name) { msg.className = "msg err"; msg.textContent = "Please add your first name."; return; }
        if (!validEmail(email)) { msg.className = "msg err"; msg.textContent = "Please check your email address."; return; }
        var next = safeNext(qs("next"));
        msg.className = "msg"; msg.textContent = "Creating your account...";
        auth.signUp({ name: name, email: email, next: next }).then(function (r) {
          if (r.error) { msg.className = "msg err"; msg.textContent = /rate limit/i.test(r.error) ? "Lots of people are signing up right now. Please wait a few minutes and try again." : r.error; return; }
          if (r.pending) { msg.className = "msg ok"; msg.textContent = "Check your email. Click the link and your first lesson opens."; return; }
          location.href = B + (next || C.firstLesson) + "?welcome=1";
        });
      });
    }

    // Log in
    var li = $("#login-form");
    if (li) {
      li.addEventListener("submit", function (e) {
        e.preventDefault();
        var email = li.email.value.trim(), msg = $("#login-msg");
        if (!validEmail(email)) { msg.className = "msg err"; msg.textContent = "Please check your email address."; return; }
        auth.signIn({ email: email, next: safeNext(qs("next")) }).then(function (r) {
          if (r.error === "not_found") {
            msg.className = "msg err";
            msg.innerHTML = 'We could not find that email' + (C.auth.provider === "supabase" ? "" : " on this device") + '. <a href="' + B + '/signup/">Sign up free</a> to start.';
            return;
          }
          if (r.error) { msg.className = "msg err"; msg.textContent = /rate limit/i.test(r.error) ? "Lots of people are signing in right now. Please wait a few minutes and try again." : r.error; return; }
          if (r.pending) { msg.className = "msg ok"; msg.textContent = "Check your email for your sign-in link."; return; }
          var n = safeNext(qs("next")); location.href = n ? B + n : B + "/account/";
        });
      });
    }

    auth.loadProgress().then(function (prog) {
      // Checkmarks on course pages
      $$("[data-lesson-row]").forEach(function (li) {
        var done = !!prog[li.getAttribute("data-lesson-row")];
        li.classList.toggle("done", done);
        var number = $(".n", li);
        var status = $("[data-lesson-status]", li);
        if (done) {
          if (number) {
            if (!number.hasAttribute("data-lesson-number")) number.setAttribute("data-lesson-number", number.textContent);
            number.textContent = "✓";
          }
          if (!status) {
            status = document.createElement("span");
            status.className = "sr-only";
            status.setAttribute("data-lesson-status", "");
            status.textContent = "Completed";
            $("a", li).appendChild(status);
          }
        } else {
          if (number && number.hasAttribute("data-lesson-number")) number.textContent = number.getAttribute("data-lesson-number");
          if (status) status.remove();
        }
      });
      $$("[data-course-progress]").forEach(function (el) {
        var c = COURSES.filter(function (x) { return x.id === el.getAttribute("data-course-progress"); })[0]; if (!c) return;
        var d = c.lessons.filter(function (l) { return prog[c.id + "/" + l.slug]; }).length;
        el.innerHTML = '<div class="progressbar"><span style="width:' + Math.round(100 * d / c.lessons.length) + '%"></span></div><span class="meta">' + d + " of " + c.lessons.length + " done</span>";
      });

      // Lesson page
      var body = document.body, id = body.getAttribute("data-lesson-id");
      if (id) {
        ACA.setLast(id, location.pathname);
        var w = $("#welcome");
        if (w && qs("welcome") && user) { w.hidden = false; $("[data-user-name]", w).textContent = user.name || "there"; }
        var g = $("#guest"); if (g && !user) g.hidden = false;
        var btn = $("#complete"), dm = $("#done-msg");
        function paint(done) {
          if (!btn) return;
          btn.textContent = done ? "Completed" : "Mark complete";
          btn.classList.toggle("ghost", !!done);
          if (dm) dm.hidden = !done;
        }
        paint(!!prog[id]);
        if (btn) btn.addEventListener("click", function () {
          if (!auth.current()) { location.href = B + "/signup/?next=" + encodeURIComponent(location.pathname); return; }
          var now = !prog[id];
          auth.saveProgress(id, now).then(function (p) {
            prog = p; paint(!!prog[id]);
            var nx = $("#next-lesson"); if (now && nx) nx.focus();
          });
        });
      }

      // Account page
      var acct = $("#account");
      if (acct) {
        if (!user) { acct.innerHTML = '<p>You are not signed in.</p><p><a class="btn" href="' + B + '/signup/">Sign up and start learning</a> <a href="' + B + '/login/">Log in</a></p>'; return; }
        var list = allLessons(), next = null;
        for (var i = 0; i < list.length; i++) { if (!prog[list[i].course.id + "/" + list[i].lesson.slug]) { next = list[i]; break; } }
        var last = ACA.getLast();
        var h = "<p>Signed in as <strong>" + esc(user.name || "") + "</strong> (" + esc(user.email) + ").</p>";
        if (C.auth.provider !== "supabase") h += '<p class="note">Your progress is saved in this browser. Use the same browser to pick up where you left off.</p>';
        var go = last ? last.href : (next ? B + "/learn/" + next.course.id + "/" + next.lesson.slug + "/" : B + C.firstLesson);
        h += '<p><a class="btn" href="' + go + '">' + (last ? "Continue where you left off" : "Start lesson 1") + "</a></p>";
        var accountCourses = ACAAccount.selectAccountCourses(COURSES, prog);
        var hasStarted = accountCourses.some(function (c) { return ACAAccount.completedCount(c, prog) > 0; });
        h += '<h2>' + (hasStarted ? 'Your courses' : 'Choose a starting point') + '</h2><ul class="cards">';
        accountCourses.forEach(function (c) {
          var d = ACAAccount.completedCount(c, prog);
          h += '<li class="card"><h3><a href="' + B + "/learn/" + c.id + '/">' + esc(c.title) + '</a></h3><div class="progressbar"><span style="width:' + Math.round(100 * d / c.lessons.length) + '%"></span></div><span class="meta">' + d + " of " + c.lessons.length + " done</span></li>";
        });
        h += '</ul><p style="margin-top:28px"><button class="btn ghost small" id="signout">Sign out</button></p>';
        acct.innerHTML = h;
        $("#signout").addEventListener("click", function () { auth.signOut().then(function () { location.href = B + "/"; }); });
      }
    });
  });

})();
