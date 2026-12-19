(() => {
  const $ = id => document.getElementById(id);
  const state = {
    ws: null,
    episodes: { train: [], validation: [], test: [], meta: {} },
    skills: [],
    selectedSkill: null,
    mode: 'code-only',
    running: false,
    showDepth: false,
    showBoxes: true,
    headingUp: true,
    bevScale: 22,   // px per meter
    lastFrame: null,
    prevFrame: null,
    districtMap: null,
    minimapMode: 'overview', // 'overview' | 'follow'
    minimapExpanded: false,
    minimapCache: null,
    lastFrameAt: 0,
    emaFrameMs: 110,
    domCache: {
      code: null,
      fired: null,
      params: null,
      events: null,
    },
  };

  const diagnostics = StudioDiagnostics($, sendCmd);

  // --- Syntax Highlighting (safe HTML escape) ---
  function highlightPython(code) {
    const esc = (code || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    return esc.split('\n').map(line => {
      const cIdx = line.indexOf('#');
      let body = cIdx >= 0 ? line.slice(0, cIdx) : line;
      const cmt = cIdx >= 0 ? `<span class="cmt">${line.slice(cIdx)}</span>` : '';
      body = body
        .replace(/(".*?"|'.*?')/g, '<span class="str">$1</span>')
        .replace(/\b(def|if|elif|else|for|in|not|and|or|return|True|False|None)\b/g, '<span class="kw">$1</span>')
        .replace(/\b(\d+(?:\.\d+)?)\b/g, '<span class="num">$1</span>')
        .replace(/\b(apply_skill|get_ego_state|get_road_geometry|get_traffic_light|get_dynamic_agents|get_social_groups|get_visual_detections|get_nav_goal|get_vlm_fact|set_field_params|current_params|clip)\b/g, '<span class="fn">$1</span>');
      return body + cmt;
    }).join('\n');
  }

  // --- WebSocket Connection ---
  function connectWS() {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = new WebSocket(`${proto}://${location.host}/ws`);
    state.ws = ws;
    ws.onopen = () => {
      $('led-ws').innerHTML = '<span class="dot on"></span>WS 在线';
      $('led-ws').className = 'pill emerald';
      if ($('run-status-pill').textContent === 'OFFLINE') {
        $('run-status-pill').textContent = 'IDLE';
        $('run-status-pill').className = 'pill';
      }
      diagnostics.clearErrorIfOffline();
    };
    ws.onclose = () => {
      state.running = false;
      $('run-status-pill').textContent = 'OFFLINE';
      $('run-status-pill').className = 'pill rose';
      diagnostics.setBusy(false);
      diagnostics.setFeedback('error', '与测试台 WebSocket 连接断开，正在每 2 秒自动重连…');
      $('led-ws').innerHTML = '<span class="dot err"></span>WS 断开';
      $('led-ws').className = 'pill rose';
      setTimeout(connectWS, 2000);
    };
    ws.onmessage = ev => {
      const msg = JSON.parse(ev.data);
      if (msg.type === 'progress') {
        diagnostics.onProgress(msg);
      } else if (msg.type === 'frame') {
        const now = performance.now();
        const sameEp = state.lastFrame && state.lastFrame.episode_id === msg.episode_id &&
          state.lastFrame.mode === msg.mode && state.lastFrame.run_id === msg.run_id && msg.step > state.lastFrame.step;
        if (sameEp) {
          const dt = now - state.lastFrameAt;
          if (dt > 15 && dt < 600) {
            state.emaFrameMs = 0.72 * state.emaFrameMs + 0.28 * dt;
          }
          state.prevFrame = state.lastFrame;
        } else {
          state.prevFrame = null;
        }
        state.lastFrame = msg;
        if (msg.district_map) {
          state.districtMap = msg.district_map;
          state.minimapCache = null;
        } else if (!sameEp && msg.step === 0) {
          state.districtMap = null;
          state.minimapCache = null;
        }
        state.lastFrameAt = now;
        state.running = !!msg.running;
        renderFrame(msg);
      } else if (msg.type === 'state') {
        if (msg.running !== undefined) state.running = msg.running;
        if (!state.running) diagnostics.clearInferring();
        if (!state.running && state.lastFrame) drawBEV(state.lastFrame, 1.0);
        updateRunPill();
      } else if (msg.type === 'error') {
        state.running = false;
        $('run-status-pill').textContent = 'ERR';
        $('run-status-pill').className = 'pill rose';
        diagnostics.setBusy(false);
        diagnostics.setFeedback('error', msg.message || '未知错误');
      }
    };
  }
  function sendCmd(obj) {
    if (state.ws && state.ws.readyState === 1) state.ws.send(JSON.stringify(obj));
  }

  // --- Initial REST Fetches ---
  async function initData() {
    try {
      const [epRes, stRes, skRes, methods] = await Promise.all([
        fetch('/api/episodes').then(r => r.json()),
        fetch('/api/status').then(r => r.json()),
        fetch('/api/skills').then(r => r.json()),
        fetch('/api/methods').then(r => r.json()),
      ]);
      state.episodes = epRes;
      populateEpisodes(true);
      applyStatus(stRes);
      applySkills(skRes);
      diagnostics.catalog(methods);
      diagnostics.status(stRes);
    } catch (e) { console.error(e); }
    setInterval(async () => {
      try { applyStatus(await fetch('/api/status').then(r => r.json())); } catch {}
    }, 6000);
  }

  function applyStatus(st) {
    diagnostics.status(st);
    $('led-ue').innerHTML = `<span class="dot ${st.render_online ? 'on' : 'warn'}"></span>UE5 ${st.render_online ? '在线' : '离线'}`;
    $('led-ue').className = `pill ${st.render_online ? 'emerald' : 'amber'}`;
    $('led-ue').title = st.render_endpoint || '无渲染后端';
    const anyVlm = !!(st.vlm_online || st.aux_vlm_online);
    const vlmLabel = st.aux_vlm_online && st.vlm_online ? '在线' : st.aux_vlm_online ? '基线在线' : st.vlm_online ? 'CoCo在线' : '待机';
    $('led-vlm').innerHTML = `<span class="dot ${anyVlm ? 'on' : 'warn'}"></span>vLLM ${vlmLabel}`;
    $('led-vlm').className = `pill ${anyVlm ? 'violet' : ''}`;
    $('led-vlm').title = `vLLM: ${st.vlm_url} (${st.vlm_online ? '在线' : '离线'}) | 基线: ${st.aux_vlm_url || ''} (${st.aux_vlm_online ? '在线' : '离线'}) | 设备: ${st.baseline_device || ''}`;
  }

  function applySkills(sk) {
    $('btn-save-skill').disabled = !sk.editable;
    if (!sk.editable) $('btn-save-skill').textContent = '只读技能库';
    state.skills = sk.skills || [];
    $('hdr-skills').textContent = document.documentElement.lang === 'en'
      ? `${state.skills.length} skills` : `${state.skills.length} 项技能`;
    const list = $('skill-list');
    list.innerHTML = '';
    state.skills.forEach(s => {
      const div = document.createElement('div');
      div.className = 'skill-row' + (state.selectedSkill?.name === s.name ? ' selected' : '');
      div.innerHTML = `
        <div>
          <strong style="font-family:var(--font-mono);color:#e2e8f0;">${s.name}</strong>
          <div style="font-size:10px;color:var(--text-2);margin-top:2px;">prio=${s.priority} · ${s.category}</div>
        </div>
        <span class="pill ${s.origin === 'evolved' ? 'violet' : 'cyan'}">${s.origin}</span>
      `;
      div.onclick = () => selectSkillForEdit(s);
      list.appendChild(div);
    });
    if (!state.selectedSkill && state.skills.length) selectSkillForEdit(state.skills[0]);
  }

  function selectSkillForEdit(s) {
    state.selectedSkill = s;
    $('ed-title').textContent = `${s.name} (priority=${s.priority}, ${s.origin})`;
    $('skill-editor-box').value = s.source_code;
    $('editor-msg').textContent = s.description || '';
    document.querySelectorAll('.skill-row').forEach((el, idx) => {
      el.classList.toggle('selected', state.skills[idx]?.name === s.name);
    });
  }

  const LOOK_CN = {
    daylight: '晴日', midday: '正午', 'golden-hour': '黄金时刻', overcast: '阴天',
    'blue-hour': '蓝调黄昏', 'after-rain': '雨后', 'morning-mist': '晨雾',
    'dry-night': '干夜', 'rainy-night': '雨夜', 'light-snow': '轻雪',
  };
  const DIFF_CN = { easy: '简单', medium: '中等', hard: '困难', extreme: '极限' };
  const GUID_CN = { precise: 'Track C·精确', coarse: 'Track B·BEV图', 'waypoint-only': 'Track A·航点' };

  function syncSplitSubfilters() {
    const grp = $('sel-group').value;
    const list = state.episodes[grp] || [];
    const meta = state.episodes.meta || {};
    if (meta.total) {
      $('lbl-group').textContent = `场景分组（共 ${meta.total} 个评测任务）`;
      for (const opt of $('sel-group').options) {
        const base = opt.value === 'train' ? '训练集' : opt.value === 'validation' ? '验证集' : '测试集';
        const cnt = (state.episodes[opt.value] || []).length;
        opt.textContent = `${base} · ${cnt}`;
      }
    }
    const prevLayout = $('flt-layout').value;
    const fams = new Map();
    for (const e of list) if (e.family) fams.set(e.family, e.familyName || e.family);
    const fltLayout = $('flt-layout');
    fltLayout.replaceChildren(
      new Option('全部布局', 'all'),
      new Option(`原生写实 CARLA (${list.filter(e => e.backend === 'native').length})`, 'backend:native'),
      new Option(`合成街区 UE5 (${list.filter(e => e.backend === 'synthetic').length})`, 'backend:synthetic'),
    );
    for (const [fid, fname] of [...fams.entries()].sort((a, b) => a[1].localeCompare(b[1], 'zh'))) {
      const cnt = list.filter(e => e.family === fid).length;
      fltLayout.append(new Option(`${fname} (${cnt})`, `fam:${fid}`));
    }
    if ([...fltLayout.options].some(o => o.value === prevLayout)) fltLayout.value = prevLayout;

    const prevLook = $('flt-look').value;
    const looks = [...new Set(list.map(e => e.look).filter(Boolean))];
    const fltLook = $('flt-look');
    fltLook.replaceChildren(new Option('全部风格', 'all'));
    for (const lk of looks) {
      const cnt = list.filter(e => e.look === lk).length;
      fltLook.append(new Option(`${LOOK_CN[lk] || lk} (${cnt})`, lk));
    }
    if ([...fltLook.options].some(o => o.value === prevLook)) fltLook.value = prevLook;
  }

  function populateEpisodes(resetFilters = false) {
    if (resetFilters) syncSplitSubfilters();
    const grp = $('sel-group').value;
    const all = state.episodes[grp] || [];
    const layoutVal = $('flt-layout').value;
    const diffVal = $('flt-diff').value;
    const lookVal = $('flt-look').value;
    const ruleVal = $('flt-rule').value;
    const list = all.filter(e => {
      if (layoutVal.startsWith('backend:') && e.backend !== layoutVal.slice(8)) return false;
      if (layoutVal.startsWith('fam:') && e.family !== layoutVal.slice(4)) return false;
      if (diffVal.startsWith('diff:') && e.difficulty !== diffVal.slice(5)) return false;
      if (diffVal.startsWith('guid:') && e.guidanceLevel !== diffVal.slice(5)) return false;
      if (lookVal !== 'all' && e.look !== lookVal) return false;
      if (ruleVal !== 'all' && !(e.ruleTags || []).includes(ruleVal)) return false;
      return true;
    });
    $('lbl-episode').textContent = `任务（匹配 ${list.length} / ${all.length}）`;
    const sel = $('sel-episode');
    const prev = sel.value;
    sel.innerHTML = '';
    if (!list.length) {
      sel.appendChild(new Option('当前筛选条件下无匹配任务，请放宽筛选', ''));
      return;
    }
    list.forEach(e => {
      const opt = document.createElement('option');
      opt.value = e.id;
      const tags = [DIFF_CN[e.difficulty] || e.difficulty, GUID_CN[e.guidanceLevel] || e.guidanceLevel,
        e.familyName || e.family, LOOK_CN[e.look] || e.look].filter(Boolean).join('·');
      const cw = e.crossings?.length ? ` [${[...new Set(e.crossings)].join('/')}]` : '';
      opt.textContent = `${e.id} · ${e.name} (${tags}, ${e.length}m)${cw}`;
      sel.appendChild(opt);
    });
    if (list.some(e => e.id === prev)) sel.value = prev;
  }

  function updateRunPill() {
    $('btn-pause').textContent = state.running ? '暂停' : '继续';
    const p = $('run-status-pill');
    const done = state.lastFrame?.done;
    const ev = state.lastFrame?.eval || {};
    const st = ev.status;
    if (done) {
      const detail = ev.critical_detail;
      const rsn = ev.reason || st;
      p.textContent = st === 'success' ? 'ARRIVED ✓' : (detail ? `ENDED: ${detail}` : `ENDED (${rsn})`);
      p.title = detail ? `${detail} (${rsn})` : String(rsn || '');
      p.className = `pill ${st === 'success' ? 'emerald' : 'rose'}`;
    } else if (state.running) {
      p.textContent = state.lastFrame?.clock_mode === 'realtime' ? 'RUNNING · RT' : 'RUNNING';
      p.title = state.lastFrame?.clock_mode === 'realtime' ? '真实同步时钟运行中' : '等待决策时钟运行中';
      p.className = 'pill emerald';
    } else {
      p.textContent = 'PAUSED';
      p.title = '';
      p.className = 'pill amber';
    }
  }

  // --- Frame Renderer ---
  function renderFrame(msg) {
    diagnostics.render(msg);
    updateRunPill();
    const tele = msg.telemetry || {};
    const ego = tele.ego || {};
    const road = tele.road || {};
    const tl = tele.traffic || {};
    const pol = tele.policy || {};
    const act = tele.action || {};
    const ev = msg.eval || {};

    // Camera RGB + Depth
    if (msg.preview === false) {
      // Progress frames retain the last rendered image.
    } else if (msg.rgb_b64) {
      $('rgb-img').src = 'data:image/jpeg;base64,' + msg.rgb_b64;
      $('rgb-img').style.display = 'block';
      $('cam-placeholder').style.display = 'none';
    } else {
      $('rgb-img').style.display = 'none';
      $('cam-placeholder').style.display = 'block';
      $('cam-placeholder').innerHTML = `无头纯 LiDAR/IMU/GPS 模式运行中（Step ${msg.step}）<br/>切换「UE5 实时渲染」可同步查看写实街景 RGB 与深度图`;
    }
    if (msg.preview === false) {
      // Depth belongs to the last synchronized preview.
    } else if (msg.depth_b64 && state.showDepth) {
      $('depth-img').src = 'data:image/jpeg;base64,' + msg.depth_b64;
      $('depth-pip').style.display = 'block';
    } else {
      $('depth-pip').style.display = 'none';
    }

    // HUD Pills
    if (msg.fps != null) {
      const clientFps = state.running && state.emaFrameMs > 1 ? (1000.0 / state.emaFrameMs) : msg.fps;
      $('hud-fps').textContent = `${clientFps.toFixed(1)} FPS · ${(msg.frame_ms ?? 0).toFixed(0)}ms`;
    }
    const lighting = msg.presentation === 'cinematic' ? ' · 电影光照' : msg.presentation === 'standard' ? ' · 标准光照' : '';
    $('hud-ep').textContent = `${msg.episode_id} · ${msg.robot_id}${lighting}`;
    const gl = msg.guidance_level || 'precise';
    const eTrack = msg.eval_track || (gl === 'waypoint-only' ? 'track-a' : gl === 'coarse' ? 'track-b' : 'track-c');
    const cwM = msg.corridor_width_m || (eTrack === 'track-a' ? 9.0 : eTrack === 'track-b' ? 6.5 : 1.8);
    $('hud-guidance').textContent = eTrack === 'track-c'
      ? 'Track C · 精确路线'
      : eTrack === 'track-a'
        ? `Track A · 路口航点 (${(msg.macro_waypoints || []).length || 2}点)`
        : `Track B · BEV走廊 ${cwM.toFixed(1)}m`;
    $('hud-guidance').title = msg.guidance_hint || '公平评测协议：Track A 仅给路口合法航点，Track B 给公开街区走廊图+指令，Track C 给精确路线';
    $('hud-guidance').className = `pill ${eTrack === 'track-a' ? 'violet' : eTrack === 'track-b' ? 'amber' : ''}`;
    const td = road.next_turn_dist_m ?? 99;
    const ta = road.next_turn_angle_deg ?? 0;
    const segRem = road.active_seg_rem_m ?? 0;
    if (td < 12 && Math.abs(ta) > 20) {
      const dir = ta > 0 ? '右转 ↱' : '左转 ↰';
      const direction = document.documentElement.lang === 'en' ? (ta > 0 ? 'Right' : 'Left') : null;
      $('hud-nav-turn').textContent = direction
        ? `NAV: ${direction} in ${td.toFixed(1)} m (${Math.abs(ta).toFixed(0)}°)`
        : `NAV: ${td.toFixed(1)}m后${dir} (${Math.abs(ta).toFixed(0)}°)`;
      $('hud-nav-turn').className = 'pill amber';
    } else {
      $('hud-nav-turn').textContent = `NAV: 沿导航直行 (段余 ${segRem.toFixed(1)}m)`;
      $('hud-nav-turn').className = 'pill emerald';
    }
    const tlTag = `${tl.state || 'NONE'}${tl.dist_m < 20 ? ` @${tl.dist_m}m` : ''} (${tl.source || 'none'})`;
    $('hud-tl').textContent = `SIGNAL: ${tlTag}`;
    $('hud-tl').className = `pill ${['RED','GUARD_CLOSED','STOP_SIGN'].includes(tl.state) ? 'rose' : tl.state === 'GREEN' ? 'emerald' : tl.state === 'YIELD_TRAFFIC' ? 'amber' : ''}`;
    $('hud-skill-box').textContent = `SKILL: ${pol.active_skill || '--'} · ${pol.mode_tag || ''}`;
    $('hud-kin-box').textContent = `v=${(ego.speed ?? 0).toFixed(2)} m/s · thr=${(act.throttle ?? 0).toFixed(2)} · turn=${(act.turn ?? 0).toFixed(2)}${act.brake ? ' · BRAKE' : ''}`;

    const sh = $('shield-banner');
    if (act.shield_triggered) {
      sh.textContent = `🛡 SHIELD: ${act.shield_reason}`;
      sh.style.display = 'block';
    } else {
      sh.style.display = 'none';
    }

    // Telemetry strips
    $('t-speed').textContent = `${(ego.speed ?? 0).toFixed(2)} m/s`;
    const dtDelay = msg.timings?.delay_ticks ?? 0;
    $('t-ms').textContent = `${(tele.step_ms ?? 0).toFixed(1)} ms${dtDelay > 0 ? ` (+${dtDelay}t)` : ''}`;
    $('t-d').textContent = `${(road.center_offset_m ?? 0).toFixed(2)} m`;
    $('t-kappa').textContent = `${(road.max_curvature ?? 0).toFixed(3)}`;
    $('t-clear').textContent = `${(road.left_clear_m ?? 0).toFixed(1)} / ${(road.right_clear_m ?? 0).toFixed(1)} m`;
    $('t-rem').textContent = `${(tele.goal?.remaining_m ?? 0).toFixed(1)} m`;
    $('t-agents').textContent = `${(tele.agents || []).length}`;
    $('t-groups').textContent = `${(tele.groups || []).length}`;
    $('t-stuck').textContent = `${(ego.stuck_s ?? 0).toFixed(1)} s`;
    $('t-grip').textContent = `${(ego.traction_est ?? 1).toFixed(2)}`;
    $('t-drop').textContent = `${Math.round((ego.lidar_dropout ?? 0) * 100)}%`;
    $('t-simt').textContent = `${(tele.sim_time ?? 0).toFixed(1)} s`;

    // Live Code Supervisor (DOM-diffed to avoid layout thrash every frame)
    $('active-mode-badge').textContent = pol.mode_tag || 'CRUISE_ON_MANIFOLD';
    $('live-plan-reason').hidden = !pol.reason;
    $('live-plan-reason').textContent = pol.reason || '';
    const fired = pol.fired_skills || [];
    const firedKey = fired.join('|');
    if (state.domCache.fired !== firedKey) {
      state.domCache.fired = firedKey;
      $('fired-cascade').innerHTML = fired.map((name, i) =>
        `<span class="pill ${i === fired.length - 1 ? 'cyan' : ''}">${name}</span>`
      ).join('');
    }
    const srcCode = pol.source_code || '# no active code';
    if (state.domCache.code !== srcCode) {
      state.domCache.code = srcCode;
      $('live-code-view').innerHTML = highlightPython(srcCode);
    }

    const fp = pol.field_params || {};
    const paramPairs = [
      ['v_max', `${fp.v_max} m/s`],
      ['w_vortex', fp.w_vortex],
      ['k_boundary', fp.k_boundary],
      ['social_r', `${fp.social_radius} m`],
      ['lat_bias', `${fp.lateral_bias} m`],
      ['gate_stop', fp.stop_line_active || fp.full_stop_hold ? 'ACTIVE' : 'OFF'],
    ];
    const paramsKey = paramPairs.map(p => p[1]).join('|');
    if (state.domCache.params !== paramsKey) {
      state.domCache.params = paramsKey;
      $('field-param-chips').innerHTML = paramPairs
        .map(([k, v]) => `<div class="param-chip"><span>${k}</span><strong>${v}</strong></div>`).join('');
    }

    // Eval Scoreboard
    const score = ev.score ?? 100;
    $('eval-score-pill').textContent = `${score.toFixed(1)} 分`;
    $('eval-score-pill').className = `pill ${score >= 85 ? 'emerald' : score >= 70 ? 'amber' : 'rose'}`;
    const soc = ev.social || {};
    $('m-ps').textContent = (soc.personalSpacePersonSeconds ?? 0).toFixed(2);
    $('m-grp').textContent = `${soc.groupIntrusions ?? 0}`;
    $('m-clr').textContent = soc.minimumSurfaceClearance != null ? `${soc.minimumSurfaceClearance.toFixed(2)} m` : '-- m';
    $('m-nm').textContent = `${soc.nearMisses ?? 0} / ${soc.pedestrianContacts ?? 0}`;

    const evs = ev.events || [];
    const evsKey = evs.length ? `${evs.length}:${evs[evs.length - 1].time}:${evs[evs.length - 1].code}:${evs[evs.length - 1].detail || ''}` : '0';
    if (state.domCache.events !== evsKey) {
      state.domCache.events = evsKey;
      const feed = $('event-feed');
      if (!evs.length) {
        feed.innerHTML = '<div style="font-size:11px;color:var(--text-2);text-align:center;padding:8px;">暂无违规事件 · 合规通行中</div>';
      } else {
        feed.innerHTML = evs.slice().reverse().map(e => {
          const det = e.detail ? ` · ${e.detail}` : '';
          const tip = e.detail === '场景边界'
            ? ' title="触碰了仿真器隐形可通行区/人行道边界（NavMesh 边界，RGB 画面中不一定有实体障碍）"'
            : '';
          return `
            <div class="event-item ${e.critical ? '' : 'soft'}"${tip}>
              <span>${e.critical ? '✖' : '▲'} ${e.label || e.code}${det}</span>
              <span>-${e.points} @${(e.time ?? 0).toFixed(1)}s</span>
            </div>
          `;
        }).join('');
      }
    }

    if (msg.preview !== false) {
      drawRGBOverlay(msg);
      if (!state.running) drawBEV(msg, 1.0);
    } else {
      const overlay = $('rgb-overlay');
      overlay.getContext('2d').clearRect(0, 0, overlay.width, overlay.height);
    }
  }

  // --- Live Grounding-DINO Open-Vocabulary 2D+3D Detection Overlay ---
  function drawRGBOverlay(msg) {
    const canvas = $('rgb-overlay');
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(rect.width * dpr) || canvas.height !== Math.round(rect.height * dpr)) {
      canvas.width = Math.round(rect.width * dpr);
      canvas.height = Math.round(rect.height * dpr);
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, rect.width, rect.height);
    if (!msg.rgb_b64) return;
    const dets = state.showBoxes ? msg.telemetry?.visual_detections || [] : [];
    const W = rect.width, H = rect.height;
    const catColors = {
      PED: '#fbbf24',
      BIKE: '#a78bfa',
      VEH: '#fb7185',
      TRAFFIC_LIGHT: '#38bdf8',
      STOP_SIGN: '#f43f5e',
      WORK_ZONE: '#fb923c',
      OTHER: '#94a3b8',
    };
    ctx.font = '600 10.5px JetBrains Mono, monospace';
    for (const d of dets) {
      if (!d.bbox || d.bbox.length < 4) continue;
      const [nx1, ny1, nx2, ny2] = d.bbox;
      const x = nx1 * W, y = ny1 * H, bw = (nx2 - nx1) * W, bh = (ny2 - ny1) * H;
      let col = catColors[d.cat] || '#38bdf8';
      if (d.cat === 'TRAFFIC_LIGHT') {
        if (d.light === 'RED') col = '#fb7185';
        else if (d.light === 'GREEN') col = '#34d399';
        else if (d.light === 'YELLOW') col = '#fbbf24';
      }
      // Subtle fill + crisp neon box
      ctx.fillStyle = col + '18';
      ctx.fillRect(x, y, bw, bh);
      ctx.strokeStyle = col;
      ctx.lineWidth = 1.6;
      ctx.strokeRect(x, y, bw, bh);
      // Corner accents
      const cl = Math.min(10, bw * 0.25, bh * 0.25);
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.moveTo(x, y + cl); ctx.lineTo(x, y); ctx.lineTo(x + cl, y);
      ctx.moveTo(x + bw - cl, y); ctx.lineTo(x + bw, y); ctx.lineTo(x + bw, y + cl);
      ctx.moveTo(x, y + bh - cl); ctx.lineTo(x, y + bh); ctx.lineTo(x + cl, y + bh);
      ctx.moveTo(x + bw - cl, y + bh); ctx.lineTo(x + bw, y + bh); ctx.lineTo(x + bw, y + bh - cl);
      ctx.stroke();
      // Label pill
      const tag = `${d.label}${d.light ? '[' + d.light + ']' : ''}${d.dist_m != null ? ' ' + d.dist_m.toFixed(1) + 'm' : ''} ${Math.round(d.score * 100)}%`;
      const tw = ctx.measureText(tag).width + 8;
      const ly = y > 18 ? y - 16 : y + 2;
      ctx.fillStyle = 'rgba(4, 9, 20, 0.82)';
      ctx.fillRect(x, ly, tw, 15);
      ctx.fillStyle = col;
      ctx.fillText(tag, x + 4, ly + 11);
    }
    diagnostics.drawCamera(ctx, W, H, msg);
  }

  // --- High-Craft Tactical BEV Vector Field Canvas (60 FPS Interpolated) ---
  function lerpAngle(a0, a1, t) {
    let diff = ((a1 - a0 + Math.PI) % (Math.PI * 2)) - Math.PI;
    if (diff < -Math.PI) diff += Math.PI * 2;
    return a0 + diff * t;
  }

  function drawBEV(msg, alpha = 1.0) {
    if (msg.preview === false) return;
    const canvas = $('bev-canvas');
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(rect.width * dpr) || canvas.height !== Math.round(rect.height * dpr)) {
      canvas.width = Math.round(rect.width * dpr);
      canvas.height = Math.round(rect.height * dpr);
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const W = rect.width, H = rect.height;
    ctx.fillStyle = '#030712';
    ctx.fillRect(0, 0, W, H);

    const tele = msg.telemetry || {};
    const rawEgo = tele.ego || { x: 0, z: 0, yaw: 0, radius: 0.46 };
    const prevEgo = state.prevFrame?.telemetry?.ego;
    let ego = rawEgo;
    if (prevEgo && alpha < 0.999) {
      ego = {
        ...rawEgo,
        x: prevEgo.x + (rawEgo.x - prevEgo.x) * alpha,
        z: prevEgo.z + (rawEgo.z - prevEgo.z) * alpha,
        yaw: lerpAngle(prevEgo.yaw || 0, rawEgo.yaw || 0, alpha),
      };
    }
    const cx = W * 0.5, cy = H * 0.56;
    const scale = state.bevScale;
    const yaw = state.headingUp ? (ego.yaw || 0) : 0;
    const cosY = Math.cos(yaw), sinY = Math.sin(yaw);

    // CityNav XZ -> screen (ego at cx, cy; headingUp maps forward [sinY, -cosY] to screen UP [0, -1])
    function toScreen(wx, wz) {
      const dx = wx - ego.x;
      const dz = wz - ego.z;
      if (state.headingUp) {
        const right = dx * cosY + dz * sinY;
        const fwd = dx * sinY - dz * cosY;
        return [cx + right * scale, cy - fwd * scale];
      }
      return [cx + dx * scale, cy + dz * scale];
    }
    function vecToScreen(vx, vz) {
      if (state.headingUp) {
        return [vx * cosY + vz * sinY, -(vx * sinY - vz * cosY)];
      }
      return [vx, vz];
    }

    // Tactical grid & range rings
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.08)';
    ctx.lineWidth = 1;
    for (const r of [2, 4, 6, 9, 12]) {
      ctx.beginPath();
      ctx.arc(cx, cy, r * scale, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = 'rgba(100,116,139,0.55)';
      ctx.font = '10px JetBrains Mono, monospace';
      ctx.fillText(`${r}m`, cx + 4, cy - r * scale + 11);
    }

    // 1. BEV Vector Field Arrows
    if ($('chk-arrows').checked && tele.field_arrows) {
      for (const ar of tele.field_arrows) {
        const mag = Math.hypot(ar.vx, ar.vz);
        if (mag < 0.05) continue;
        const [sx, sy] = toScreen(ar.x, ar.z);
        const [dvx, dvy] = vecToScreen(ar.vx, ar.vz);
        const len = Math.min(20, mag * 14);
        const nx = dvx / mag, ny = dvy / mag;
        const ex = sx + nx * len, ey = sy + ny * len;
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.36)';
        ctx.lineWidth = 1.25;
        ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, ey); ctx.stroke();
        ctx.fillStyle = 'rgba(56, 189, 248, 0.55)';
        ctx.beginPath();
        ctx.arc(ex, ey, 1.8, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // 2. Fair Track A / Track B / Track C Navigation Guidance Overlay on Main BEV
    const mpts = tele.manifold_pts || [];
    const glBEV = msg.guidance_level || 'precise';
    const trackBEV = msg.eval_track || (glBEV === 'waypoint-only' ? 'track-a' : glBEV === 'coarse' ? 'track-b' : 'track-c');
    const corrW = msg.corridor_width_m || (trackBEV === 'track-a' ? 9.0 : trackBEV === 'track-b' ? 6.5 : 1.8);
    const macroWps = msg.macro_waypoints || (state.districtMap && state.districtMap.macroWaypoints) || [];
    if (trackBEV === 'track-a' && macroWps.length >= 2) {
      // Track A (Macro Point-Goal): NO misleading road rail — show faint directional chords + glowing legal corner pins!
      ctx.save();
      ctx.beginPath();
      macroWps.forEach(([wx, wz], idx) => {
        const [sx, sy] = toScreen(wx, wz);
        if (idx === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
      });
      ctx.strokeStyle = 'rgba(167, 139, 250, 0.24)';
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 8]);
      ctx.stroke();
      ctx.setLineDash([]);
      macroWps.forEach(([wx, wz], idx) => {
        if (idx === 0) return;
        const [sx, sy] = toScreen(wx, wz);
        const isLast = idx === macroWps.length - 1;
        ctx.beginPath();
        ctx.arc(sx, sy, isLast ? 9 : 7, 0, Math.PI * 2);
        ctx.fillStyle = isLast ? 'rgba(244, 63, 94, 0.25)' : 'rgba(167, 139, 250, 0.26)';
        ctx.fill();
        ctx.strokeStyle = isLast ? '#fb7185' : '#c084fc';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = '#f8fafc';
        ctx.font = 'bold 10px ui-monospace, monospace';
        ctx.textAlign = 'center';
        ctx.fillText(isLast ? 'G' : `W${idx}`, sx, sy + 3.5);
      });
      ctx.restore();
    } else if (trackBEV === 'track-b' && mpts.length >= 2) {
      // Track B (Map-Conditioned BEV Corridor): pure wide translucent corridor ribbon (NO sharp rail!)
      ctx.save();
      ctx.beginPath();
      const [sx0, sy0] = toScreen(mpts[0][0], mpts[0][1]);
      ctx.moveTo(sx0, sy0);
      for (let i = 1; i < mpts.length; i++) {
        const [sx, sy] = toScreen(mpts[i][0], mpts[i][1]);
        ctx.lineTo(sx, sy);
      }
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.16)';
      ctx.lineWidth = Math.max(16, corrW * scale);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.stroke();
      // Subtle outer corridor edge halo
      ctx.strokeStyle = 'rgba(125, 211, 252, 0.18)';
      ctx.lineWidth = Math.max(18, (corrW + 0.5) * scale);
      ctx.stroke();
      ctx.restore();
    } else if (mpts.length >= 2) {
      // Track C (Precise Social Control): crisp curvature-colored sidewalk reference line
      for (let i = 1; i < mpts.length; i++) {
        const [x0, y0] = toScreen(mpts[i - 1][0], mpts[i - 1][1]);
        const [x1, y1] = toScreen(mpts[i][0], mpts[i][1]);
        const k = mpts[i][2] || 0;
        ctx.strokeStyle = k > 0.30 ? 'rgba(251,113,133,0.75)' : k > 0.14 ? 'rgba(251,191,36,0.65)' : 'rgba(148,163,184,0.40)';
        ctx.lineWidth = 4;
        ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      }
    }

    // 3. Raw 2D LiDAR Point Cloud
    if ($('chk-lidar').checked && tele.lidar_pts) {
      ctx.fillStyle = 'rgba(34, 211, 238, 0.72)';
      for (const pt of tele.lidar_pts) {
        const [sx, sy] = toScreen(pt[0], pt[1]);
        ctx.fillRect(sx - 1.5, sy - 1.5, 3, 3);
      }
    }

    // 4. Emergent Social Group Hulls
    if ($('chk-groups').checked && tele.groups) {
      for (const g of tele.groups) {
        const [ax, ay] = toScreen(g.ax, g.az);
        const [bx, by] = toScreen(g.bx, g.bz);
        ctx.save();
        ctx.strokeStyle = 'rgba(232, 121, 249, 0.55)';
        ctx.lineWidth = g.r * scale * 2;
        ctx.lineCap = 'round';
        ctx.globalAlpha = 0.22;
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
        ctx.globalAlpha = 0.9;
        ctx.lineWidth = 1.6;
        ctx.setLineDash([4, 4]);
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
        ctx.restore();
      }
    }

    // 5. Tracked Dynamic Agents + Social Rings (smoothly interpolated between frames)
    const rSoc = tele.policy?.field_params?.social_radius || 1.25;
    const prevAgentMap = new Map();
    if (alpha < 0.999 && state.prevFrame?.telemetry?.agents) {
      for (const pa of state.prevFrame.telemetry.agents) {
        if (pa.id != null) prevAgentMap.set(pa.id, pa);
      }
    }
    for (const ag of (tele.agents || [])) {
      let ax = ag.x, az = ag.z;
      const pa = prevAgentMap.get(ag.id);
      if (pa) {
        ax = pa.x + (ag.x - pa.x) * alpha;
        az = pa.z + (ag.z - pa.z) * alpha;
      }
      const [sx, sy] = toScreen(ax, az);
      const col = ag.type === 'VEH' ? '#fb7185' : ag.type === 'BIKE' ? '#a78bfa' : '#fbbf24';
      if ($('chk-rings').checked) {
        ctx.strokeStyle = col;
        ctx.globalAlpha = 0.28;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.arc(sx, sy, (ag.r + rSoc * 0.75) * scale, 0, Math.PI * 2);
        ctx.stroke();
        ctx.globalAlpha = 1.0;
      }
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.arc(sx, sy, Math.max(4, ag.r * scale), 0, Math.PI * 2);
      ctx.fill();
      if (ag.visual_confirmed) {
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(sx, sy, Math.max(6, ag.r * scale + 2.5), 0, Math.PI * 2);
        ctx.stroke();
      }
      // Velocity vector
      const spd = Math.hypot(ag.vx, ag.vz);
      if (spd > 0.2) {
        const [dvx, dvy] = vecToScreen(ag.vx, ag.vz);
        ctx.strokeStyle = col;
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(sx + dvx * scale * 0.75, sy + dvy * scale * 0.75); ctx.stroke();
      }
    }

    // 6. Robot Trail
    const trail = msg.trail || [];
    if (trail.length >= 2) {
      ctx.strokeStyle = 'rgba(52, 211, 153, 0.85)';
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      trail.forEach((p, idx) => {
        const [sx, sy] = toScreen(p[0], p[1]);
        if (idx === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
      });
      ctx.stroke();
    }

    // 7a. Smooth Trajectory Lattice Candidate Fan
    if ($('chk-lattice')?.checked && tele.candidate_arcs && tele.candidate_arcs.length) {
      for (const arc of tele.candidate_arcs) {
        if (arc.selected || !arc.pts || arc.pts.length < 2) continue;
        ctx.strokeStyle = arc.feasible ? 'rgba(56, 189, 248, 0.24)' : 'rgba(251, 113, 133, 0.22)';
        ctx.lineWidth = arc.feasible ? 1.3 : 1.0;
        ctx.beginPath();
        arc.pts.forEach((p, idx) => {
          const [sx, sy] = toScreen(p[0], p[1]);
          if (idx === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
        });
        ctx.stroke();
      }
    }

    // 7b. Optimal Selected Smooth Trajectory Arc
    const sl = tele.streamline || [];
    if (sl.length >= 2) {
      ctx.save();
      ctx.strokeStyle = '#38bdf8';
      ctx.shadowColor = '#38bdf8';
      ctx.shadowBlur = 10;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      sl.forEach((p, idx) => {
        const [sx, sy] = toScreen(p[0], p[1]);
        if (idx === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
      });
      ctx.stroke();
      ctx.restore();
    }

    // 8. Goal Marker
    if (tele.goal) {
      const [gx, gy] = toScreen(tele.goal.x, tele.goal.z);
      ctx.strokeStyle = '#34d399';
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(gx, gy, 8, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(gx - 12, gy); ctx.lineTo(gx + 12, gy); ctx.moveTo(gx, gy - 12); ctx.lineTo(gx, gy + 12); ctx.stroke();
    }

    diagnostics.drawDecision(ctx, point => toScreen(point[0], point[1]), msg.decision);
    // 9. Ego Robot Chassis
    ctx.save();
    ctx.translate(cx, cy);
    if (!state.headingUp) ctx.rotate(ego.yaw || 0);
    const rr = Math.max(7, (ego.radius || 0.46) * scale);
    ctx.fillStyle = 'rgba(56, 189, 248, 0.22)';
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(0, 0, rr, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    // Forward nose triangle
    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.moveTo(0, -rr - 4);
    ctx.lineTo(-5, -rr + 5);
    ctx.lineTo(5, -rr + 5);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    drawDistrictMinimap(msg, ego);
  }

  // --- Real-World District BEV Navigation Mini-Map (Bottom-Right of BEV View) ---
  function drawMapShape(ctx, item, toX, toY, s) {
    if (item.p) {
      ctx.beginPath();
      for (let i = 0; i < item.p.length; i++) {
        const px = toX(item.p[i][0]), py = toY(item.p[i][1]);
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();
      return;
    }
    const b = item.b || item;
    ctx.fillRect(toX(b[0]), toY(b[1]), Math.max(1, (b[2] - b[0]) * s), Math.max(1, (b[3] - b[1]) * s));
  }

  function renderDistrictBase(ctx, dm, w, h, cx, cz, s) {
    const toX = x => (x - cx) * s + w * 0.5;
    const toY = z => (z - cz) * s + h * 0.5;
    // Deep map-navy land base
    ctx.fillStyle = '#0b1426';
    ctx.fillRect(0, 0, w, h);

    // Subtle map grid lines
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.06)';
    ctx.lineWidth = 1;
    const step = 20;
    const x0 = Math.floor((cx - w / (2 * s)) / step) * step;
    const z0 = Math.floor((cz - h / (2 * s)) / step) * step;
    ctx.beginPath();
    for (let x = x0; toX(x) <= w; x += step) { ctx.moveTo(toX(x), 0); ctx.lineTo(toX(x), h); }
    for (let z = z0; toY(z) <= h; z += step) { ctx.moveTo(0, toY(z)); ctx.lineTo(w, toY(z)); }
    ctx.stroke();

    // Water bodies
    ctx.fillStyle = '#143866';
    for (const item of (dm.water || [])) drawMapShape(ctx, item, toX, toY, s);

    // Plazas
    ctx.fillStyle = '#182640';
    for (const b of (dm.plazas || [])) drawMapShape(ctx, b, toX, toY, s);

    // Sidewalks / pedestrian walkways
    ctx.fillStyle = '#24344e';
    for (const item of (dm.walkways || [])) drawMapShape(ctx, item, toX, toY, s);
    if (dm.sidewalks?.length) {
      ctx.strokeStyle = '#24344e';
      ctx.lineWidth = Math.max(2, 2.7 * s);
      ctx.lineCap = 'round';
      for (const path of dm.sidewalks) {
        ctx.beginPath();
        path.forEach(([x, z], i) => ctx[i ? 'lineTo' : 'moveTo'](toX(x), toY(z)));
        ctx.stroke();
      }
    }

    // Roadways (asphalt corridors)
    ctx.fillStyle = '#111a2c';
    for (const item of (dm.roads || [])) drawMapShape(ctx, item, toX, toY, s);

    // Cycle lanes
    ctx.fillStyle = 'rgba(45, 212, 191, 0.25)';
    for (const b of (dm.cycleLanes || [])) drawMapShape(ctx, b, toX, toY, s);

    // Restricted work / loading zones
    ctx.fillStyle = 'rgba(245, 158, 11, 0.38)';
    for (const r of (dm.restricted || [])) drawMapShape(ctx, r, toX, toY, s);

    // Crosswalks (color-coded by rule type)
    for (const cw of (dm.crossings || [])) {
      ctx.fillStyle = cw.m === 'signal' ? 'rgba(56, 189, 248, 0.65)'
        : cw.m === 'guard' ? 'rgba(167, 139, 250, 0.65)'
        : cw.m === 'stop' ? 'rgba(251, 113, 133, 0.62)'
        : 'rgba(251, 191, 36, 0.55)';
      drawMapShape(ctx, cw, toX, toY, s);
    }

    // Building footprints (distinct architectural blocks like real navigation maps)
    ctx.fillStyle = '#1e2c44';
    ctx.strokeStyle = 'rgba(100, 116, 139, 0.35)';
    ctx.lineWidth = 0.7;
    for (const item of (dm.buildings || [])) {
      if (item.p) {
        ctx.beginPath();
        item.p.forEach(([x, z], i) => ctx[i ? 'lineTo' : 'moveTo'](toX(x), toY(z)));
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      } else {
        const b = item.b || item;
        const rx = toX(b[0]), ry = toY(b[1]), rw = Math.max(1, (b[2] - b[0]) * s), rh = Math.max(1, (b[3] - b[1]) * s);
        ctx.fillRect(rx, ry, rw, rh);
        ctx.strokeRect(rx, ry, rw, rh);
      }
    }

    // Track-aware navigation overlay on bottom-right District BEV Mini-Map
    const route = dm.policyRoute || [];
    const gl = dm.guidanceLevel || 'precise';
    const eTrackMM = dm.evalTrack || (gl === 'waypoint-only' ? 'track-a' : gl === 'coarse' ? 'track-b' : 'track-c');
    const mwpsMM = dm.macroWaypoints || route;
    if (eTrackMM === 'track-a' && mwpsMM.length >= 2) {
      ctx.save();
      ctx.beginPath();
      mwpsMM.forEach(([x, z], i) => ctx[i ? 'lineTo' : 'moveTo'](toX(x), toY(z)));
      ctx.strokeStyle = 'rgba(192, 132, 252, 0.55)';
      ctx.lineWidth = 1.6;
      ctx.setLineDash([3, 4]);
      ctx.stroke();
      ctx.setLineDash([]);
      mwpsMM.forEach(([x, z], i) => {
        if (i === 0 || i === mwpsMM.length - 1) return;
        ctx.fillStyle = '#c084fc';
        ctx.beginPath(); ctx.arc(toX(x), toY(z), 3.0, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 1; ctx.stroke();
      });
      ctx.restore();
    } else if (route.length >= 2) {
      const cwM = dm.corridorWidthM || 1.8;
      ctx.save();
      ctx.beginPath();
      route.forEach(([x, z], i) => ctx[i ? 'lineTo' : 'moveTo'](toX(x), toY(z)));
      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';
      // Wide soft corridor halo (Track B pure corridor ribbon; Track C crisp line)
      ctx.strokeStyle = eTrackMM === 'track-b' ? 'rgba(56, 189, 248, 0.36)' : 'rgba(56, 189, 248, 0.25)';
      ctx.lineWidth = Math.max(eTrackMM === 'track-b' ? 7 : 4, cwM * s);
      ctx.stroke();
      if (eTrackMM === 'track-c') {
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = 2.2;
        ctx.stroke();
      }
      ctx.restore();
    }

    // Checkpoints
    for (const cp of (dm.checkpoints || [])) {
      ctx.fillStyle = '#fbbf24';
      ctx.beginPath();
      ctx.arc(toX(cp[0]), toY(cp[1]), 2.6, 0, Math.PI * 2);
      ctx.fill();
    }

    // Start marker (small white/cyan ring)
    if (dm.start) {
      ctx.fillStyle = '#0f172a';
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(toX(dm.start[0]), toY(dm.start[1]), 3.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    // Destination pin (bright emerald/rose target pin)
    if (dm.goal) {
      const gx = toX(dm.goal[0]), gy = toY(dm.goal[1]);
      ctx.fillStyle = 'rgba(244, 63, 94, 0.28)';
      ctx.beginPath(); ctx.arc(gx, gy, 7.5, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fb7185';
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(gx, gy, 4.0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    }
  }

  function drawDistrictMinimap(msg, ego) {
    const box = $('district-minimap-box');
    const dm = state.districtMap;
    if (!box || !dm) {
      if (box) box.hidden = true;
      return;
    }
    box.hidden = false;
    $('mm-title').textContent = dm.name ? `街区 · ${dm.name}` : '街区导航 BEV';
    const rem = msg.telemetry?.goal?.remaining_m;
    $('mm-coords').textContent = rem != null ? `余 ${rem.toFixed(0)}m` : '导航中';

    const canvas = $('district-minimap');
    const rect = canvas.getBoundingClientRect();
    const w = rect.width, h = rect.height;
    if (!w || !h) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      state.minimapCache = null;
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Compute viewport transform (overview fits entire route+district; follow zooms 52m around ego)
    let cx, cz, s;
    const b = dm.bounds;
    if (state.minimapMode === 'follow') {
      cx = ego.x; cz = ego.z;
      s = Math.min(w, h) / 52.0;
      renderDistrictBase(ctx, dm, w, h, cx, cz, s);
    } else {
      // Fit district bounds cleanly (for giant native maps, tightly frame route + 18m padding so streets are super legible!)
      const rpts = dm.policyRoute || [];
      let x1 = b[0], z1 = b[1], x2 = b[2], z2 = b[3];
      if ((x2 - x1) > 150 || (z2 - z1) > 150) {
        if (rpts.length) {
          x1 = Math.min(...rpts.map(p => p[0])) - 22;
          x2 = Math.max(...rpts.map(p => p[0])) + 22;
          z1 = Math.min(...rpts.map(p => p[1])) - 22;
          z2 = Math.max(...rpts.map(p => p[1])) + 22;
        }
      }
      cx = (x1 + x2) * 0.5;
      cz = (z1 + z2) * 0.5;
      s = Math.min((w - 10) / Math.max(20, x2 - x1), (h - 10) / Math.max(20, z2 - z1));
      const cacheKey = `${dm.name}:${Math.round(w)}x${Math.round(h)}`;
      if (!state.minimapCache || state.minimapCache.key !== cacheKey) {
        const off = document.createElement('canvas');
        off.width = canvas.width;
        off.height = canvas.height;
        const octx = off.getContext('2d');
        octx.setTransform(dpr, 0, 0, dpr, 0, 0);
        renderDistrictBase(octx, dm, w, h, cx, cz, s);
        state.minimapCache = { key: cacheKey, canvas: off };
      }
      ctx.drawImage(state.minimapCache.canvas, 0, 0, w, h);
    }

    const toX = x => (x - cx) * s + w * 0.5;
    const toY = z => (z - cz) * s + h * 0.5;

    // Live walked trail (emerald breadcrumb)
    const tr = msg.trail || [];
    if (tr.length >= 2) {
      ctx.strokeStyle = '#34d399';
      ctx.lineWidth = 2.0;
      ctx.lineCap = 'round';
      ctx.beginPath();
      tr.forEach(([x, z], i) => ctx[i ? 'lineTo' : 'moveTo'](toX(x), toY(z)));
      ctx.stroke();
    }

    // Live GPS navigation marker + forward heading cone (just like phone maps!)
    const px = toX(ego.x), py = toY(ego.z);
    ctx.save();
    ctx.translate(px, py);
    ctx.rotate(ego.yaw || 0);
    // Soft blue forward FOV cone
    const cone = ctx.createRadialGradient(0, 0, 2, 0, 0, 22);
    cone.addColorStop(0, 'rgba(56, 189, 248, 0.55)');
    cone.addColorStop(1, 'rgba(56, 189, 248, 0.0)');
    ctx.fillStyle = cone;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, 22, -Math.PI / 2 - 0.55, -Math.PI / 2 + 0.55);
    ctx.closePath();
    ctx.fill();
    // Crisp blue navigation arrow with white halo
    ctx.fillStyle = '#38bdf8';
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(0, -7.2);
    ctx.lineTo(4.8, 5.0);
    ctx.lineTo(0, 2.8);
    ctx.lineTo(-4.8, 5.0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  // --- 60 FPS Smooth BEV Animation Loop ---
  function bevAnimLoop(now) {
    if (state.running && state.lastFrame && state.lastFrame.preview !== false && elapsedBEV(now)) {
      const elapsed = now - state.lastFrameAt;
      const alpha = Math.max(0.0, Math.min(1.08, elapsed / Math.max(25, state.emaFrameMs)));
      drawBEV(state.lastFrame, alpha);
    }
    requestAnimationFrame(bevAnimLoop);
  }
  let lastBEV = 0;
  function elapsedBEV(now) {
    if (document.hidden || now - lastBEV < 1000 / 30) return false;
    lastBEV = now;
    return true;
  }
  requestAnimationFrame(bevAnimLoop);

  // --- Wire UI Events ---
  function configChanged() {
    if (!state.lastFrame) return true;
    return state.lastFrame.mode !== $('sel-method').value
      || state.lastFrame.episode_id !== ($('sel-episode').value || 'native-01-s01')
      || state.lastFrame.robot_id !== $('sel-robot').value
      || (state.lastFrame.clock_mode && state.lastFrame.clock_mode !== $('sel-clock').value)
      || (state.lastFrame.eval_track_req && state.lastFrame.eval_track_req !== $('sel-track').value)
      || (state.lastFrame.exact_pose != null && state.lastFrame.exact_pose !== $('chk-exact-pose').checked)
      || (state.lastFrame.terminate_on_critical != null && state.lastFrame.terminate_on_critical !== $('chk-term-crit').checked);
  }
  function notePendingConfig() {
    if (state.lastFrame && configChanged()) {
      diagnostics.setFeedback('warn', '已更改任务、时钟、位姿或导航方法，点击「加载并运行」或「重新加载」后生效。');
    }
  }
  $('sel-group').onchange = () => { populateEpisodes(true); notePendingConfig(); };
  $('flt-layout').onchange = () => { populateEpisodes(false); notePendingConfig(); };
  $('flt-diff').onchange = () => { populateEpisodes(false); notePendingConfig(); };
  $('flt-look').onchange = () => { populateEpisodes(false); notePendingConfig(); };
  $('flt-rule').onchange = () => { populateEpisodes(false); notePendingConfig(); };
  $('sel-episode').onchange = notePendingConfig;
  $('sel-robot').onchange = notePendingConfig;
  $('sel-clock').onchange = notePendingConfig;
  $('sel-track').onchange = notePendingConfig;
  $('chk-exact-pose').onchange = notePendingConfig;
  $('chk-term-crit').onchange = notePendingConfig;
  async function buildLoadCmd(autoStart) {
    const epId = $('sel-episode').value;
    if (!epId) throw new Error('当前筛选条件下没有匹配的 Episode，请放宽上方子集筛选条件');
    const method = diagnostics.selected();
    return {
      cmd: 'load',
      episode_id: epId,
      robot_id: $('sel-robot').value,
      mode: method?.id || state.mode,
      ticks: parseInt($('sel-ticks').value, 10) || 2,
      use_render: $('sel-render').value === '1',
      show_depth: state.showDepth,
      show_arrows: $('chk-arrows').checked,
      auto_start: autoStart,
      instruction: $('method-instruction').value,
      goal_images: method?.group === '图像目标' ? await diagnostics.images() : [],
      fast: $('chk-fast').checked,
      clock_mode: $('sel-clock').value,
      eval_track: $('sel-track').value,
      exact_pose: $('chk-exact-pose').checked,
      terminate_on_critical: $('chk-term-crit').checked,
      shield: $('chk-external-shield').checked,
      video: $('chk-record-video').checked,
    };
  }
  async function load(autoStart) {
    if (state.ws?.readyState !== 1) {
      diagnostics.setBusy(false);
      diagnostics.setFeedback('error', '尚未连接到测试台 WebSocket，请稍候或检查后端服务状态。');
      return;
    }
    const method = diagnostics.selected();
    diagnostics.setBusy(true, `正在加载 ${method?.name || state.mode} · ${$('sel-episode').value || ''}…`, 'loading');
    try {
      state.prevFrame = null;
      sendCmd(await buildLoadCmd(autoStart));
    } catch (err) {
      diagnostics.setBusy(false);
      diagnostics.setFeedback('error', err.message || '加载参数校验失败');
    }
  }
  $('btn-load-run').onclick = () => load(true);
  $('btn-reset').onclick = () => load(false);
  $('btn-pause').onclick = () => {
    if (configChanged() || state.lastFrame?.done) return load(true);
    sendCmd({ cmd: state.running ? 'pause' : 'start' });
  };
  $('btn-step').onclick = () => {
    if (configChanged()) return load(false);
    if (state.ws?.readyState !== 1) return diagnostics.setFeedback('error', 'WebSocket 未连接，无法单步推进。');
    const method = diagnostics.selected();
    diagnostics.setBusy(true, `正在执行单步推理 (${method?.name || state.mode})…`, 'step');
    sendCmd({cmd: 'step'});
  };
  $('btn-inspect').onclick = () => {
    if (state.lastFrame?.mode !== 'roam' || configChanged()) return load(false);
    diagnostics.setBusy(true, '正在调用 Qwen-VL 与 SAN 分析当前画面…', 'inspect');
    sendCmd({cmd: 'inspect'});
  };
  $('sel-ticks').onchange = () => {
    sendCmd({ cmd: 'set_view_opts', ticks: parseInt($('sel-ticks').value, 10) || 2 });
  };
  $('chk-arrows').onchange = () => {
    sendCmd({ cmd: 'set_view_opts', show_arrows: $('chk-arrows').checked });
    if (state.lastFrame && !state.running) drawBEV(state.lastFrame, 1.0);
  };
  $('btn-toggle-boxes').onclick = () => {
    state.showBoxes = !state.showBoxes;
    $('btn-toggle-boxes').textContent = state.showBoxes ? '开放检测框: 开' : '开放检测框: 关';
    if (state.lastFrame) drawRGBOverlay(state.lastFrame);
  };
  $('btn-toggle-depth').onclick = () => {
    state.showDepth = !state.showDepth;
    sendCmd({ cmd: 'set_view_opts', show_depth: state.showDepth });
    if (state.lastFrame) renderFrame(state.lastFrame);
  };
  $('btn-bev-zoom-in').onclick = () => { state.bevScale = Math.min(48, state.bevScale + 4); if (state.lastFrame) drawBEV(state.lastFrame, 1.0); };
  $('btn-bev-zoom-out').onclick = () => { state.bevScale = Math.max(10, state.bevScale - 4); if (state.lastFrame) drawBEV(state.lastFrame, 1.0); };
  $('btn-bev-heading').onclick = () => {
    state.headingUp = !state.headingUp;
    $('btn-bev-heading').textContent = state.headingUp ? '车头朝上' : '正北朝上';
    if (state.lastFrame) drawBEV(state.lastFrame, 1.0);
  };
  $('btn-mm-mode').onclick = () => {
    state.minimapMode = state.minimapMode === 'overview' ? 'follow' : 'overview';
    $('btn-mm-mode').textContent = state.minimapMode === 'overview' ? '全景' : '跟随';
    if (state.lastFrame) drawBEV(state.lastFrame, 1.0);
  };
  $('btn-mm-size').onclick = () => {
    state.minimapExpanded = !state.minimapExpanded;
    $('district-minimap-box').classList.toggle('expanded', state.minimapExpanded);
    $('btn-mm-size').textContent = state.minimapExpanded ? '⤡' : '⤢';
    state.minimapCache = null;
    setTimeout(() => { if (state.lastFrame) drawBEV(state.lastFrame, 1.0); }, 200);
  };

  $('sel-method').onchange = () => {
    state.mode = $('sel-method').value;
    if (state.running) sendCmd({cmd: 'pause'});
    diagnostics.selection();
    notePendingConfig();
  };

  // Sliders
  const sliderSpec = [
    ['sl-vmax', 'sv-vmax', 'v_max_scale', v => `${v.toFixed(2)}x`],
    ['sl-ktan', 'sv-ktan', 'k_tangent', v => v.toFixed(2)],
    ['sl-kbnd', 'sv-kbnd', 'k_boundary', v => v.toFixed(2)],
    ['sl-wvor', 'sv-wvor', 'w_vortex', v => v.toFixed(2)],
    ['sl-rsoc', 'sv-rsoc', 'social_radius', v => `${v.toFixed(2)} m`],
  ];
  function pushOverrides() {
    const ov = {};
    for (const [id, vid, key, fmt] of sliderSpec) {
      const val = parseFloat($(id).value);
      $(vid).textContent = fmt(val);
      ov[key] = val;
    }
    sendCmd({ cmd: 'set_overrides', overrides: ov });
  }
  sliderSpec.forEach(([id]) => { $(id).oninput = pushOverrides; });
  $('btn-reset-sliders').onclick = () => {
    $('sl-vmax').value = '1.00'; $('sl-ktan').value = '1.45'; $('sl-kbnd').value = '1.85';
    $('sl-wvor').value = '1.35'; $('sl-rsoc').value = '1.25';
    pushOverrides();
  };

  // Tabs
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const tab = btn.dataset.tab;
      $('tab-live').style.display = tab === 'live' ? 'grid' : 'none';
      $('tab-editor').style.display = tab === 'editor' ? 'grid' : 'none';
    };
  });

  // Live AST Skill Editor Save
  $('btn-refresh-skills').onclick = async () => applySkills(await fetch('/api/skills').then(r => r.json()));
  $('btn-save-skill').onclick = async () => {
    if (!state.selectedSkill) return;
    $('editor-msg').textContent = '正在执行 AST 安全白名单校验...';
    const resp = await fetch('/api/skill/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ...state.selectedSkill,
        source_code: $('skill-editor-box').value,
      }),
    });
    const data = await resp.json();
    if (data.ok) {
      $('editor-msg').style.color = 'var(--emerald)';
      $('editor-msg').textContent = `✓ AST 校验通过并已热加载！(${data.skill.name})`;
      applySkills(await fetch('/api/skills').then(r => r.json()));
      sendCmd({ cmd: 'reload_skills' });
    } else {
      $('editor-msg').style.color = 'var(--rose)';
      $('editor-msg').textContent = `✖ ${data.error}`;
    }
  };

  connectWS();
  initData();
})();
