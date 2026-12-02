(function () {
  var C = window.ACA_CONFIG, COURSES = window.ACA_COURSES || [];
  var B = C.base || "";
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[m]; }); }
  function qs(k) { return new URLSearchParams(location.search).get(k); }
  function safeNext(n) { return n && n.indexOf(B + "/learn/") === 0 && n.indexOf("//") === -1 ? n.slice(B.length) : null; }
  function validEmail(e) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e); }
  function validPhone(p) {
    var d = String(p || "").replace(/\D/g, "");
    if (d.length === 11 && d.charAt(0) === "1") d = d.slice(1);
    return d.length >= 10 && d.length <= 15;
  }
  function readProfile(form) {
    var first = form.first_name || form.name;
    return {
      first_name: first ? first.value.trim() : "",
      last_name: form.last_name ? form.last_name.value.trim() : "",
      phone: form.phone ? form.phone.value.trim() : "",
      learning_goals: form.learning_goals ? form.learning_goals.value.trim() : "",
      email: form.email ? form.email.value.trim() : ""
    };
  }
  function checkProfile(f, msg, opts) {
    if (!f.first_name) { msg.className = "msg err"; msg.textContent = "Please add your first name."; return false; }
    if (!f.last_name) { msg.className = "msg err"; msg.textContent = "Please add your last name."; return false; }
    if (opts && opts.email && !validEmail(f.email)) { msg.className = "msg err"; msg.textContent = "Please check your email address."; return false; }
    if (!validPhone(f.phone)) { msg.className = "msg err"; msg.textContent = "Please add a phone number with at least 10 digits."; return false; }
    if (!f.learning_goals) { msg.className = "msg err"; msg.textContent = "Please tell us what you want to learn about AI."; return false; }
    if (f.learning_goals.length > 2000) { msg.className = "msg err"; msg.textContent = "Please keep your answer under 2,000 characters."; return false; }
    return true;
  }
  function bindChips(root) {
    var area = root.querySelector("textarea[name=learning_goals]");
    if (!area) return;
    $$(".chip", root).forEach(function (chip) {
      chip.addEventListener("click", function () {
        var goal = chip.getAttribute("data-goal") || chip.textContent.trim();
        var cur = area.value.trim();
        if (!cur) area.value = goal;
        else if (cur.indexOf(goal) === -1) area.value = cur + (/[.!?]$/.test(cur) ? " " : ". ") + goal;
        area.focus();
      });
    });
  }
  function needsProfile(p) {
    if (!p) return true;
    var first = (p.first_name || p.name || "").trim();
    return !first || !(p.last_name || "").trim() || !(p.phone || "").trim() || !(p.learning_goals || "").trim();
  }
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
      bindChips(su);
      if (user) { var cont = ACA.getLast(); $("#signup-msg").innerHTML = 'You are signed in. <a href="' + (cont ? cont.href : B + C.firstLesson) + '">Keep learning</a>.'; }
      su.addEventListener("submit", function (e) {
        e.preventDefault();
        var fields = readProfile(su), msg = $("#signup-msg");
        if (!checkProfile(fields, msg, { email: true })) return;
        var next = safeNext(qs("next"));
        msg.className = "msg"; msg.textContent = "Creating your account...";
        auth.signUp({ first_name: fields.first_name, last_name: fields.last_name, email: fields.email, phone: fields.phone, learning_goals: fields.learning_goals, next: next }).then(function (r) {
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
        function renderAccount(profile) {
          profile = profile || user;
          var display = (profile.name || [profile.first_name, profile.last_name].filter(Boolean).join(" ") || "").trim();
          var h = "<p>Signed in as <strong>" + esc(display) + "</strong> (" + esc(user.email) + ").</p>";
          if (C.auth.provider !== "supabase") h += '<p class="note">Your progress is saved in this browser. Use the same browser to pick up where you left off.</p>';
          if (needsProfile(profile)) {
            h += '<section class="profile-complete" id="profile-complete">';
            h += "<h2>A few details to finish your account</h2>";
            h += "<p>We use these to help with your learning.</p>";
            h += '<form class="auth" id="profile-form" novalidate>';
            h += '<div class="name-row"><label>First name<input name="first_name" autocomplete="given-name" required value="' + esc(profile.first_name || "") + '"></label>';
            h += '<label>Last name<input name="last_name" autocomplete="family-name" required value="' + esc(profile.last_name || "") + '"></label></div>';
            h += '<label>Phone<input name="phone" type="tel" autocomplete="tel" inputmode="tel" required value="' + esc(profile.phone || "") + '" aria-describedby="phone-hint"></label>';
            h += '<p class="hint" id="phone-hint">We use your number only to help with your learning. No marketing messages.</p>';
            h += '<label>What do you want to learn about AI?<textarea name="learning_goals" rows="3" required maxlength="2000">' + esc(profile.learning_goals || "") + "</textarea></label>";
            var chips = $("#goal-chips-template");
            if (chips) h += chips.innerHTML;
            h += '<button class="btn" type="submit">Save</button><p id="profile-msg" class="msg" role="status"></p></form></section>';
          }
          var go = last ? last.href : (next ? B + "/learn/" + next.course.id + "/" + next.lesson.slug + "/" : B + C.firstLesson);
          h += '<p><a class="btn" href="' + go + '">' + (last ? "Continue where you left off" : "Start lesson 1") + "</a></p>";
          var accountCourses = window.ACAAccount ? ACAAccount.selectAccountCourses(COURSES, prog) : COURSES;
          var hasStarted = window.ACAAccount
            ? accountCourses.some(function (c) { return ACAAccount.completedCount(c, prog) > 0; })
            : accountCourses.some(function (c) { return c.lessons.some(function (l) { return prog[c.id + "/" + l.slug]; }); });
          h += '<h2>' + (hasStarted ? 'Your courses' : 'Choose a starting point') + '</h2><ul class="cards">';
          accountCourses.forEach(function (c) {
            var d = window.ACAAccount ? ACAAccount.completedCount(c, prog) : c.lessons.filter(function (l) { return prog[c.id + "/" + l.slug]; }).length;
            h += '<li class="card"><h3><a href="' + B + "/learn/" + c.id + '/">' + esc(c.title) + '</a></h3><div class="progressbar"><span style="width:' + Math.round(100 * d / c.lessons.length) + '%"></span></div><span class="meta">' + d + " of " + c.lessons.length + " done</span></li>";
          });
          h += '</ul><p style="margin-top:28px"><button class="btn ghost small" id="signout">Sign out</button></p>';
          acct.innerHTML = h;
          var pf = $("#profile-form");
          if (pf) {
            bindChips(pf);
            pf.addEventListener("submit", function (e) {
              e.preventDefault();
              var fields = readProfile(pf), msg = $("#profile-msg");
              if (!checkProfile(fields, msg)) return;
              msg.className = "msg"; msg.textContent = "Saving...";
              auth.saveProfile(fields).then(function (r) {
                if (r.error) { msg.className = "msg err"; msg.textContent = r.error; return; }
                var box = $("#profile-complete");
                if (box) box.innerHTML = '<p class="msg ok">Saved. Thank you.</p>';
              });
            });
          }
          $("#signout").addEventListener("click", function () { auth.signOut().then(function () { location.href = B + "/"; }); });
        }
        if (auth.loadProfile) auth.loadProfile().then(renderAccount, function () { renderAccount(user); });
        else renderAccount(user);

      }
    });
  });
})();
