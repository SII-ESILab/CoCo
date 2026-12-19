const S = {
  catalog: null,
  ws: null,
  frame: null,
  mapImg: null,
  mapKey: "",
  followEgo: true,
  zoom: 1.0,
  panX: 0,
  panY: 0,
  loadingStart: 0,
  loadingTimer: null,
};

const $ = (id) => document.getElementById(id);

function logEvent(msg) {
  const el = $("event-log");
  const ts = new Date().toLocaleTimeString("zh-CN", {hour12: false});
  el.textContent = `[${ts}] ${msg}\n` + el.textContent.slice(0, 1800);
}

function showError(msg) {
  const b = $("err-banner");
  if (!msg) { b.classList.remove("show"); b.textContent = ""; return; }
  b.textContent = msg;
  b.classList.add("show");
  logEvent("ERROR: " + msg);
}

function setLoading(show, text = "") {
  const m = $("loading-mask");
  if (show) {
    $("loading-text").textContent = text || "加载中...";
    if (!S.loadingStart) S.loadingStart = performance.now();
    m.classList.add("show");
    if (!S.loadingTimer) {
      S.loadingTimer = setInterval(() => {
        const s = ((performance.now() - S.loadingStart) / 1000).toFixed(1);
        $("loading-timer").textContent = `${s} s`;
      }, 100);
    }
  } else {
    m.classList.remove("show");
    S.loadingStart = 0;
    if (S.loadingTimer) { clearInterval(S.loadingTimer); S.loadingTimer = null; }
  }
}

/* Tabs */
document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".view-panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    $("panel-" + btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "leaderboard") loadLeaderboard();
  });
});

/* Status polling */
async function pollStatus() {
  try {
    const r = await fetch("/api/status");
    const d = await r.json();
    $("dot-render").className = "dot " + (d.render_online ? "on" : "err");
    const nLoaded = (d.render_info && d.render_info.loaded_scenes_count != null) ? d.render_info.loaded_scenes_count : 0;
    $("pill-render").innerHTML = `<span class="dot ${d.render_online ? 'on' : 'err'}"></span>3DGS 渲染 (${d.render_online ? '在线 · ' + nLoaded + ' 场景缓存' : '离线'})`;
    $("pill-vlm").innerHTML = `<span class="dot ${d.vlm_online ? 'on' : 'warn'}"></span>vLLM (${d.vlm_online ? '在线' : '未启动'})`;
  } catch (e) {}
}

/* Catalog loading */
async function loadCatalog() {
  const r = await fetch("/api/catalog");
  S.catalog = await r.json();
  const selSplit = $("sel-split");
  selSplit.innerHTML = "";
  for (const [id, info] of Object.entries(S.catalog.splits)) {
    const opt = document.createElement("option");
    opt.value = id;
    opt.textContent = `${info.label} (${info.num_scenes} 场景 / ${info.total_tasks} 任务)`;
    selSplit.appendChild(opt);
  }
  populateMethods();
  onSplitChange();
}

function populateMethods() {
  const groups = {};
  for (const m of S.catalog.methods) {
    (groups[m.group] = groups[m.group] || []).push(m);
  }
  for (const selId of ["sel-method", "batch-method"]) {
    const sel = $(selId);
    sel.innerHTML = "";
    for (const [g, items] of Object.entries(groups)) {
      const og = document.createElement("optgroup");
      og.label = g;
      for (const m of items) {
        const opt = document.createElement("option");
        opt.value = m.id;
        opt.textContent = m.name + (m.available ? "" : " [未安装权重]");
        opt.disabled = !m.available;
        og.appendChild(opt);
      }
      sel.appendChild(og);
    }
    sel.value = "citywalker";
  }
  onMethodChange();
}

function onSplitChange() {
  const sid = $("sel-split").value;
  const sp = S.catalog.splits[sid];
  $("split-desc").textContent = sp ? sp.description : "";
  $("kpi-proto-badge").textContent = sp ? sp.primary_sr_label : "";
  $("kpi-sr-label").textContent = `官方成功 (${sp ? sp.primary_sr_label : 'SR'})`;

  const selBucket = $("sel-bucket");
  selBucket.innerHTML = `<option value="all">全部难度/任务</option>`;
  const buckets = sid === "outdoor" ? ["short", "medium", "long"] : (sid === "indoor" ? ["easy", "hard"] : ["poi"]);
  for (const b of buckets) {
    const opt = document.createElement("option");
    opt.value = b; opt.textContent = b;
    selBucket.appendChild(opt);
  }
  populateScenes();
  updatePaperRefBox();
}

function populateScenes() {
  const sid = $("sel-split").value;
  const sp = S.catalog.splits[sid];
  const bucket = $("sel-bucket").value;
  const q = $("inp-search").value.trim().toLowerCase();
  const selScene = $("sel-scene");
  selScene.innerHTML = "";
  if (!sp) return;

  for (const sc of sp.scenes) {
    const matchingTasks = sc.tasks.filter(t => {
      if (bucket !== "all" && t.bucket !== bucket) return false;
      if (q && !sc.scene_id.toLowerCase().includes(q) && !(t.poi_name || "").toLowerCase().includes(q) && !t.task_id.toLowerCase().includes(q)) return false;
      return true;
    });
    if (matchingTasks.length === 0) continue;
    const opt = document.createElement("option");
    opt.value = sc.scene_id;
    const diffTag = sc.difficulty ? ` [${sc.difficulty}]` : "";
    opt.textContent = `${sc.scene_id}${diffTag} (${matchingTasks.length} 任务)`;
    selScene.appendChild(opt);
  }
  populateTasks();
}

function populateTasks() {
  const sid = $("sel-split").value;
  const scid = $("sel-scene").value;
  const bucket = $("sel-bucket").value;
  const q = $("inp-search").value.trim().toLowerCase();
  const sp = S.catalog.splits[sid];
  const selTask = $("sel-task");
  selTask.innerHTML = "";
  if (!sp || !scid) return;
  const sc = sp.scenes.find(s => s.scene_id === scid);
  if (!sc) return;
  for (const t of sc.tasks) {
    if (bucket !== "all" && t.bucket !== bucket) continue;
    if (q && !sc.scene_id.toLowerCase().includes(q) && !(t.poi_name || "").toLowerCase().includes(q) && !t.task_id.toLowerCase().includes(q)) continue;
    const opt = document.createElement("option");
    opt.value = t.task_id;
    const poi = t.poi_name ? ` · POI「${t.poi_name}」` : "";
    opt.textContent = `${t.task_id} · A* ${t.shortest_path_m}m [${t.bucket}]${poi}`;
    selTask.appendChild(opt);
  }
}

function onMethodChange() {
  const mid = $("sel-method").value;
  const m = (S.catalog?.methods || []).find(x => x.id === mid);
  $("method-desc").textContent = m ? m.description : "";
  updatePaperRefBox();
}

function updatePaperRefBox() {
  if (!S.catalog) return;
  const sid = $("sel-split").value;
  const mid = $("sel-method").value;
  const rows = S.catalog.paper_results[sid] || [];
  const row = rows.find(r => r.id === mid);
  const box = $("paper-ref-box");
  if (row) {
    let extra = "";
    if (row.sr_l != null && row.sr_m != null) extra = ` · L:${row.sr_l}% / M:${row.sr_m}% / H:${row.sr_h}%`;
    else if (row.sr_l != null) extra = ` · Easy:${row.sr_l}% / Hard:${row.sr_h}%`;
    box.innerHTML = `<strong>ABot-N1 论文基准参考（${row.method} · ${sid}）</strong><br/>SR: <b>${row.sr_all}%</b> · SPL: <b>${row.spl_all}%</b>${extra}`;
  } else {
    box.innerHTML = `当前方法 <b>${mid}</b> 为扩展 / CoCo 自研方案，可在「论文指标对齐与批量评测」页与论文各基线同表对比。`;
  }
}

/* WebSocket */
function connectWS() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws`);
  S.ws = ws;
  ws.onopen = () => {
    $("pill-ws").innerHTML = `<span class="dot on"></span>WS 在线`;
  };
  ws.onclose = () => {
    $("pill-ws").innerHTML = `<span class="dot err"></span>WS 断开`;
    setTimeout(connectWS, 2000);
  };
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "loading") {
      setLoading(true, msg.stage);
    } else if (msg.type === "error") {
      setLoading(false);
      showError(msg.message);
    } else if (msg.type === "status") {
      updateStatePill(msg.status, msg.running);
    } else if (msg.type === "frame") {
      setLoading(false);
      showError("");
      onFrame(msg);
    }
  };
}

function sendCmd(obj) {
  if (!S.ws || S.ws.readyState !== WebSocket.OPEN) { showError("WebSocket 未连接"); return; }
  S.ws.send(JSON.stringify(obj));
}

function updateStatePill(status, running) {
  const p = $("pill-state");
  const st = (status || "idle").toUpperCase();
  p.textContent = running ? "RUNNING" : st;
  p.className = "pill " + (
    st === "SUCCESS" ? "emerald" :
    st === "COLLISION" || st === "MAX_STEPS" ? "rose" :
    running ? "cyan" : "violet"
  );
}

function onFrame(f) {
  S.frame = f;
  updateStatePill(f.status, f.running);
  $("hud-scene-badge").textContent = `${f.split} · ${f.scene_id} / ${f.task_id}`;
  if (f.poi_name) {
    $("hud-poi-badge").style.display = "inline-flex";
    $("hud-poi-badge").textContent = `POI: ${f.poi_name}`;
  } else {
    $("hud-poi-badge").style.display = "none";
  }

  // Update 3-view RGB
  for (const v of ["left", "front", "right"]) {
    const img = $("img-" + v);
    const ph = $("ph-" + v);
    if (f.images && f.images[v]) {
      img.src = "data:image/jpeg;base64," + f.images[v];
      img.style.display = "block";
      ph.style.display = "none";
    }
  }
  const dpip = $("depth-pip");
  if (f.depth_front) {
    $("img-depth").src = "data:image/jpeg;base64," + f.depth_front;
    dpip.style.display = "block";
  } else {
    dpip.style.display = "none";
  }

  // Metrics HUD
  const m = f.metrics || {};
  $("hud-step").textContent = `Step ${m.step} / ${m.max_steps}`;
  $("hud-dist").textContent = `DTG ${m.distance_to_goal} m`;
  $("hud-lat").textContent = `Render ${m.render_ms}ms · Policy ${m.agent_ms}ms`;

  const srEl = $("kpi-sr");
  srEl.textContent = m.sr_official ? "PASS (1.0)" : (f.done ? "FAIL (0.0)" : "进行中");
  srEl.className = "v " + (m.sr_official ? "good" : (f.done ? "bad" : ""));
  $("kpi-raw-sr").textContent = `Raw arrive: ${m.raw_success ? 'YES' : 'NO'} (≤${m.arrive_threshold}m)`;
  $("kpi-spl").textContent = (m.spl_official * 100).toFixed(1) + "%";
  $("kpi-len").textContent = `Travel ${m.travel_length}m / A* ${m.shortest_path_length}m`;

  const cEl = $("kpi-coll");
  cEl.textContent = `${m.collisions} / ${m.collision_threshold}`;
  cEl.className = "v " + (m.collisions === 0 ? "good" : (m.collisions < m.collision_threshold ? "warn" : "bad"));
  $("kpi-coll-len").textContent = `Coll len: ${m.collision_path_length} m`;

  $("kpi-dtg").textContent = `${m.distance_to_goal} m`;
  $("kpi-min-dtg").textContent = `Min ${m.min_distance}m · Init ${m.initial_distance}m`;
  $("kpi-tcr").textContent = (m.tcr_new * 100).toFixed(1) + "%";
  $("kpi-dcr").textContent = (m.dcr_new * 100).toFixed(1) + "%";

  $("hud-mode-tag").textContent = (f.debug && f.debug.mode) ? f.debug.mode : f.method_id;
  $("debug-json").textContent = JSON.stringify(f.debug || {}, null, 2);

  if (f.done) {
    logEvent(`结束 [${f.status}] ${f.scene_id}/${f.task_id} · ${m.sr_label}=${m.sr_official} · SPL=${(m.spl_official*100).toFixed(1)}% · Coll=${m.collisions}`);
  }

  // Load occupancy map image if scene changed
  const mkey = `${f.split}/${f.scene_id}`;
  if (S.mapKey !== mkey) {
    S.mapKey = mkey;
    const im = new Image();
    im.onload = () => { S.mapImg = im; drawBEV(); };
    im.src = `/api/map/${encodeURIComponent(f.split)}/${encodeURIComponent(f.scene_id)}`;
  } else {
    drawBEV();
  }
}

/* World <-> Occupancy Map Pixel helpers (exact match to GaussianScene) */
function worldToMapUV(x, y, meta) {
  const u = (meta.TOP_LEFT_X - x) / meta.COORDINATE_RANGE_X;
  const v = (y - meta.TOP_LEFT_Y) / meta.COORDINATE_RANGE_Y;
  return [u, v];
}
function mapUVToWorld(u, v, meta) {
  const x = meta.TOP_LEFT_X - u * meta.COORDINATE_RANGE_X;
  const y = meta.TOP_LEFT_Y + v * meta.COORDINATE_RANGE_Y;
  return [x, y];
}

function drawBEV() {
  const canvas = $("bev-canvas");
  const rect = canvas.getBoundingClientRect();
  if (canvas.width !== Math.round(rect.width * devicePixelRatio) || canvas.height !== Math.round(rect.height * devicePixelRatio)) {
    canvas.width = Math.max(2, Math.round(rect.width * devicePixelRatio));
    canvas.height = Math.max(2, Math.round(rect.height * devicePixelRatio));
  }
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#030712";
  ctx.fillRect(0, 0, W, H);

  const f = S.frame;
  if (!f || !f.meta_data || !S.mapImg) {
    ctx.fillStyle = "#64748b";
    ctx.font = `${13 * devicePixelRatio}px Inter, sans-serif`;
    ctx.textAlign = "center";
    ctx.fillText("加载场景后显示顶视占用图与闭环轨迹", W / 2, H / 2);
    return;
  }

  const meta = f.meta_data;
  const imgW = S.mapImg.naturalWidth, imgH = S.mapImg.naturalHeight;
  const baseScale = Math.min((W * 0.94) / imgW, (H * 0.94) / imgH);
  const scale = baseScale * S.zoom;

  let cx = imgW / 2, cy = imgH / 2;
  if (S.followEgo && f.ego) {
    const [eu, ev] = worldToMapUV(f.ego.x, f.ego.y, meta);
    cx = eu * imgW;
    cy = ev * imgH;
  }
  const ox = W / 2 - cx * scale + S.panX;
  const oy = H / 2 - cy * scale + S.panY;

  const toCanvas = (wx, wy) => {
    const [u, v] = worldToMapUV(wx, wy, meta);
    return [ox + u * imgW * scale, oy + v * imgH * scale];
  };

  // Draw occupancy map
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(S.mapImg, ox, oy, imgW * scale, imgH * scale);
  ctx.imageSmoothingEnabled = true;

  // Draw GT A* reference path
  if (f.ref_path && f.ref_path.length > 1) {
    ctx.save();
    ctx.strokeStyle = "rgba(56, 189, 248, 0.72)";
    ctx.lineWidth = 2.0 * devicePixelRatio;
    ctx.setLineDash([6 * devicePixelRatio, 4 * devicePixelRatio]);
    ctx.beginPath();
    f.ref_path.forEach((pt, idx) => {
      const [px, py] = toCanvas(pt[0], pt[1]);
      if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    });
    ctx.stroke();
    ctx.restore();
  }

  // Draw Goal & Arrival circle
  if (f.goal) {
    const [gx, gy] = toCanvas(f.goal[0], f.goal[1]);
    const pxPerMeter = (imgW / meta.COORDINATE_RANGE_X) * scale;
    const thrR = (f.metrics?.arrive_threshold || 0.5) * pxPerMeter;
    ctx.save();
    ctx.strokeStyle = "rgba(52, 211, 153, 0.85)";
    ctx.fillStyle = "rgba(52, 211, 153, 0.16)";
    ctx.lineWidth = 2 * devicePixelRatio;
    ctx.beginPath();
    ctx.arc(gx, gy, Math.max(thrR, 6 * devicePixelRatio), 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#34d399";
    ctx.beginPath(); ctx.arc(gx, gy, 4 * devicePixelRatio, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  // Draw Executed Trajectory
  if (f.trajectory && f.trajectory.length > 1) {
    ctx.save();
    ctx.strokeStyle = "#34d399";
    ctx.lineWidth = 2.8 * devicePixelRatio;
    ctx.beginPath();
    f.trajectory.forEach((pt, idx) => {
      const [px, py] = toCanvas(pt[0], pt[1]);
      if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    });
    ctx.stroke();
    ctx.restore();
  }

  // Draw Predicted 5-Step Waypoints
  if (f.pred_waypoints && f.pred_waypoints.length > 0 && f.ego) {
    ctx.save();
    ctx.strokeStyle = "#a78bfa";
    ctx.fillStyle = "#c4b5fd";
    ctx.lineWidth = 2.2 * devicePixelRatio;
    const [ex, ey] = toCanvas(f.ego.x, f.ego.y);
    ctx.beginPath();
    ctx.moveTo(ex, ey);
    f.pred_waypoints.forEach(pt => {
      const [px, py] = toCanvas(pt[0], pt[1]);
      ctx.lineTo(px, py);
    });
    ctx.stroke();
    f.pred_waypoints.forEach(pt => {
      const [px, py] = toCanvas(pt[0], pt[1]);
      ctx.beginPath(); ctx.arc(px, py, 3.2 * devicePixelRatio, 0, Math.PI * 2); ctx.fill();
    });
    ctx.restore();
  }

  // Draw Collisions
  if (f.collision_points && f.collision_points.length > 0) {
    ctx.save();
    ctx.strokeStyle = "#fb7185";
    ctx.lineWidth = 2.6 * devicePixelRatio;
    const r = 5 * devicePixelRatio;
    f.collision_points.forEach(pt => {
      const [px, py] = toCanvas(pt[0], pt[1]);
      ctx.beginPath();
      ctx.moveTo(px - r, py - r); ctx.lineTo(px + r, py + r);
      ctx.moveTo(px + r, py - r); ctx.lineTo(px - r, py + r);
      ctx.stroke();
    });
    ctx.restore();
  }

  // Draw Ego Robot Arrow & Heading Cone
  if (f.ego) {
    const [ex, ey] = toCanvas(f.ego.x, f.ego.y);
    // Heading point 1.5m ahead in world
    const [fx, fy] = toCanvas(f.ego.x + Math.cos(f.ego.yaw) * 1.5, f.ego.y + Math.sin(f.ego.yaw) * 1.5);
    const ang = Math.atan2(fy - ey, fx - ex);
    ctx.save();
    ctx.translate(ex, ey);
    ctx.rotate(ang);
    // FOV cone
    ctx.fillStyle = "rgba(56, 189, 248, 0.16)";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, 28 * devicePixelRatio, -0.85, 0.85);
    ctx.closePath();
    ctx.fill();
    // Robot arrow
    ctx.fillStyle = "#fbbf24";
    ctx.strokeStyle = "#020617";
    ctx.lineWidth = 1.6 * devicePixelRatio;
    const s = 8 * devicePixelRatio;
    ctx.beginPath();
    ctx.moveTo(s * 1.35, 0);
    ctx.lineTo(-s * 0.85, -s * 0.78);
    ctx.lineTo(-s * 0.45, 0);
    ctx.lineTo(-s * 0.85, s * 0.78);
    ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  // Store inverse mapping for click-to-teleport
  canvas._bevTransform = { ox, oy, imgW, imgH, scale, meta };
}

/* Click-to-teleport & wheel zoom on BEV canvas */
$("bev-canvas").addEventListener("click", (ev) => {
  const canvas = $("bev-canvas");
  const tf = canvas._bevTransform;
  if (!tf) return;
  const rect = canvas.getBoundingClientRect();
  const cx = (ev.clientX - rect.left) * devicePixelRatio;
  const cy = (ev.clientY - rect.top) * devicePixelRatio;
  const u = (cx - tf.ox) / (tf.imgW * tf.scale);
  const v = (cy - tf.oy) / (tf.imgH * tf.scale);
  if (u < 0 || u > 1 || v < 0 || v > 1) return;
  const [wx, wy] = mapUVToWorld(u, v, tf.meta);
  logEvent(`传送 3DGS 视角至 (${wx.toFixed(2)}, ${wy.toFixed(2)})`);
  sendCmd({ cmd: "teleport", x: wx, y: wy });
});

$("bev-canvas").addEventListener("wheel", (ev) => {
  ev.preventDefault();
  S.zoom = Math.max(0.5, Math.min(8.0, S.zoom * (ev.deltaY < 0 ? 1.18 : 0.85)));
  drawBEV();
}, { passive: false });

$("btn-fit").onclick = () => { S.followEgo = false; S.zoom = 1.0; S.panX = 0; S.panY = 0; $("btn-follow").textContent = "跟随机器人: 关"; drawBEV(); };
$("btn-follow").onclick = () => { S.followEgo = !S.followEgo; $("btn-follow").textContent = "跟随机器人: " + (S.followEgo ? "开" : "关"); if (S.followEgo && S.zoom < 1.8) S.zoom = 2.4; drawBEV(); };
$("btn-zoom-in").onclick = () => { S.zoom = Math.min(8.0, S.zoom * 1.3); drawBEV(); };
$("btn-zoom-out").onclick = () => { S.zoom = Math.max(0.5, S.zoom / 1.3); drawBEV(); };

function exploreMove(dx_fwd, dy_left, dyaw_deg) {
  sendCmd({ cmd: "explore_move", dx_fwd, dy_left, dyaw_deg });
}

document.addEventListener("keydown", (ev) => {
  if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName)) return;
  if (!$("panel-studio").classList.contains("active")) return;
  const k = ev.key.toLowerCase();
  if (k === "w" || ev.key === "ArrowUp") { ev.preventDefault(); exploreMove(1.2, 0, 0); }
  else if (k === "s" || ev.key === "ArrowDown") { ev.preventDefault(); exploreMove(-1.0, 0, 0); }
  else if (k === "a" || ev.key === "ArrowLeft") { ev.preventDefault(); exploreMove(0, 0, 25); }
  else if (k === "d" || ev.key === "ArrowRight") { ev.preventDefault(); exploreMove(0, 0, -25); }
});

/* Control buttons */
function triggerLoad(autoStart) {
  const split = $("sel-split").value;
  const scene_id = $("sel-scene").value;
  const task_id = $("sel-task").value;
  const method = $("sel-method").value;
  const max_steps = parseInt($("inp-max-steps").value || "100", 10);
  const show_depth = $("chk-depth").checked;
  if (!scene_id || !task_id) { showError("请选择有效的场景和任务"); return; }
  S.followEgo = true; S.zoom = 2.2;
  $("btn-follow").textContent = "跟随机器人: 开";
  setLoading(true, `准备加载 ${split} / ${scene_id} / ${task_id} (${method})...`);
  sendCmd({ cmd: "load", split, scene_id, task_id, method, max_steps, show_depth, auto_start: autoStart });
}

$("btn-load").onclick = () => triggerLoad(false);
$("btn-load-run").onclick = () => triggerLoad(true);
$("btn-start").onclick = () => sendCmd({ cmd: "start" });
$("btn-pause").onclick = () => sendCmd({ cmd: "pause" });
$("btn-step").onclick = () => sendCmd({ cmd: "step" });
$("chk-depth").onchange = () => sendCmd({ cmd: "set_depth", show_depth: $("chk-depth").checked });

$("sel-split").onchange = onSplitChange;
$("sel-bucket").onchange = populateScenes;
$("inp-search").oninput = populateScenes;
$("sel-scene").onchange = populateTasks;
$("sel-method").onchange = onMethodChange;

/* Tab 2: Paper Alignment Leaderboard & Batch Eval */
function fmtVal(v, digits = 1) { return (v == null || Number.isNaN(v)) ? "—" : Number(v).toFixed(digits); }
function fmtDelta(d) {
  if (d == null) return "";
  const cls = Math.abs(d) <= 6 ? "ok" : "mid";
  const sign = d >= 0 ? "+" : "";
  return `<span class="badge-delta ${cls}">${sign}${d.toFixed(1)}</span>`;
}

async function loadLeaderboard() {
  const r = await fetch("/api/results");
  const data = await r.json();
  renderSplitTable("outdoor", "tbl-outdoor", data.paper.outdoor || [], data.reproduced || []);
  renderSplitTable("indoor", "tbl-indoor", data.paper.indoor || [], data.reproduced || []);
  renderSplitTable("poi", "tbl-poi", data.paper.poi || [], data.reproduced || []);
}

function renderSplitTable(split, tblId, paperRows, reproAll) {
  const tbl = $(tblId);
  const reproRows = reproAll.filter(x => x.split === split);
  // Keep latest full/largest run per method
  const bestByMethod = {};
  for (const r of reproRows) {
    const prev = bestByMethod[r.method];
    if (!prev || (r.reproduced.count || 0) > (prev.reproduced.count || 0)) bestByMethod[r.method] = r;
  }

  let head = "";
  if (split === "outdoor") {
    head = `<tr><th>方法 (来源)</th><th>样本数</th><th>SR&lt;3col All</th><th>L (5-20m)</th><th>M (20-35m)</th><th>H (35-50m)</th><th>SPL All</th><th>论文对比 ΔSR</th></tr>`;
  } else if (split === "indoor") {
    head = `<tr><th>方法 (来源)</th><th>样本数</th><th>SR&lt;1col All</th><th>Easy (L)</th><th>Hard (H)</th><th>SPL All</th><th>论文对比 ΔSR</th></tr>`;
  } else {
    head = `<tr><th>方法 (来源)</th><th>样本数</th><th>SR&lt;2m</th><th>SPL</th><th>论文对比 ΔSR</th></tr>`;
  }

  let body = "";
  const seen = new Set();
  for (const p of paperRows) {
    const rep = bestByMethod[p.id];
    seen.add(p.id);
    if (split === "outdoor") {
      body += `<tr><td>${p.method} <span class="pill">论文</span></td><td>225</td><td>${fmtVal(p.sr_all)}</td><td>${fmtVal(p.sr_l)}</td><td>${fmtVal(p.sr_m)}</td><td>${fmtVal(p.sr_h)}</td><td>${fmtVal(p.spl_all)}</td><td>—</td></tr>`;
      if (rep) {
        const rr = rep.reproduced;
        body += `<tr class="repro"><td>↳ ${p.method} <span class="pill cyan">本机复现</span></td><td>${rr.count}</td><td><b>${fmtVal(rr.sr_all)}</b></td><td>${fmtVal(rr.sr_l)}</td><td>${fmtVal(rr.sr_m)}</td><td>${fmtVal(rr.sr_h)}</td><td><b>${fmtVal(rr.spl_all)}</b></td><td>${fmtDelta(rep.delta?.sr_all)}</td></tr>`;
      }
    } else if (split === "indoor") {
      body += `<tr><td>${p.method} <span class="pill">论文</span></td><td>240</td><td>${fmtVal(p.sr_all)}</td><td>${fmtVal(p.sr_l)}</td><td>${fmtVal(p.sr_h)}</td><td>${fmtVal(p.spl_all)}</td><td>—</td></tr>`;
      if (rep) {
        const rr = rep.reproduced;
        body += `<tr class="repro"><td>↳ ${p.method} <span class="pill cyan">本机复现</span></td><td>${rr.count}</td><td><b>${fmtVal(rr.sr_all)}</b></td><td>${fmtVal(rr.sr_l)}</td><td>${fmtVal(rr.sr_h)}</td><td><b>${fmtVal(rr.spl_all)}</b></td><td>${fmtDelta(rep.delta?.sr_all)}</td></tr>`;
      }
    } else {
      body += `<tr><td>${p.method} <span class="pill">论文</span></td><td>163</td><td>${fmtVal(p.sr_all)}</td><td>${fmtVal(p.spl_all)}</td><td>—</td></tr>`;
      if (rep) {
        const rr = rep.reproduced;
        body += `<tr class="repro"><td>↳ ${p.method} <span class="pill cyan">本机复现</span></td><td>${rr.count}</td><td><b>${fmtVal(rr.sr_all)}</b></td><td><b>${fmtVal(rr.spl_all)}</b></td><td>${fmtDelta(rep.delta?.sr_all)}</td></tr>`;
      }
    }
  }

  // Add non-paper methods (CoCo, MBRA, FlowPilot, S2E-BC, VLM-Agent, Direct)
  for (const [mid, rep] of Object.entries(bestByMethod)) {
    if (seen.has(mid)) continue;
    const rr = rep.reproduced;
    const ours = mid === "coap";
    const name = ours ? "CoCo" : mid;
    const cls = ours ? "ours" : "repro";
    const tag = ours ? `<span class="pill emerald">Ours</span>` : `<span class="pill violet">扩展</span>`;
    const metric = value => fmtVal(value, ours ? 2 : 1);
    if (split === "outdoor") {
      body += `<tr class="${cls}"><td>${name} ${tag}</td><td>${rr.count}</td><td><b>${metric(rr.sr_all)}</b></td><td>${metric(rr.sr_l)}</td><td>${metric(rr.sr_m)}</td><td>${metric(rr.sr_h)}</td><td><b>${metric(rr.spl_all)}</b></td><td>—</td></tr>`;
    } else if (split === "indoor") {
      body += `<tr class="${cls}"><td>${name} ${tag}</td><td>${rr.count}</td><td><b>${metric(rr.sr_all)}</b></td><td>${metric(rr.sr_l)}</td><td>${metric(rr.sr_h)}</td><td><b>${metric(rr.spl_all)}</b></td><td>—</td></tr>`;
    } else {
      body += `<tr class="${cls}"><td>${name} ${tag}</td><td>${rr.count}</td><td><b>${metric(rr.sr_all)}</b></td><td><b>${metric(rr.spl_all)}</b></td><td>—</td></tr>`;
    }
  }
  tbl.innerHTML = `<thead>${head}</thead><tbody>${body}</tbody>`;
}

async function pollBatchStatus() {
  try {
    const r = await fetch("/api/batch_eval/status");
    const s = await r.json();
    const line = $("batch-status-line");
    const log = $("batch-log");
    if (s.running) {
      line.textContent = `运行中: split=${s.split} method=${s.method} · 已完成 ${s.done_tasks} 任务 · 已耗时 ${s.elapsed_s}s`;
      log.style.display = "block";
      log.textContent = s.log_tail || "";
    } else if (s.output_dir) {
      line.textContent = `上次任务已结束 (rc=${s.returncode}): split=${s.split} method=${s.method} · 完成 ${s.done_tasks} 任务 · 耗时 ${s.elapsed_s}s`;
      log.style.display = "block";
      log.textContent = s.log_tail || "";
    }
  } catch (e) {}
}

$("btn-batch-start").onclick = async () => {
  const split = $("batch-split").value;
  const method = $("batch-method").value;
  const max_tasks = parseInt($("batch-max-tasks").value || "0", 10) || null;
  const r = await fetch("/api/batch_eval", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ split, method, max_tasks }),
  });
  const d = await r.json();
  if (!d.ok) alert(d.error || "启动失败");
  pollBatchStatus();
};
$("btn-batch-stop").onclick = async () => { await fetch("/api/batch_eval/stop", { method: "POST" }); pollBatchStatus(); };
$("btn-refresh-lb").onclick = loadLeaderboard;

/* Boot */
(async () => {
  await loadCatalog();
  connectWS();
  pollStatus();
  setInterval(pollStatus, 5000);
  setInterval(pollBatchStatus, 4000);
  window.addEventListener("resize", drawBEV);
})();
