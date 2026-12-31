/* 《途中》— original score 《微光 / A LITTLE LIGHT》.
   Web Audio loops the decoded 96-second buffer sample-accurately, so there is
   no MP3 padding between repeats.  Browsers may refuse audible autoplay until
   the visitor interacts; we try first, fall back to a quiet invitation, and
   let the first gesture start the loop.  A saved "off" choice is respected. */
(() => {
  "use strict";

  const doc = document;
  const toggle = doc.getElementById("audio-toggle");
  const prompt = doc.getElementById("audio-prompt");
  const promptPlay = doc.getElementById("audio-prompt-play");
  const promptClose = doc.getElementById("audio-prompt-close");
  const promptLabel = prompt ? prompt.querySelector(".audio-prompt-copy small") : null;

  if (!toggle) return;

  const TARGET_VOLUME = 0.55;
  const FADE_IN_SECONDS = 2.4;
  const FADE_OUT_SECONDS = 0.5;
  const PREF_KEY = "otw-audio-preference";
  const AUDIO_URL = new URL("assets/audio/a-little-light.mp3", doc.baseURI).href;
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;

  let preference = null;
  try {
    preference = window.localStorage.getItem(PREF_KEY);
  } catch (_) {
    preference = null;
  }

  let mutedByUser = preference === "off";
  let desiredPlaying = false;
  let startPending = false;
  let pendingExplicit = false;
  let gestureArmed = false;
  let mediaUnavailable = false;
  let promptTimer = 0;
  let suspendTimer = 0;
  let playRequest = 0;

  let audioContext = null;
  let masterGain = null;
  let sourceNode = null;
  let decodedBuffer = null;
  let loadPromise = null;

  function setPreference(value) {
    try {
      if (value === null) window.localStorage.removeItem(PREF_KEY);
      else window.localStorage.setItem(PREF_KEY, value);
    } catch (_) {
      // Private windows or blocked storage: the current session still works.
    }
  }

  function syncUI(playing) {
    toggle.classList.toggle("is-playing", playing);
    toggle.setAttribute("aria-pressed", playing ? "true" : "false");
    toggle.title = playing ? "暂停配乐《微光》" : "播放配乐《微光》";
    if (promptPlay) promptPlay.disabled = playing;
    if ("mediaSession" in navigator) {
      try {
        navigator.mediaSession.playbackState = playing ? "playing" : "paused";
      } catch (_) {
        // Media Session is an enhancement only.
      }
    }
  }

  function setupMediaSession() {
    if (!("mediaSession" in navigator) || typeof MediaMetadata === "undefined") return;
    try {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: "微光",
        artist: "LINKKANE",
        album: "途中 / ON THE WAY",
        artwork: [
          {
            src: new URL("assets/images/og-cover.jpg", doc.baseURI).href,
            sizes: "1200x630",
            type: "image/jpeg",
          },
        ],
      });
      navigator.mediaSession.setActionHandler("play", () => startAudio({ explicit: true }));
      navigator.mediaSession.setActionHandler("pause", () => {
        mutedByUser = true;
        setPreference("off");
        pauseAudio();
      });
    } catch (_) {
      // Some browsers expose Media Session but allow only a subset of handlers.
    }
  }

  function setLoading(loading) {
    toggle.classList.toggle("is-loading", loading);
    toggle.setAttribute("aria-busy", loading ? "true" : "false");
    if (promptLabel) {
      promptLabel.textContent = loading ? "ORIGINAL SCORE / 正在载入" : "ORIGINAL SCORE / 点击播放";
    }
  }

  function hidePrompt() {
    window.clearTimeout(promptTimer);
    promptTimer = 0;
    if (prompt) prompt.hidden = true;
    doc.documentElement.classList.remove("audio-prompt-open");
    setLoading(false);
  }

  function showPrompt() {
    if (!prompt || mutedByUser || desiredPlaying) return;
    window.clearTimeout(promptTimer);
    promptTimer = window.setTimeout(() => {
      if (!mutedByUser && !desiredPlaying) {
        prompt.hidden = false;
        doc.documentElement.classList.add("audio-prompt-open");
      }
    }, 700);
  }

  function disarmGestureStart() {
    if (!gestureArmed) return;
    gestureArmed = false;
    doc.removeEventListener("pointerdown", onFirstGesture, true);
    doc.removeEventListener("keydown", onFirstGesture, true);
  }

  function onFirstGesture(event) {
    if (event.type === "pointerdown" && event.button !== 0) return;
    const target = event.target;
    if (target && typeof target.closest === "function" && target.closest("#audio-toggle, #audio-prompt")) {
      return;
    }
    if (mutedByUser || mediaUnavailable) {
      disarmGestureStart();
      return;
    }
    disarmGestureStart();
    startAudio({ explicit: false });
  }

  function armGestureStart() {
    if (gestureArmed || mutedByUser || mediaUnavailable) return;
    gestureArmed = true;
    doc.addEventListener("pointerdown", onFirstGesture, true);
    doc.addEventListener("keydown", onFirstGesture, true);
  }

  function ensureContext() {
    if (audioContext) return audioContext;
    if (typeof AudioContextClass !== "function") return null;
    try {
      audioContext = new AudioContextClass();
      masterGain = audioContext.createGain();
      masterGain.gain.value = 0;
      masterGain.connect(audioContext.destination);
    } catch (_) {
      audioContext = null;
      masterGain = null;
    }
    return audioContext;
  }

  function decodeBuffer(context, data) {
    return new Promise((resolve, reject) => {
      let settled = false;
      const ok = (buffer) => {
        if (settled) return;
        settled = true;
        resolve(buffer);
      };
      const fail = (error) => {
        if (settled) return;
        settled = true;
        reject(error);
      };
      try {
        const result = context.decodeAudioData(data, ok, fail);
        if (result && typeof result.then === "function") result.then(ok, fail);
      } catch (error) {
        fail(error);
      }
    });
  }

  function loadAudioBuffer() {
    if (decodedBuffer) return Promise.resolve(decodedBuffer);
    if (loadPromise) return loadPromise;
    const context = ensureContext();
    if (!context) return Promise.reject(new Error("AudioContext unavailable"));

    loadPromise = fetch(AUDIO_URL, { priority: "high" })
      .then((response) => {
        if (!response.ok) throw new Error(`Audio request failed: ${response.status}`);
        return response.arrayBuffer();
      })
      .then((data) => decodeBuffer(context, data))
      .then((buffer) => {
        decodedBuffer = buffer;
        return buffer;
      })
      .catch((error) => {
        loadPromise = null;
        throw error;
      });

    return loadPromise;
  }

  function resumeContext(timeoutMs) {
    const context = ensureContext();
    if (!context) {
      const error = new Error("AudioContext unavailable");
      error.code = "AUDIO_UNSUPPORTED";
      return Promise.reject(error);
    }
    if (context.state === "running") return Promise.resolve();

    let resumePromise;
    try {
      resumePromise = context.resume();
    } catch (error) {
      return Promise.reject(error);
    }

    return new Promise((resolve, reject) => {
      let settled = false;
      const timer = window.setTimeout(() => {
        if (settled) return;
        settled = true;
        const error = new Error("Audio playback is waiting for a gesture");
        error.code = "AUDIO_BLOCKED";
        reject(error);
      }, timeoutMs);

      Promise.resolve(resumePromise).then(
        () => {
          if (settled) return;
          settled = true;
          window.clearTimeout(timer);
          if (context.state === "running") {
            resolve();
          } else {
            const error = new Error("AudioContext did not resume");
            error.code = "AUDIO_BLOCKED";
            reject(error);
          }
        },
        (error) => {
          if (settled) return;
          settled = true;
          window.clearTimeout(timer);
          if (error && error.name === "NotAllowedError") error.code = error.code || "AUDIO_BLOCKED";
          reject(error);
        }
      );
    });
  }

  function holdGainNow(context) {
    const parameter = masterGain.gain;
    const now = context.currentTime;
    if (typeof parameter.cancelAndHoldAtTime === "function") {
      parameter.cancelAndHoldAtTime(now);
    } else {
      const current = parameter.value;
      parameter.cancelScheduledValues(now);
      parameter.setValueAtTime(current, now);
    }
  }

  function fadeGainTo(target, seconds) {
    if (!audioContext || !masterGain) return;
    const now = audioContext.currentTime;
    holdGainNow(audioContext);
    masterGain.gain.linearRampToValueAtTime(target, now + seconds);
  }

  function clearSuspendTimer() {
    if (suspendTimer) {
      window.clearTimeout(suspendTimer);
      suspendTimer = 0;
    }
  }

  function ensureSource() {
    if (sourceNode || !audioContext || !masterGain || !decodedBuffer) return;
    const source = audioContext.createBufferSource();
    source.buffer = decodedBuffer;
    source.loop = true;
    source.connect(masterGain);
    source.start(0);
    sourceNode = source;
  }

  async function startAudio({ explicit = false } = {}) {
    if (desiredPlaying || mediaUnavailable) return;
    if (startPending) {
      if (explicit) pendingExplicit = true;
      return;
    }
    if (mutedByUser && !explicit) return;

    startPending = true;
    setLoading(true);
    clearSuspendTimer();
    const token = ++playRequest;

    try {
      if (!ensureContext()) {
        const error = new Error("AudioContext unavailable");
        error.code = "AUDIO_UNSUPPORTED";
        throw error;
      }

      // Loading and the resume attempt can run together.  On a blocked
      // autoplay, the resume promise simply stays pending; its timeout is what
      // lets us show the invitation without waiting for a gesture.
      await Promise.all([loadAudioBuffer(), resumeContext(950)]);
      if (token !== playRequest) return;

      ensureSource();
      fadeGainTo(TARGET_VOLUME, FADE_IN_SECONDS);
      desiredPlaying = true;
      startPending = false;
      setLoading(false);

      if (explicit || pendingExplicit) {
        pendingExplicit = false;
        mutedByUser = false;
        setPreference("on");
      }

      hidePrompt();
      disarmGestureStart();
      syncUI(true);
    } catch (error) {
      if (token !== playRequest) return;
      startPending = false;
      setLoading(false);
      const blocked = error && (error.code === "AUDIO_BLOCKED" || error.name === "NotAllowedError");
      if (blocked) {
        if (!mutedByUser) {
          showPrompt();
          armGestureStart();
        }
      } else {
        mediaUnavailable = true;
        hidePrompt();
        disarmGestureStart();
        syncUI(false);
        toggle.disabled = true;
        toggle.title = "配乐暂时不可用";
      }
    }
  }

  function pauseAudio() {
    playRequest += 1;
    startPending = false;
    pendingExplicit = false;
    desiredPlaying = false;
    clearSuspendTimer();
    setLoading(false);
    syncUI(false);

    if (!audioContext || !masterGain) return;
    if (audioContext.state !== "running") return;

    fadeGainTo(0, FADE_OUT_SECONDS);
    suspendTimer = window.setTimeout(() => {
      suspendTimer = 0;
      if (!desiredPlaying && audioContext && audioContext.state === "running") {
        audioContext.suspend().catch(() => {});
      }
    }, (FADE_OUT_SECONDS + 0.08) * 1000);
  }

  function userPause() {
    mutedByUser = true;
    setPreference("off");
    pauseAudio();
  }

  toggle.addEventListener("click", (event) => {
    event.preventDefault();
    if (desiredPlaying || startPending) {
      userPause();
    } else {
      startAudio({ explicit: true });
    }
  });

  if (promptPlay) {
    promptPlay.addEventListener("click", (event) => {
      event.preventDefault();
      startAudio({ explicit: true });
    });
  }

  if (promptClose) {
    promptClose.addEventListener("click", (event) => {
      event.preventDefault();
      playRequest += 1;
      startPending = false;
      pendingExplicit = false;
      mutedByUser = true;
      setPreference("off");
      hidePrompt();
      disarmGestureStart();
    });
  }

  doc.addEventListener("visibilitychange", () => {
    if (!doc.hidden && desiredPlaying && audioContext && audioContext.state !== "running") {
      audioContext.resume().catch(() => {});
    }
  });

  syncUI(false);
  setupMediaSession();

  if (!ensureContext()) {
    mediaUnavailable = true;
    toggle.disabled = true;
    toggle.title = "此浏览器不支持背景配乐";
    return;
  }

  // Try immediately.  A blocked attempt leaves the prompt to appear and arms
  // the one-gesture fallback; an allowed one fades in by itself.
  if (!mutedByUser) {
    loadAudioBuffer().catch(() => {});
    window.setTimeout(() => {
      if (!mutedByUser) startAudio({ explicit: false });
    }, 180);
  }
})();
