// besorah-tts.js
// Read-aloud (text-to-speech) player built on the browser's built-in
// Web Speech API (window.speechSynthesis). No backend, no network, no API
// keys — it uses whatever voices the reader's device provides, so it keeps
// working fully offline. The same API is used by chapter.html and the
// bundled besorah-offline.html (which inlines this file at build time).
//
//   BesorahTTS.init(toolbarEl, opts)  -> build the player controls once
//                                        (opts.compact = play/stop only)
//   BesorahTTS.bind(versesEl)         -> point the player at a freshly
//                                        rendered chapter (after every render)
//   BesorahTTS.readerPicker(el)       -> the "choose your reader" panel on the
//                                        home page: voice list, speed, sample
//
// Every control edits one shared preference set (voice + speed), so the
// reader chosen on the home page is the reader used on every chapter.
//
// Recorded narration. Where narration/manifest.json lists a chapter (see
// scripts/narrate.py), the player plays that recording instead of the
// device voice: a natural voice in which every Hebrew word is pronounced
// from the lexicon. The verse being read is lit from the recording's own
// timings, "Start Reader" on a verse seeks to it, and the speed slider
// changes the playback rate. The voice list then begins with "Recorded —
// …"; choosing a device voice there switches back. A chapter with no
// recording, or a recording that fails to load, is read by the device.
//
// Playback speaks one verse (or prose block) at a time, highlighting and
// scrolling to each as it is spoken. Long blocks are split into short
// sentence-sized utterances to dodge the ~15s cut-off some browsers impose
// on a single utterance. Clicking a verse starts reading from that verse.
(function (global) {
  "use strict";

  var RATE_KEY  = "besorah:tts:rate";
  var VOICE_KEY = "besorah:tts:voice";
  var MAX_CHUNK = 200;  // characters per utterance (sentence-packed)

  var SOURCE_KEY = "besorah:tts:source";      // "recorded" (default) | "device"
  var RECVOICE_KEY = "besorah:tts:recvoice";  // which recorded voice
  var NARRATION = "narration/";               // where manifest.json lives

  var canSpeak = typeof global.speechSynthesis !== "undefined" &&
                 typeof global.SpeechSynthesisUtterance !== "undefined";
  var canPlay = typeof global.Audio !== "undefined" &&
                typeof global.fetch === "function" &&
                !/^file:/i.test(String(global.location && global.location.protocol));
  var supported = canSpeak || canPlay;

  // ---- shared state ---------------------------------------------------
  var synth      = canSpeak ? global.speechSynthesis : null;
  var toolbar    = null;      // the .tts-bar element (controls live here)
  var built      = false;     // controls constructed?
  var voices     = [];        // available SpeechSynthesisVoice list
  var rate       = 1.0;       // playback speed multiplier
  var voiceURI   = null;      // preferred voice (voiceURI) or null = default
  var autoVoice  = true;      // no saved voice yet -> auto-pick the best one

  var segments   = [];        // [{ el, chunks:[str,...] }, ...]
  var segIdx     = 0;         // current segment
  var chunkIdx   = 0;         // current chunk within segment
  var mode       = "stopped"; // "stopped" | "playing" | "paused"
  var gen        = 0;         // generation token; stale utterance callbacks ignore themselves

  // recorded narration
  var source     = "recorded";  // the reader's preference
  var recVoice   = null;        // preferred recorded voice id, or null = default
  var manifest   = null;        // narration/manifest.json once fetched
  var manifestAsked = false;
  var manifestWaiters = [];
  var ctx        = null;        // { book, chapter, title } of the bound chapter
  var recList    = [];          // recorded voices that hold this chapter
  var rec        = null;        // { audio, marks, key, voice, failed } when loaded
  var recOn      = false;       // the recording (not the device) is playing now

  // control element handles (filled by buildControls)
  var playBtn, stopBtn;
  // Every voice <select> and speed slider on the page, wherever it lives —
  // the chapter toolbar, the home-page reader panel — so a change made in
  // one place is reflected everywhere at once.
  var voiceSelects = [];
  var rateWidgets = [];        // [{ input, label }, ...]
  var ready = false;           // prefs loaded + voice list wired?
  var idleLabel = "Read";      // wording of the play button when stopped
  var idleTitle = "Read this chapter aloud";

  // ---- persistence ----------------------------------------------------
  function loadPrefs() {
    try {
      var r = parseFloat(localStorage.getItem(RATE_KEY));
      if (isFinite(r) && r >= 0.5 && r <= 2) rate = r;
      var v = localStorage.getItem(VOICE_KEY);
      if (v === null) { autoVoice = true; voiceURI = null; }   // never chosen
      else { autoVoice = false; voiceURI = v || null; }        // "" = system default
      if (localStorage.getItem(SOURCE_KEY) === "device") source = "device";
      recVoice = localStorage.getItem(RECVOICE_KEY) || null;
    } catch (e) { /* private mode — use defaults */ }
  }
  function savePref(key, value) {
    try { localStorage.setItem(key, value); } catch (e) {}
  }

  // ---- text helpers ---------------------------------------------------
  // Spoken text for a verse / prose element. Drops:
  //   .verse-n  — the leading verse number (not read aloud)
  //   .fn       — a footnote carried over from the source edition, which
  //               belongs on the page but not in the reading.
  //   .hwhy     — the paleo-Hebrew tetragrammaton glyph "HWHY", which is
  //               only ever shown as "(YAHUAH) HWHY"; the Name is already
  //               spoken from the neighbouring .dn span, so the glyph would
  //               just be read out as the gibberish letters "H-W-H-Y".
  // Divine-name (.dn) spans are kept and flattened to their transliterated
  // text, which is exactly what we want spoken ("Yahusha", "Aluahim", …).
  function elText(el) {
    var clone = el.cloneNode(true);
    var drop = clone.querySelectorAll(".verse-n, .hwhy, .fn");
    for (var i = 0; i < drop.length; i++) {
      drop[i].parentNode.removeChild(drop[i]);
    }
    return (clone.textContent || "").replace(/\s+/g, " ").trim();
  }

  // Split a block of text into utterance-sized chunks at sentence
  // boundaries, packing sentences up to MAX_CHUNK characters each.
  function chunkText(text) {
    text = (text || "").replace(/\s+/g, " ").trim();
    if (!text) return [];
    var parts = text.match(/[^.!?;:]+[.!?;:]+["')\]]*|\S[^.!?;:]*$/g) || [text];
    var chunks = [], cur = "";
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (!p) continue;
      if (cur && (cur.length + 1 + p.length) > MAX_CHUNK) {
        chunks.push(cur);
        cur = p;
      } else {
        cur = cur ? cur + " " + p : p;
      }
      // A single oversized part still needs to be spoken; keep it whole.
    }
    if (cur) chunks.push(cur);
    return chunks;
  }

  // ---- pronunciation --------------------------------------------------
  // The lexicon and its rules live in assets/pronunciation.js so they can
  // be edited (and audited by scripts/sweep_text.py) without touching the
  // player. If that file is not loaded the player still speaks — it just
  // hands the engine the text as printed.
  function speakable(text) {
    var pron = global.BesorahPron;
    return pron ? pron.speakable(text) : String(text || "");
  }

  // ---- voices ---------------------------------------------------------
  function loadVoices() {
    if (!synth) return;
    var got = [];
    try { got = synth.getVoices() || []; } catch (e) { got = []; }
    // Never trade a list we have for an empty one: some browsers answer
    // with nothing while they are busy and with everything a moment later.
    if (got.length || !voices.length) voices = got;
    populateVoiceSelect();
  }

  // Browsers hand over the voice list late, and not all of them announce
  // it: Chrome fires "voiceschanged", Safari and some Android builds only
  // answer when asked again, and several answer only after the reader has
  // touched the page. So the list is asked for repeatedly for a while, and
  // once more at the first touch, instead of once.
  var voicePolls = 0;
  var voicesGaveUp = false;
  function pollVoices() {
    loadVoices();
    if (voices.length) { voicesGaveUp = false; return; }
    if (++voicePolls > 40) {              // ten seconds
      voicesGaveUp = true;
      populateVoiceSelect();
      return;
    }
    global.setTimeout(pollVoices, 250);
  }
  function wakeVoices() {
    if (!synth || voices.length) return;
    voicePolls = 0; voicesGaveUp = false;
    pollVoices();
  }

  // A friendlier label than the raw voice name: "Samantha — English (US)".
  var LANG_NAMES = {
    "en-us": "English (US)", "en-gb": "English (UK)", "en-au": "English (Australia)",
    "en-ca": "English (Canada)", "en-ie": "English (Ireland)",
    "en-in": "English (India)", "en-nz": "English (New Zealand)",
    "en-za": "English (South Africa)", "he-il": "Hebrew", "he": "Hebrew"
  };
  function voiceLabel(v) {
    var lang = (v.lang || "").toLowerCase().replace("_", "-");
    var pretty = LANG_NAMES[lang] || v.lang || "";
    var name = (v.name || "Voice").replace(/^(Microsoft|Google|Apple)\s+/i, "");
    return pretty ? name + " — " + pretty : name;
  }

  // Rank the device's voices so the best English one is the default. Neural /
  // "natural" / "enhanced" voices sound best; Google's web voice next; remote
  // voices usually beat the robotic built-ins. Only used until the reader
  // makes an explicit choice.
  function pickBestVoice() {
    if (!voices.length) return null;
    var en = voices.filter(function (v) { return /^en/i.test(v.lang || ""); });
    var pool = (en.length ? en : voices).slice();
    function score(v) {
      var n = (v.name || "").toLowerCase();
      if (/natural|neural|enhanced|premium/.test(n)) return 0;
      if (/google/.test(n)) return 1;
      if (v.localService === false) return 2;
      return 3;
    }
    pool.sort(function (a, b) { return score(a) - score(b); });
    return pool[0] || null;
  }

  function populateVoiceSelect() {
    if (!voiceSelects.length) return;
    // Sort: English voices first (this canon is English text), then by name.
    var sorted = voices.slice().sort(function (a, b) {
      var ae = /^en/i.test(a.lang) ? 0 : 1;
      var be = /^en/i.test(b.lang) ? 0 : 1;
      if (ae !== be) return ae - be;
      return a.name.localeCompare(b.name);
    });
    // With no saved choice, default to the best-sounding available voice.
    if (autoVoice && !voiceURI) {
      var best = pickBestVoice();
      if (best) voiceURI = best.voiceURI;
    }
    var known = voices.some(function (v) { return v.voiceURI === voiceURI; });

    for (var s = 0; s < voiceSelects.length; s++) {
      var sel = voiceSelects[s];
      var pretty = sel.dataset.pretty === "1";
      sel.innerHTML = "";
      for (var r = 0; r < recList.length; r++) {
        var ro = document.createElement("option");
        ro.value = "rec:" + recList[r].id;
        ro.textContent = "Recorded — " + recList[r].label;
        sel.appendChild(ro);
      }
      var def = document.createElement("option");
      def.value = "";
      def.textContent = pretty ? "This device's default reader" : "Default voice";
      sel.appendChild(def);
      for (var i = 0; i < sorted.length; i++) {
        var v = sorted[i];
        var o = document.createElement("option");
        o.value = v.voiceURI;
        o.textContent = pretty ? voiceLabel(v) : v.name + " (" + v.lang + ")";
        sel.appendChild(o);
      }
      // Restore saved / auto-picked selection if that voice is present.
      var recPick = recordedVoice();
      sel.value = recPick ? "rec:" + recPick : ((voiceURI && known) ? voiceURI : "");
    }
    if (typeof onVoicesRendered === "function") onVoicesRendered(voices.length);
  }

  // ---- telling the reader when nothing can be heard -------------------
  var NO_SOUND =
    "This browser did not read aloud. Read-aloud uses the voices built into " +
    "your device, and this browser offered none. Open the reader in Chrome, " +
    "Edge or Safari itself (not inside another app), check that the device " +
    "is not muted, and that a text-to-speech voice is installed in the " +
    "device settings.";
  function notice(text) {
    if (!toolbar || !toolbar.parentNode) return;
    var n = toolbar.parentNode.querySelector(".tts-note");
    if (!text) { if (n) n.parentNode.removeChild(n); return; }
    if (!n) {
      n = document.createElement("p");
      n.className = "note tts-note";
      n.setAttribute("role", "status");
      toolbar.parentNode.insertBefore(n, toolbar.nextSibling);
    }
    n.textContent = text;
  }

  var onVoicesRendered = null;   // set by the reader panel to show a count
  var onSampleSilent = null;     // set by the reader panel: the sample made no sound

  function setRate(value, source) {
    rate = parseFloat(value) || 1.0;
    savePref(RATE_KEY, String(rate));
    for (var i = 0; i < rateWidgets.length; i++) {
      var w = rateWidgets[i];
      if (w.input !== source) w.input.value = String(rate);
      if (w.label) w.label.textContent = rate.toFixed(1) + "×";
    }
    // A recording simply plays faster or slower.
    if (recOn && rec && rec.audio) { applyRate(rec.audio); return; }
    // Rate changes take effect on the next utterance; re-speak the current
    // chunk so the change is heard immediately while playing.
    if (mode === "playing") { chunkIdx--; nextGen(); speakCurrent(); }
  }

  function setVoice(uri) {
    var wasPlaying = mode === "playing";
    var at = currentSegment();
    if (/^rec:/.test(uri || "")) {
      // a recorded narrator
      source = "recorded";
      recVoice = uri.slice(4);
      savePref(SOURCE_KEY, "recorded");
      savePref(RECVOICE_KEY, recVoice);
      if (rec) rec.failed = false;
    } else {
      // a voice of this device
      source = "device";
      savePref(SOURCE_KEY, "device");
      autoVoice = false;
      voiceURI = uri || null;
      plainVoice = false; failures = 0;
      savePref(VOICE_KEY, voiceURI || "");
    }
    for (var i = 0; i < voiceSelects.length; i++) {
      voiceSelects[i].value = uri || "";
    }
    if (wasPlaying) playFrom(at);
  }

  function currentVoice() {
    if (!voiceURI) return null;
    for (var i = 0; i < voices.length; i++) {
      if (voices[i].voiceURI === voiceURI) return voices[i];
    }
    return null;
  }

  // ---- controls -------------------------------------------------------
  // opts.compact — play/stop only, for pages (the home page's Daily Bread)
  // where the voice and speed already have their own panel.
  function buildControls(opts) {
    if (built || !toolbar) return;
    var compact = !!(opts && opts.compact);
    var label = (opts && opts.label) || "Read";
    var title = (opts && opts.title) || "Read this chapter aloud";
    idleLabel = label;
    idleTitle = title;
    toolbar.classList.add("tts-bar");
    if (compact) toolbar.classList.add("tts-bar-compact");
    toolbar.innerHTML =
      '<button type="button" class="tts-btn tts-play" title="' + title + '">' +
        '<span class="tts-ico">▶</span><span class="tts-label">' + label + '</span></button>' +
      '<button type="button" class="tts-btn tts-stop" title="Stop reading" disabled>■</button>' +
      (compact ? "" :
        '<label class="tts-rate" title="Reading speed">' +
          '<span class="tts-rate-ico">½×</span>' +
          '<input type="range" class="tts-rate-input" min="0.5" max="1.6" step="0.1">' +
          '<span class="tts-rate-val"></span></label>' +
        '<select class="tts-voice" title="Voice"></select>');

    playBtn = toolbar.querySelector(".tts-play");
    stopBtn = toolbar.querySelector(".tts-stop");
    playBtn.addEventListener("click", onPlayPause);
    stopBtn.addEventListener("click", stop);

    if (!compact) {
      registerRate(toolbar.querySelector(".tts-rate-input"),
                   toolbar.querySelector(".tts-rate-val"));
      registerVoiceSelect(toolbar.querySelector(".tts-voice"), false);
    }
    built = true;
  }

  // Controls whose element has been thrown away (the offline edition
  // rebuilds a panel each time you return to it) must not keep receiving
  // updates.
  function pruneWidgets() {
    voiceSelects = voiceSelects.filter(function (s) { return s.isConnected !== false; });
    rateWidgets = rateWidgets.filter(function (w) { return w.input.isConnected !== false; });
  }

  function registerRate(input, labelEl) {
    pruneWidgets();
    if (!input) return;
    input.value = String(rate);
    if (labelEl) labelEl.textContent = rate.toFixed(1) + "×";
    rateWidgets.push({ input: input, label: labelEl });
    input.addEventListener("input", function () {
      setRate(input.value, input);
    });
  }

  function registerVoiceSelect(sel, pretty) {
    pruneWidgets();
    if (!sel) return;
    if (pretty) sel.dataset.pretty = "1";
    voiceSelects.push(sel);
    sel.addEventListener("change", function () { setVoice(sel.value); });
    populateVoiceSelect();
  }

  function setPlayButton(state) {
    if (!playBtn) return;
    var ico = playBtn.querySelector(".tts-ico");
    var lab = playBtn.querySelector(".tts-label");
    if (state === "playing") {
      ico.textContent = "⏸"; lab.textContent = "Pause";
      playBtn.title = "Pause reading";
    } else if (state === "paused") {
      ico.textContent = "▶"; lab.textContent = "Resume";
      playBtn.title = "Resume reading";
    } else {
      ico.textContent = "▶"; lab.textContent = idleLabel;
      playBtn.title = idleTitle;
    }
    stopBtn.disabled = (state === "stopped");
  }

  // ---- recorded narration ---------------------------------------------
  function withManifest(cb) {
    if (!canPlay) { cb(); return; }
    if (manifest || (manifestAsked && !manifestWaiters.length)) { cb(); return; }
    manifestWaiters.push(cb);
    if (manifestAsked) return;
    manifestAsked = true;
    var done = function (m) {
      manifest = m && m.voices ? m : null;
      var w = manifestWaiters; manifestWaiters = [];
      for (var i = 0; i < w.length; i++) w[i]();
    };
    global.fetch(NARRATION + "manifest.json")
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(done, function () { done(null); });
  }

  // The recorded voices that hold the bound chapter, the default first.
  function recordedFor(c) {
    var out = [];
    if (!manifest || !c) return out;
    for (var id in manifest.voices) {
      if (!manifest.voices.hasOwnProperty(id)) continue;
      var chs = (manifest.voices[id].books || {})[c.book];
      if (chs && chs.indexOf(Number(c.chapter)) >= 0) {
        out.push({ id: id, label: manifest.voices[id].label || id });
      }
    }
    out.sort(function (a, b) {
      return (b.id === manifest["default"]) - (a.id === manifest["default"]);
    });
    return out;
  }

  // Which recorded voice plays this chapter — null when the device reads.
  function recordedVoice() {
    if (source !== "recorded" || !recList.length) return null;
    if (rec && rec.failed) return null;
    for (var i = 0; i < recList.length; i++) {
      if (recList[i].id === recVoice) return recVoice;
    }
    return recList[0].id;
  }

  function applyRate(audio) {
    try {
      audio.playbackRate = rate;
      audio.preservesPitch = true;
    } catch (e) {}
  }

  function currentSegment() {
    return mode === "stopped" ? 0 : segIdx;
  }

  function releaseRecording() {
    if (rec && rec.audio) {
      try { rec.audio.pause(); } catch (e) {}
      rec.audio.removeAttribute("src");
      try { rec.audio.load(); } catch (e2) {}
      if (rec.url) { try { global.URL.revokeObjectURL(rec.url); } catch (e3) {} }
    }
    rec = null; recOn = false;
  }

  // Start (or seek) the recording at segment i. Falls back to the device
  // voice, saying why, if the recording cannot be fetched or played.
  function recPlayFrom(i, voice) {
    var key = ctx.book + "/" + ctx.chapter + "/" + voice;
    var myGen = gen;
    function fallback() {
      if (myGen !== gen) return;
      if (rec) { rec.failed = true; try { rec.audio.pause(); } catch (e) {} }
      recOn = false;
      populateVoiceSelect();
      if (synth) {
        notice("The recorded narration could not be loaded, so this device's voice is reading.");
        segIdx = i; chunkIdx = 0; speakCurrent();
      } else {
        finish();
        notice("The recorded narration could not be loaded. Check the connection and try again.");
      }
    }
    function start() {
      if (myGen !== gen) return;
      var a = rec.audio;
      var seg = segments[i];
      var t = seg ? startOf(seg.el) : 0;
      // From the top, the chapter heading is heard; from a verse, that verse.
      if (i === 0) t = 0;
      recOn = true;
      // Paused while it was still loading: stay paused, at the right place.
      var hold = mode === "paused";
      if (!hold) mode = "playing";
      setPlayButton(mode);
      segIdx = i;
      highlight(i);
      applyRate(a);
      var go = function () {
        try { a.currentTime = t; } catch (e) {}
        if (hold || myGen !== gen) return;
        var p = a.play();
        if (p && typeof p.then === "function") p.then(null, fallback);
      };
      if (a.readyState >= 1) go();
      else {
        var once = function () { a.removeEventListener("loadedmetadata", once); go(); };
        a.addEventListener("loadedmetadata", once);
      }
      describe();
    }
    if (rec && rec.key === key && !rec.failed) { start(); return; }
    releaseRecording();
    var base = (manifest.base || NARRATION) + voice + "/" + ctx.book + "/" + ctx.chapter;
    var audio = new global.Audio();
    audio.preload = "auto";
    rec = { audio: audio, marks: [], key: key, voice: voice, failed: false };
    var mine = rec;
    audio.addEventListener("timeupdate", function () { if (rec === mine) follow(); });
    audio.addEventListener("ended", function () { if (rec === mine && recOn) finish(); });
    audio.addEventListener("error", function () { if (rec === mine && recOn) fallback(); });
    mode = "playing";
    setPlayButton("playing");
    if (playBtn) playBtn.querySelector(".tts-label").textContent = "Loading…";
    var file = base + "." + (manifest.format || "mp3");
    global.fetch(base + ".json")
      .then(function (r) { if (!r.ok) throw new Error("timings"); return r.json(); })
      .then(function (j) {
        if (rec !== mine || myGen !== gen) return;
        mine.marks = j.v || [];
        // A chapter is a megabyte or two: fetched whole, it can be sought to
        // any verse at once on every host (not every server answers the
        // range requests a streamed file needs). If the fetch is refused —
        // a host without cross-origin headers — the file is streamed.
        return global.fetch(file)
          .then(function (r) { if (!r.ok) throw new Error("audio"); return r.blob(); })
          .then(function (blob) {
            if (rec !== mine || myGen !== gen) return;
            mine.url = global.URL.createObjectURL(blob);
            audio.src = mine.url;
            start();
          }, function () {
            if (rec !== mine || myGen !== gen) return;
            audio.src = file;
            start();
          });
      }, fallback);
  }

  // Seconds at which a verse element begins in the recording.
  function startOf(el) {
    var n = Number(el && el.dataset ? el.dataset.v : NaN);
    var m = rec ? rec.marks : [];
    for (var i = 0; i < m.length; i++) {
      if (m[i][0] === n || (isNaN(n) && m[i][0] > 0)) return Math.max(0, m[i][1] - 0.05);
    }
    return 0;
  }

  // Light the verse the recording has reached.
  function follow() {
    if (!recOn || !rec) return;
    var t = rec.audio.currentTime + 0.05, m = rec.marks, n = 0;
    for (var i = 0; i < m.length; i++) {
      if (m[i][1] <= t) n = m[i][0]; else break;
    }
    if (!n) return;
    for (var s = 0; s < segments.length; s++) {
      var el = segments[s].el;
      var v = Number(el.dataset ? el.dataset.v : NaN);
      if (v === n || isNaN(v)) {
        if (s !== segIdx || !el.classList.contains("tts-speaking")) {
          segIdx = s; highlight(s);
        }
        return;
      }
    }
  }

  // Lock-screen / headset controls, where the browser offers them.
  function describe() {
    var ms = global.navigator && global.navigator.mediaSession;
    if (!ms || !ctx) return;
    try {
      if (global.MediaMetadata) {
        ms.metadata = new global.MediaMetadata({
          title: ctx.title || (ctx.book + " " + ctx.chapter),
          artist: "The Besorah", album: "Recorded narration"
        });
      }
      ms.setActionHandler("play", function () { if (mode === "paused") onPlayPause(); });
      ms.setActionHandler("pause", function () { if (mode === "playing") onPlayPause(); });
    } catch (e) {}
  }

  // ---- playback engine ------------------------------------------------
  function nextGen() {
    gen++;
    if (speakTimer) { global.clearTimeout(speakTimer); speakTimer = null; }
    if (watchdog) { global.clearTimeout(watchdog); watchdog = null; }
    if (synth) { try { synth.cancel(); } catch (e) {} }
  }

  function clearHighlight() {
    for (var i = 0; i < segments.length; i++) {
      segments[i].el.classList.remove("tts-speaking");
    }
  }

  function highlight(i) {
    clearHighlight();
    var el = segments[i] && segments[i].el;
    if (!el) return;
    el.classList.add("tts-speaking");
    var r = el.getBoundingClientRect();
    var vh = global.innerHeight || document.documentElement.clientHeight;
    if (r.top < 60 || r.bottom > vh - 40) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  // Chrome drops an utterance queued in the same breath as cancel(), and
  // stays silent for ever after if it was left paused. So speech is always
  // handed over a moment after the cancel, and resumed first.
  var speakTimer = null;
  var watchdog = null;
  var plainVoice = false;      // the chosen voice failed: use the default
  var failures = 0;            // utterances in a row that made no sound

  function clearTimers() {
    if (speakTimer) { global.clearTimeout(speakTimer); speakTimer = null; }
    if (watchdog) { global.clearTimeout(watchdog); watchdog = null; }
  }

  function hand(u, myGen, onSilent) {
    clearTimers();
    speakTimer = global.setTimeout(function () {
      speakTimer = null;
      if (myGen !== gen) return;
      var started = false;
      var prevStart = u.onstart;
      u.onstart = function (e) {
        started = true; failures = 0; notice("");
        if (prevStart) prevStart.call(u, e);
      };
      try { synth.resume(); } catch (e1) {}
      try { synth.speak(u); } catch (e2) { onSilent("threw"); return; }
      // No start and nothing in progress after a few seconds: the engine
      // swallowed it.
      watchdog = global.setTimeout(function () {
        watchdog = null;
        if (myGen !== gen || started) return;
        if (synth.speaking && !synth.pending) return;   // speaking, no event
        onSilent("silent");
      }, 4000);
    }, 80);
  }

  function giveUp() {
    finish();
    notice(NO_SOUND);
  }

  function speakCurrent() {
    if (!synth) return;
    if (segIdx >= segments.length) { finish(); return; }
    var seg = segments[segIdx];
    if (chunkIdx < 0) chunkIdx = 0;
    if (chunkIdx >= seg.chunks.length) { segIdx++; chunkIdx = 0; speakCurrent(); return; }

    highlight(segIdx);
    mode = "playing";
    setPlayButton("playing");

    var myGen = gen;
    var u = new global.SpeechSynthesisUtterance(seg.chunks[chunkIdx]);
    u.rate = rate;
    var v = plainVoice ? null : currentVoice();
    if (v) { u.voice = v; u.lang = v.lang; } else { u.lang = "en-US"; }

    function advance() {
      chunkIdx++;
      if (chunkIdx >= seg.chunks.length) { segIdx++; chunkIdx = 0; }
      if (segIdx >= segments.length) { finish(); return; }
      speakCurrent();
    }
    // An utterance that made no sound: try once more on the device's own
    // default voice (a saved voice may have been removed), then stop and
    // say so rather than racing silently to the end of the chapter.
    function silent() {
      if (myGen !== gen) return;
      clearTimers();
      failures++;
      if (!plainVoice && v) { plainVoice = true; nextGen(); speakCurrent(); return; }
      if (failures >= 2) { giveUp(); return; }
      nextGen(); speakCurrent();
    }

    u.onend = function () {
      if (myGen !== gen) return;         // superseded by cancel/restart
      clearTimers();
      advance();
    };
    u.onerror = function (e) {
      if (myGen !== gen) return;
      // "interrupted"/"canceled" are expected when we cancel deliberately.
      if (e && (e.error === "interrupted" || e.error === "canceled")) return;
      silent();
    };
    hand(u, myGen, silent);
  }

  function playFrom(i) {
    if (!segments.length) return;
    wakeVoices();
    failures = 0;
    notice("");
    nextGen();
    segIdx = Math.max(0, Math.min(i, segments.length - 1));
    chunkIdx = 0;
    var voice = ctx ? recordedVoice() : null;
    if (voice) { recPlayFrom(segIdx, voice); return; }
    if (rec && rec.audio) { try { rec.audio.pause(); } catch (e) {} }
    recOn = false;
    speakCurrent();
  }

  function onPlayPause() {
    if (mode === "playing") {
      if (recOn && rec) rec.audio.pause(); else if (synth) synth.pause();
      mode = "paused";
      setPlayButton("paused");
    } else if (mode === "paused") {
      if (recOn && rec) rec.audio.play(); else if (synth) synth.resume();
      mode = "playing";
      setPlayButton("playing");
    } else {
      playFrom(0);
    }
  }

  function stop() {
    nextGen();
    if (rec && rec.audio) { try { rec.audio.pause(); } catch (e) {} }
    recOn = false;
    mode = "stopped";
    segIdx = 0; chunkIdx = 0;
    clearHighlight();
    setPlayButton("stopped");
  }

  function finish() {
    gen++;
    if (rec && rec.audio) { try { rec.audio.pause(); } catch (e) {} }
    recOn = false;
    mode = "stopped";
    segIdx = 0; chunkIdx = 0;
    clearHighlight();
    setPlayButton("stopped");
  }

  // ---- binding a chapter ---------------------------------------------
  function collectSegments(versesEl) {
    var segs = [];
    if (!versesEl) return segs;
    var prose = versesEl.querySelector(".prose");
    if (prose) {
      var chunks = chunkText(speakable(elText(prose)));
      if (chunks.length) segs.push({ el: prose, chunks: chunks });
      return segs;
    }
    var verses = versesEl.querySelectorAll("p.verse");
    for (var i = 0; i < verses.length; i++) {
      var chunks2 = chunkText(speakable(elText(verses[i])));
      if (chunks2.length) segs.push({ el: verses[i], chunks: chunks2 });
    }
    return segs;
  }

  // Reading from a chosen verse. The chapter page no longer starts the
  // player the moment a verse is touched — a touch opens a small menu
  // (see besorah-marks.js) and this is what its "Start Reader" calls.
  function readFrom(el) {
    if (!supported || !el) return;
    if (!synth && !recordedVoice()) return false;
    for (var i = 0; i < segments.length; i++) {
      if (segments[i].el === el || segments[i].el.contains(el)) {
        playFrom(i);
        return true;
      }
    }
    return false;
  }

  // ---- the "choose your reader" panel ---------------------------------
  // A verse of the priestly berakah, as a taste of how a voice handles the
  // Hebrew-roots names before the reader commits to it.
  var SAMPLE =
    "Yahuah bless you and guard you; Yahuah make His face shine upon you " +
    "and show chen to you, and give you shalom.";

  function speakSample(text) {
    if (!synth) return;
    stop();
    nextGen();
    wakeVoices();
    var u = new global.SpeechSynthesisUtterance(speakable(text || SAMPLE));
    u.rate = rate;
    var v = currentVoice();
    if (v) { u.voice = v; u.lang = v.lang; } else { u.lang = "en-US"; }
    var myGen = gen;
    hand(u, myGen, function () {
      if (myGen !== gen) return;
      if (typeof onSampleSilent === "function") onSampleSilent();
    });
  }

  // Build the home page's reader panel: who reads to you, how fast, and a
  // sample. Shares the voice/speed preferences with the chapter player.
  function readerPicker(container, opts) {
    if (!container) return;
    if (!canSpeak) {
      container.innerHTML =
        '<p class="note reader-none">This browser has no built-in speech engine, ' +
        'so read-aloud is unavailable here. Chrome, Edge, Safari and most ' +
        'mobile browsers include one.</p>';
      return;
    }
    ensureReady();
    container.classList.add("reader-panel");
    container.innerHTML =
      '<label class="reader-field">' +
        '<span class="reader-label">Who reads to you</span>' +
        '<select class="tts-voice reader-voice"></select>' +
      '</label>' +
      '<label class="reader-field">' +
        '<span class="reader-label">Reading speed</span>' +
        '<span class="reader-speed">' +
          '<input type="range" class="tts-rate-input" min="0.5" max="1.6" step="0.1">' +
          '<span class="tts-rate-val"></span>' +
        '</span>' +
      '</label>' +
      '<div class="reader-actions">' +
        '<button type="button" class="tts-btn reader-sample">' +
          '<span class="tts-ico">▶</span> Hear this reader</button>' +
        '<button type="button" class="tts-btn reader-hush" title="Stop">■</button>' +
      '</div>' +
      '<p class="reader-hint"></p>';

    registerVoiceSelect(container.querySelector(".reader-voice"), true);
    registerRate(container.querySelector(".tts-rate-input"),
                 container.querySelector(".tts-rate-val"));

    var hint = container.querySelector(".reader-hint");
    onVoicesRendered = function (n) {
      hint.textContent = n
        ? n + " voice" + (n === 1 ? "" : "s") + " available on this device. " +
          "Your choice is remembered here and used on every chapter."
        : (voicesGaveUp
            ? "This browser has not offered any voices. Read-aloud uses the " +
              "voices built into your device: open the reader in Chrome, Edge " +
              "or Safari itself (not inside another app), and check that a " +
              "text-to-speech voice is installed in the device settings. " +
              "“Hear this reader” will still try the device's default voice."
            : "Loading the voices installed on this device…");
    };
    onSampleSilent = function () { hint.textContent = NO_SOUND; };
    onVoicesRendered(voices.length);

    container.querySelector(".reader-sample").addEventListener("click", function () {
      speakSample(opts && opts.sample);
    });
    container.querySelector(".reader-hush").addEventListener("click", function () {
      stop();
      if (synth) synth.cancel();
    });
  }

  // ---- public API -----------------------------------------------------
  // Prefs + the device voice list, loaded once however the player is used.
  function ensureReady() {
    if (ready || !supported) return;
    ready = true;
    loadPrefs();
    pollVoices();
    // Several browsers release the voice list only after a touch.
    var woke = function () {
      wakeVoices();
      global.removeEventListener("pointerdown", woke, true);
      global.removeEventListener("keydown", woke, true);
    };
    global.addEventListener("pointerdown", woke, true);
    global.addEventListener("keydown", woke, true);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) wakeVoices();
    });
    if (synth && typeof synth.addEventListener === "function") {
      synth.addEventListener("voiceschanged", loadVoices);
    } else if (synth) {
      synth.onvoiceschanged = loadVoices;
    }
    // Stop any speech if the reader leaves or hides the page.
    global.addEventListener("pagehide", stop);
    global.addEventListener("beforeunload", function () { if (synth) synth.cancel(); });
  }

  function init(toolbarEl, opts) {
    if (!supported) {
      if (toolbarEl) toolbarEl.style.display = "none";
      return;
    }
    ensureReady();
    // The single-file edition moves the player between its home view and
    // its chapter view; a new host element means the controls are rebuilt.
    if (toolbar !== toolbarEl) built = false;
    toolbar = toolbarEl;
    buildControls(opts);
    populateVoiceSelect();
  }

  // where = { book: "bereshith", chapter: 1, title: "Bereshith 1" } lets the
  // player look for a recorded narration of the chapter; without it (the
  // Daily Bread, the single-file edition) the device voice reads.
  function bind(versesEl, where) {
    if (!supported) return;
    stop();                       // cancel anything from the previous chapter
    releaseRecording();
    segments = collectSegments(versesEl);
    if (versesEl) versesEl.classList.add("tts-readable");
    setPlayButton("stopped");
    ctx = where && where.book ? where : null;
    recList = [];
    var show = function () {
      // Hide the whole bar when there is nothing to read, or no way to read it.
      var can = segments.length && (synth || recList.length);
      if (toolbar) toolbar.style.display = can ? "" : "none";
    };
    show();
    populateVoiceSelect();
    if (!ctx) return;
    var mine = ctx;
    withManifest(function () {
      if (ctx !== mine) return;   // the reader has moved on
      recList = recordedFor(ctx);
      populateVoiceSelect();
      show();
    });
  }

  global.BesorahTTS = {
    supported: supported,
    init: init,
    bind: bind,
    stop: stop,
    readFrom: readFrom,
    readerPicker: readerPicker,
    speakSample: speakSample
  };
})(window);
