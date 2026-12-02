/* AustIn Coding Academy auth + progress.
 * Two providers share one interface:
 *   local    – account and progress saved in this browser (localStorage). Works today, no keys.
 *   supabase – email magic link + Google sign-in, progress in a Supabase table.
 * Switch by editing js/config.js (auth.provider, supabaseUrl, supabaseAnonKey, google).
 */
(function () {
  var C = window.ACA_CONFIG || {};
  var A = C.auth || {};
  var KEY_USER = "aca.user", KEY_PROG = "aca.progress", KEY_LAST = "aca.last";

  function read(k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }
  function write(k, v) { localStorage.setItem(k, JSON.stringify(v)); }
  function loadScript(src) {
    return new Promise(function (res, rej) {
      var s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s);
    });
  }
  function url(path) { return location.origin + (C.base || "") + path; }

  var local = {
    name: "local",
    supportsGoogle: false,
    ready: function () { return Promise.resolve(); },
    current: function () { var u = read(KEY_USER, null); return u && u.signedIn ? u : null; },
    signUp: function (o) {
      var u = { name: o.name.trim(), email: o.email.trim().toLowerCase(), createdAt: new Date().toISOString(), signedIn: true };
      write(KEY_USER, u); return Promise.resolve({ user: u });
    },
    signIn: function (o) {
      var u = read(KEY_USER, null);
      if (u && u.email === o.email.trim().toLowerCase()) { u.signedIn = true; write(KEY_USER, u); return Promise.resolve({ user: u }); }
      return Promise.resolve({ error: "not_found" });
    },
    google: function () { return Promise.resolve({ error: "unavailable" }); },
    signOut: function () { var u = read(KEY_USER, null); if (u) { u.signedIn = false; write(KEY_USER, u); } return Promise.resolve(); },
    loadProgress: function () { return Promise.resolve(read(KEY_PROG, {})); },
    saveProgress: function (id, done) {
      var p = read(KEY_PROG, {}); if (done) p[id] = new Date().toISOString(); else delete p[id];
      write(KEY_PROG, p); return Promise.resolve(p);
    }
  };

  /* Supabase provider. Project URL + publishable key come from js/config.js (public by design).
   * Tables (see supabase/migrations): profiles (auto-created on signup) and lesson_progress,
   * both protected by row level security so each learner only reaches their own rows.
   */
  /* First sign-in on a device that has progress saved in the browser: copy it into the account once. */
  function migrateLocal() {
    var local = read(KEY_PROG, {}), ids = Object.keys(local);
    if (!session || !ids.length) return null;
    var rows = ids.map(function (id) { return { user_id: session.user.id, lesson_id: id, completed_at: local[id] }; });
    return client.from("lesson_progress").upsert(rows, { onConflict: "user_id,lesson_id", ignoreDuplicates: true })
      .then(function (r) { if (!r.error) localStorage.removeItem(KEY_PROG); });
  }

  var client = null, session = null;
  var supa = {
    name: "supabase",
    supportsGoogle: !!A.google,
    ready: function () {
      return loadScript("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/dist/umd/supabase.min.js").then(function () {
        client = window.supabase.createClient(A.supabaseUrl, A.supabaseAnonKey);
        client.auth.onAuthStateChange(function (_e, s) { session = s; });
        return client.auth.getSession().then(function (r) { session = r.data.session; });
      });
    },
    current: function () {
      if (!session) return null;
      var u = session.user, m = u.user_metadata || {};
      return { id: u.id, email: u.email, name: m.name || m.full_name || "" };
    },
    signUp: function (o) {
      return client.auth.signInWithOtp({ email: o.email.trim(), options: { data: { name: o.name.trim() }, emailRedirectTo: url(o.next || C.firstLesson) + "?welcome=1" } })
        .then(function (r) { return r.error ? { error: r.error.message } : { pending: true }; });
    },
    signIn: function (o) {
      return client.auth.signInWithOtp({ email: o.email.trim(), options: { shouldCreateUser: false, emailRedirectTo: url(o.next || "/account/") } })
        .then(function (r) {
          if (r.error) return { error: /signups not allowed|not found/i.test(r.error.message) ? "not_found" : r.error.message };
          return { pending: true };
        });
    },
    google: function (o) {
      return client.auth.signInWithOAuth({ provider: "google", options: { redirectTo: url((o && o.next) || C.firstLesson) + "?welcome=1" } })
        .then(function (r) { return r.error ? { error: r.error.message } : { pending: true }; });
    },
    signOut: function () { return client.auth.signOut().then(function () { session = null; }); },
    loadProgress: function () {
      if (!session) return Promise.resolve({});
      return client.from("lesson_progress").select("lesson_id,completed_at").then(function (r) {
        var p = {}; (r.data || []).forEach(function (row) { p[row.lesson_id] = row.completed_at; }); return p;
      });
    },
    saveProgress: function (id, done) {
      var q = done
        ? client.from("lesson_progress").upsert({ user_id: session.user.id, lesson_id: id }, { onConflict: "user_id,lesson_id", ignoreDuplicates: true })
        : client.from("lesson_progress").delete().eq("lesson_id", id);
      return q.then(function () { return supa.loadProgress(); });
    }
  };

  var useSupa = A.provider === "supabase" && A.supabaseUrl && A.supabaseAnonKey;
  var provider = useSupa ? supa : local;
  window.ACA = {
    auth: provider,
    ready: provider.ready().catch(function (e) { console.error("auth init failed", e); }),
    setLast: function (id, href) { write(KEY_LAST, { id: id, href: href, at: new Date().toISOString() }); },
    getLast: function () { return read(KEY_LAST, null); }
  };
})();
