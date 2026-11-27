(function () {
  const SPEED = 8;                       // sekundy filmu na sekundę testu
  const DUR = { 'EtQOMnrTMKA': 330 };    // sztuczna długość jednego filmu
  window.__ytCalls = [];
  class Player {
    constructor(id, o) {
      window.__ytPlayer = this;
      this.o = o; this.v = o.videoId; this.t = o.playerVars.start || 0; this.end = o.playerVars.end;
      this.s = -1; this.r = 1; this.last = performance.now();
      const el = document.getElementById(id), f = document.createElement('div');
      f.id = id; f.style.cssText = 'position:absolute;inset:0;display:grid;place-items:center;color:#fff;font:600 20px sans-serif;background:linear-gradient(135deg,#3a4152,#1f2430)';
      el.replaceWith(f); this.f = f;
      __ytCalls.push(['new', this.v, this.t, this.end]);
      setTimeout(() => { this.set(5); o.events.onReady({ target: this }); }, 60);
      setInterval(() => this.tick(), 40);
    }
    tick() {
      const now = performance.now(), dt = (now - this.last) / 1000; this.last = now;
      if (this.s === 1) { this.t += dt * SPEED * this.r; const e = Math.min(this.end ?? Infinity, this.getDuration()); if (this.t >= e) { this.t = e; this.set(0); } }
      this.f.textContent = `${this.v} · ${this.t.toFixed(1)} s · stan ${this.s}`;
    }
    set(s) { if (this.s === s) return; this.s = s; this.o.events.onStateChange && this.o.events.onStateChange({ data: s, target: this }); }
    cueVideoById(o) { __ytCalls.push(['cue', o.videoId, o.startSeconds, o.endSeconds]); this.v = o.videoId; this.t = o.startSeconds || 0; this.end = o.endSeconds; this.set(5); }
    loadVideoById(o) { __ytCalls.push(['load', o.videoId, o.startSeconds, o.endSeconds]); this.v = o.videoId; this.t = o.startSeconds || 0; this.end = o.endSeconds; this.set(3); setTimeout(() => this.set(1), 80); }
    seekTo(t) { __ytCalls.push(['seek', +t.toFixed(2)]); this.t = t; }
    playVideo() { __ytCalls.push(['play']); if (this.s !== 1) this.set(1); }
    pauseVideo() { __ytCalls.push(['pause']); if (this.s === 1 || this.s === 3) this.set(2); }
    getPlayerState() { return this.s; }
    getCurrentTime() { return this.t; }
    getDuration() { return DUR[this.v] || 5000; }
    getVideoData() { return { video_id: this.v }; }
    setPlaybackRate(r) { __ytCalls.push(['rate', r]); this.r = r; }
    getPlaybackRate() { return this.r; }
  }
  window.YT = { Player };
  setTimeout(() => window.onYouTubeIframeAPIReady && window.onYouTubeIframeAPIReady(), 30);
})();
