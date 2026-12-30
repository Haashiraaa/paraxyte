// The 3D picture: every file with an issue stands on a platform, and the picked one turns to the front.
// The page works without this script. It reads which issue is picked from the address, as the styles do.
{
  // the colors of the levels are in the styles, so that the list and the picture always show the same one
  const styles = getComputedStyle(document.documentElement);
  const COLOR = Object.fromEntries(["critical", "high", "medium", "low"].map(level => {
    const hex = styles.getPropertyValue(`--${level}`).trim();
    return [level, [1, 3, 5].map(at => parseInt(hex.slice(at, at + 2), 16))];
  }));
  const VIOLET = [140, 112, 255], AQUA = [98, 240, 223], WHITE = [255, 255, 255];
  const RADIUS = 1.75, EDGE = 2.95, TOP = 3.27, YAW = -.55, PITCH = .24;
  const MOST = 7;               // files on the platform at once
  const FULL = Math.PI * 2;
  const rgba = (c, alpha) => `rgba(${c[0]},${c[1]},${c[2]},${alpha})`;
  const mix = (a, b, t) => a + (b - a) * t;
  const clamp = (value, low, high) => Math.max(low, Math.min(high, value));

  class Scene {
    constructor(canvas, data, onPick) {
      Object.assign(this, data, { canvas, onPick, g: canvas.getContext("2d"), hits: [], shown: () => true });
      Object.assign(this, { yaw: YAW, home: YAW, goal: YAW, pitch: PITCH, rest: 0, since: 0, time: 0, pop: 1, at: 0, picked: 0 });
      this.tint = AQUA;
      this.still = matchMedia("(prefers-reduced-motion: reduce)").matches;
      this.spots = clamp(this.files.length, 5, MOST);
      this.motes = Array.from({ length: 60 }, (_, i) => ({ angle: i * 2.4, radius: .4 + (i * 37 % 100) / 42, speed: .04 + (i * 53 % 100) / 1200, start: (i * 71 % 100) / 100, sprite: this.sprite(i % 2 ? AQUA : VIOLET) }));
      this.spark = this.sprite(WHITE);
      this.listen();
      new ResizeObserver(() => { this.size(); this.draw(); }).observe(canvas);
      if (!this.still) this.run();
    }

    run() {
      let last = 0;
      const step = now => {
        requestAnimationFrame(step);
        const passed = now - last;
        if (passed < (this.busy() ? 0 : 30)) return;       // half the frames are enough while it only sways
        last = now;
        if (!this.width || scrollY > this.canvas.getBoundingClientRect().bottom + scrollY) return;
        this.move(Math.min(.05, passed / 1000));
        this.draw();
      };
      requestAnimationFrame(step);
    }
    busy() { return this.down || this.pop < 1 || Math.abs(this.aim() - this.at) > .01; }

    size() {
      const box = this.canvas.getBoundingClientRect(), sharp = Math.min(2, devicePixelRatio || 1);
      this.width = box.width; this.height = box.height;
      this.canvas.width = box.width * sharp; this.canvas.height = box.height * sharp;
      this.g.setTransform(sharp, 0, 0, sharp, 0, 0);
    }

    sprite(color) {
      const canvas = document.createElement("canvas"), g = canvas.getContext("2d");
      canvas.width = canvas.height = 32;
      const fade = g.createRadialGradient(16, 16, 0, 16, 16, 16);
      fade.addColorStop(0, rgba(color, .9)); fade.addColorStop(.25, rgba(color, .35)); fade.addColorStop(1, rgba(color, 0));
      g.fillStyle = fade; g.fillRect(0, 0, 32, 32);
      return canvas;
    }

    // ---- picking and turning ----

    pick(issue) {
      this.picked = issue;
      this.goal = YAW; this.rest = 0;
      this.pop = this.still ? 1 : 0;
      if (this.still) { this.tint = this.level(); this.at = this.aim(); this.yaw = YAW; this.draw(); }
    }
    level() { return COLOR[this.issues[this.picked]?.severity] ?? AQUA; }
    wraps() { return this.files.length >= 5 && this.files.length <= MOST; }

    // the place of the picked file, going the shortest way around
    aim() {
      const count = this.files.length, file = this.issues[this.picked]?.file ?? 0;
      return this.wraps() ? file + Math.round((this.at - file) / count) * count : file;
    }

    move(passed) {
      this.time += passed;
      this.pop = Math.min(1, this.pop + passed * 1.8);
      const level = this.level();
      this.tint = this.tint.map((part, i) => mix(part, level[i], Math.min(1, passed * 7)));
      this.at += (this.aim() - this.at) * Math.min(1, passed * 5);
      if (this.down) return;
      if (this.rest > 0) { this.rest -= passed; this.home = this.yaw; this.since = this.time; return; }
      if (this.goal !== null) this.home += (this.goal - this.home) * Math.min(1, passed * 4);
      this.yaw = this.home + Math.sin((this.time - this.since) * .45) * .22;
    }

    listen() {
      const canvas = this.canvas;
      const place = event => { const box = canvas.getBoundingClientRect(); return [event.clientX - box.left, event.clientY - box.top]; };
      canvas.addEventListener("pointerdown", event => {
        this.down = { x: event.clientX, y: event.clientY, yaw: this.yaw, pitch: this.pitch, far: 0 };
        canvas.setPointerCapture(event.pointerId);
      });
      canvas.addEventListener("pointermove", event => {
        const down = this.down;
        if (!down) { canvas.style.cursor = this.near(place(event)) < 0 ? "grab" : "pointer"; return; }
        const x = event.clientX - down.x, y = event.clientY - down.y;
        down.far = Math.max(down.far, Math.hypot(x, y));
        if (down.far < 6) return;
        this.yaw = down.yaw + x * .008; this.pitch = clamp(down.pitch + y * .005, -.05, 1.1);
        this.rest = 2.5; this.goal = null; canvas.style.cursor = "grabbing";
        if (this.still) this.draw();
      });
      canvas.addEventListener("pointerup", event => {
        const issue = this.down?.far < 6 ? this.near(place(event)) : -1;
        this.down = null;
        if (issue >= 0) this.onPick(issue);
      });
      canvas.addEventListener("pointercancel", () => { this.down = null; });
    }

    near([x, y]) {
      let best = -1, closest = 14;
      for (const hit of this.hits) {
        const away = Math.hypot(hit.x - x, hit.y - y) - hit.size;
        if (away < closest) { closest = away; best = hit.issue; }
      }
      return best;
    }

    // ---- from 3D to the screen ----

    tilt(y, front) {
      const near = y * Math.sin(this.pitch) + front * Math.cos(this.pitch);
      return { up: y * Math.cos(this.pitch) - front * Math.sin(this.pitch), near, grow: 9 / (9 - near) };
    }
    point([x, y, z]) {
      const right = x * Math.cos(this.yaw) + z * Math.sin(this.yaw), front = z * Math.cos(this.yaw) - x * Math.sin(this.yaw);
      const { up, near, grow } = this.tilt(y, front), scale = this.zoom * grow;
      return [this.width / 2 + right * scale, this.middle - up * scale, scale, near];
    }
    // as large as the space allows, with the name above the picked file and the whole platform in sight
    fit() {
      const above = 34, below = 12;         // pixels
      const heights = [[TOP, RADIUS - .6], [TOP, RADIUS + .5], [0, -EDGE - .1], [-.1, EDGE + .1]].map(place => { const { up, grow } = this.tilt(...place); return up * grow; });
      const top = Math.max(...heights), bottom = Math.min(...heights), room = this.height - above - below;
      this.zoom = Math.min(this.width / 6.3, room / (top - bottom));
      this.middle = above + (room - (top - bottom) * this.zoom) / 2 + top * this.zoom;
    }
    trace(points, close) {
      this.g.beginPath();
      for (const point of points) { const [x, y] = this.point(point); this.g.lineTo(x, y); }
      if (close) this.g.closePath();
    }
    fill(points, style) { this.trace(points, true); this.g.fillStyle = style; this.g.fill(); }
    line(points, style, width, close) { this.trace(points, close); this.g.strokeStyle = style; this.g.lineWidth = width; this.g.stroke(); }
    arc(radius, height = 0, from = 0, to = FULL, pieces = 72) {
      return Array.from({ length: pieces + 1 }, (_, i) => { const angle = mix(from, to, i / pieces); return [Math.sin(angle) * radius, height, Math.cos(angle) * radius]; });
    }
    glow(point, sprite, size, alpha) {
      const [x, y, scale] = this.point(point), radius = size * scale;
      this.g.globalAlpha = alpha; this.g.drawImage(sprite, x - radius, y - radius, radius * 2, radius * 2); this.g.globalAlpha = 1;
    }

    // light added to light turns white or yellow, so what must keep its own color is painted over it
    solid(paint) { this.g.globalCompositeOperation = "source-over"; paint(); this.g.globalCompositeOperation = "lighter"; }

    // ---- drawing ----

    draw() {
      const g = this.g;
      if (!this.width) return;
      g.clearRect(0, 0, this.width, this.height);
      g.lineJoin = g.lineCap = "round";
      g.globalCompositeOperation = "lighter";
      this.fit();
      this.hits = [];
      this.platform();
      if (this.files.length) this.standing();
      this.dust();
      g.globalCompositeOperation = "source-over";
    }

    platform() {
      const g = this.g, [x, y, scale] = this.point([0, 0, 0]), size = EDGE * 1.15 * scale;
      g.save(); g.translate(x, y); g.scale(1, Math.max(.05, Math.sin(this.pitch)));
      const light = g.createRadialGradient(0, 0, 0, 0, 0, size);
      light.addColorStop(0, "rgba(124,86,255,.5)"); light.addColorStop(.45, "rgba(96,62,220,.2)"); light.addColorStop(1, "rgba(80,50,200,0)");
      g.fillStyle = light; g.beginPath(); g.arc(0, 0, size, 0, FULL); g.fill(); g.restore();
      for (const radius of [.9, RADIUS, 2.5]) this.line(this.arc(radius), rgba(VIOLET, .3), 1);
      for (let i = 0; i < 72; i++) {
        const angle = i / 72 * FULL, long = i % 6 === 0, inner = EDGE - (long ? .13 : .05);
        this.line([[Math.sin(angle) * inner, 0, Math.cos(angle) * inner], [Math.sin(angle) * EDGE, 0, Math.cos(angle) * EDGE]], rgba(VIOLET, long ? .8 : .35), 1);
      }
      for (let i = 0; i < 24; i++) {
        const from = i / 24 * FULL, to = from + FULL / 24 * .78, top = this.arc(EDGE + .1, 0, from, to, 5);
        this.fill([...top, ...this.arc(EDGE + .1, -.1, from, to, 5).reverse()], rgba(VIOLET, .28));
        this.line(top, rgba(VIOLET, .85), 1.4);
      }
      for (let i = 0; i < 14; i++) this.fill([[0, 0, 0], ...this.arc(EDGE, 0, this.time * .5 - i * .06, this.time * .5 - i * .06 - .062, 2)], rgba(this.tint, .13 * (1 - i / 14)));
      this.line(this.arc(.42, .02), rgba(this.tint, .9), 1.4);
      this.fill(this.arc(.22, .02), rgba(this.tint, .5));
    }

    dust() {
      for (const mote of this.motes) {
        const way = (mote.start + this.time * mote.speed) % 1, angle = mote.angle + this.time * .05;
        this.glow([Math.sin(angle) * mote.radius, way * 2.6, Math.cos(angle) * mote.radius], mote.sprite, .045, Math.sin(way * Math.PI) * .8);
      }
    }

    // every file that has a place now, from the back to the front
    standing() {
      const count = this.files.length, live = this.issues[this.picked].file, labels = [];
      const all = this.files.map((file, index) => {
        let steps = index - this.at;
        if (this.wraps()) steps -= Math.round(steps / count) * count;
        return { file, index, steps, angle: steps / this.spots * FULL, live: index === live };
      }).filter(one => Math.abs(one.steps) <= this.spots / 2);
      for (const one of all) one.depth = this.point([Math.sin(one.angle - this.yaw * .55), 0, Math.cos(one.angle - this.yaw * .55)])[3];
      for (const one of all.sort((a, b) => a.depth - b.depth)) labels.push({ ...this.stand(one), next: Math.abs(one.steps) < 1.5 });
      this.names(labels.filter(label => label.live || label.next));      // further back they would lie on other files
    }

    stand({ file, index, angle, live }) {
      const near = Math.max(0, Math.cos(angle)) ** 3, size = .62 + .5 * near, width = 1.62 * size, height = 2.2 * size, deep = .24 * size;
      const lift = .42 + near * .22 + (live ? Math.sin(this.time) * .03 : 0), out = RADIUS + near * .1;
      const turned = angle - this.yaw * .55, cos = Math.cos(turned), sin = Math.sin(turned);
      const put = (x, y, z) => [sin * (out + z) + cos * x, y + lift, cos * (out + z) - sin * x];
      const color = live ? this.tint : VIOLET;
      this.fill([put(-width * .12, -lift, 0), put(width * .12, -lift, 0), put(width / 2, 0, 0), put(-width / 2, 0, 0)], rgba(color, live ? .16 : .09));
      this.line(this.arc(.2, .01, 0, FULL, 20).map(([x, y, z]) => [x + sin * out, y, z + cos * out]), rgba(color, .8), 1.3);
      this.block({ file, index, put, width, height, deep, live, power: live ? 1 : .55 + near * .35 });
      const mine = this.issues.map((issue, i) => i).filter(i => this.issues[i].file === index), first = mine.find(i => this.shown(i));
      const [x, y] = this.point(put(0, height + .13, 0)), [left] = this.point(put(-width / 2, height, 0)), [right] = this.point(put(width / 2, height, 0));
      if (!live && first !== undefined) { const [a, b, scale] = this.point(put(0, height / 2, 0)); this.hits.push({ issue: first, x: a, y: b, size: width * .4 * scale }); }
      return { name: file.name, count: mine.length, x, y: Math.max(18, y), live, left: Math.min(left, right), right: Math.max(left, right) };
    }

    // one file as a block of glass, with its lines on the front. The picked file has the color of the picked issue
    block({ file, index, put, width, height, deep, live, power }) {
      const g = this.g, side = z => [put(-width / 2, height, z), put(width / 2, height, z), put(width / 2, 0, z), put(-width / 2, 0, z)];
      const edge = live ? this.tint : VIOLET, rim = live ? this.tint : [190, 172, 255], text = live ? this.tint.map(part => mix(part, 215, .45)) : [176, 160, 255];
      const [light, middle, low] = live ? [this.tint, this.tint, this.tint] : [[140, 108, 255], [84, 84, 240], [70, 190, 240]];
      const front = side(deep / 2), back = side(-deep / 2), [a, b] = [this.point(front[0]), this.point(front[2])];
      const glass = g.createLinearGradient(a[0], a[1], b[0], b[1]);
      glass.addColorStop(0, rgba(light, .32 * power)); glass.addColorStop(.55, rgba(middle, .13 * power)); glass.addColorStop(1, rgba(low, .22 * power));
      this.fill(back, live ? rgba(edge, .08) : `rgba(70,46,190,${.22 * power})`); this.line(back, rgba(edge, .4 * power), 1, true);
      this.walls(front, back, i => rgba(edge, (i ? .24 : .42) * power));
      for (let i = 0; i < 4; i++) this.line([front[i], back[i]], rgba(edge, .8 * power), 1);

      const step = (height - .24) / Math.max(40, file.rows.length), room = width - .24;
      const bar = (row, z) => {
        const [indent, length] = file.rows[row], from = -room / 2 + Math.min(.88, indent / 80) * room, to = Math.min(room / 2, from + Math.max(6, length) / 80 * room);
        const top = height - .12 - row * step, bottom = top - step * .5;
        return [put(from, top, z), put(to, top, z), put(to, bottom, z), put(from, bottom, z)];
      };
      file.rows.forEach(([, length], row) => {
        if (!length) return;
        if (live) this.fill(bar(row, -deep / 2), rgba(edge, .14));
        this.fill(bar(row, deep / 2), rgba(text, live ? .34 : .5 * power));
      });
      this.fill(front, glass); if (live) this.line(front, rgba(rim, .22), 8, true);
      const outline = () => this.line(front, rgba(rim, .95 * power), live ? 2 : 1.5, true);
      if (live) this.solid(outline); else outline();
      if (live) this.scan(put, width, height, deep);
      this.marks(index, bar, deep, live, power);
      if (live && this.issues[this.picked].row < 0) this.line(front, rgba(COLOR[this.issues[this.picked].severity], .5), 6, true);
    }

    walls(one, other, style) { for (let i = 0; i < 4; i++) { const next = (i + 1) % 4; this.fill([one[i], one[next], other[next], other[i]], style(i)); } }

    scan(put, width, height, deep) {
      const y = height * (1 - this.time * .16 % 1), z = deep / 2;
      this.fill([put(-width / 2, y, z), put(width / 2, y, z), put(width / 2, y, -z), put(-width / 2, y, -z)], rgba(this.tint, .24));
      this.line([put(-width / 2, y, z), put(width / 2, y, z)], rgba(this.tint, .7), 1);
    }

    // the lines with an issue. The picked one comes last, to lie on top of the others
    marks(index, bar, deep, live, power) {
      this.issues.forEach(({ file, row, severity }, issue) => {
        if (file !== index || row < 0 || !this.shown(issue) || issue === this.picked) return;
        const corners = bar(row, deep / 2 + .01), color = COLOR[severity];
        this.line([corners[0], corners[1]], rgba(color, .28 * power), 6); this.fill(corners, rgba(color, power));
        if (!live) return;
        const [left, top] = this.point(corners[0]), [right, bottom] = this.point(corners[1]);
        for (let i = 0; i <= 4; i++) this.hits.push({ issue, x: mix(left, right, i / 4), y: mix(top, bottom, i / 4), size: 2 });
      });
      const { file, row, severity } = this.issues[this.picked];
      if (file === index && row >= 0) this.raise(bar(row, deep / 2), bar(row, deep / 2 + .55 * (1 - (1 - this.pop) ** 3)), COLOR[severity]);
    }

    // the picked line slides out of the glass as a solid bar
    raise(start, end, color) {
      const thick = corners => corners.map(([x, y, z], i) => [x, y + (i < 2 ? .035 : -.035), z]);
      const front = thick(end);
      this.walls(thick(start), front, () => rgba(color, .34));
      this.line(front, rgba(color, .35), 18, true);
      this.solid(() => { this.fill(front, rgba(color.map(part => mix(part, 255, .18)), 1)); this.line(front, rgba(color, 1), 2.5, true); });
    }

    // names never lie on the picked file or on each other: the nearest ones win
    names(labels) {
      const g = this.g, main = labels.find(label => label.live), placed = [];
      g.textAlign = "center"; g.globalCompositeOperation = "source-over";
      for (const { name, count, x, y, live } of labels.reverse().sort((a, b) => b.live - a.live)) {
        const text = `${name.length > 30 ? "…" + name.slice(-29) : name}  ${count}`;
        g.font = `600 ${live ? 15 : 13}px "JetBrains Mono", monospace`;
        const half = g.measureText(text).width / 2, over = one => Math.abs(one.x - x) < one.half + half + 8 && Math.abs(one.y - y) < 18;
        if (!live && (placed.some(over) || main && x + half > main.left - 8 && x - half < main.right + 8 || x - half < 0 || x + half > this.width)) continue;
        placed.push({ x, y, half });
        g.fillStyle = live ? "#fff" : "rgba(205,192,240,.85)"; g.fillText(text, x, y);
      }
      g.globalCompositeOperation = "lighter";
    }
  }

  const data = JSON.parse(document.getElementById("scene-data").textContent);
  const go = issue => location.replace(`#issue-${issue + 1}`);
  const current = () => { const issue = Number(/^#issue-(\d+)$/.exec(location.hash)?.[1]) - 1; return data.issues[issue] ? issue : 0; };
  const level = () => document.querySelector("input[name=level]:checked")?.value || "";
  const shown = issue => !level() || data.issues[issue].severity === level();
  const scene = new Scene(document.querySelector("canvas"), data, go);
  scene.shown = shown;

  // the arrows and "3 of 12" follow the filter
  const steps = () => {
    const all = data.issues.map((_, issue) => issue).filter(shown);
    document.querySelectorAll("article").forEach((article, issue) => {
      const place = all.indexOf(issue);
      if (place < 0) return;
      const [back, next] = article.querySelectorAll(".step");
      article.querySelector(".place").textContent = `${place + 1} of ${all.length}`;
      back.href = `#issue-${all.at(place - 1) + 1}`; next.href = `#issue-${all[(place + 1) % all.length] + 1}`;
    });
    return all;
  };
  const follow = () => {
    const list = document.querySelector(".list"), row = document.querySelector(`.row-${current() + 1}`);
    scene.pick(current());
    if (data.issues.length) document.querySelector(".details").className = `details ${data.issues[current()].severity}`;
    if (!row) return;
    document.querySelectorAll(".row").forEach(one => one.setAttribute("aria-current", one === row));
    if (list.scrollHeight > list.clientHeight + 1) list.scrollTo({ top: row.offsetTop - list.clientHeight / 2, behavior: scene.still ? "auto" : "smooth" });
  };
  document.querySelectorAll("input[name=level]").forEach(input => input.addEventListener("change", () => {
    const all = steps();
    if (all.includes(current())) follow(); else go(all[0]);
  }));
  addEventListener("hashchange", follow);
  steps(); follow();
  scene.at = scene.aim();
}
