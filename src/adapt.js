// Adaptive resolution: hold frame rate by scaling the picture, but only while that helps.
const WINDOW = 40, HITCHES = 4, SLOW = 18.4, FLOOR = .65;
export class Adapt {
  constructor() { this.scale = 1; this.ms = []; this.ok = 0; this.cap = Infinity; this.wait = 0; this.raised = false; this.limit = SLOW; this.from = null; }
  // takes one frame time in seconds; true when the scale has changed
  frame(dt) {
    if (dt > .2 || this.ms.push(dt * 1000) < WINDOW) return false;
    // loading, shader compiles and resizes stall a few frames: leave the slowest out, or each stall would cost sharpness
    const ms = this.ms.sort((a, b) => a - b).slice(0, WINDOW - HITCHES).reduce((a, b) => a + b) / (WINDOW - HITCHES), was = this.scale; this.ms = [];
    if (ms < 17.4) this.limit = SLOW;
    if (this.wait > 0 && --this.wait === 0) this.cap = Infinity;   // a failed raise is tried again after a minute or so
    if (ms > this.limit) {
      this.ok = 0; if (this.raised) { this.cap = was; this.wait = 90; } this.raised = false; this.from ??= { scale: was, ms };
      if (was > FLOOR) this.scale = Math.max(FLOOR, was * Math.max(.8, 15.6 / ms));
      else if (ms > this.from.ms * .95) { this.scale = this.from.scale; this.limit = ms * 1.08; this.from = null; }   // no faster for it: a 30 Hz or power-saving limit, so be sharp
    } else {
      this.from = null; this.ok++; if (this.ok > 6) this.raised = false;
      if (this.ok > 8 && was < 1 && Math.min(1, was * 1.08) < this.cap) { this.scale = Math.min(1, was * 1.08); this.raised = true; this.ok = 0; }
    }
    return this.scale !== was;
  }
}
