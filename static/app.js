const tg = window.Telegram?.WebApp || null;
console.log("Telegram mavjud:", !!tg);
console.log("initData mavjud:", !!tg?.initData);
console.log("initData uzunligi:", tg?.initData?.length || 0);
const state = {
  profile: null,
  collection: [],
  tiers: [],
  missions: [],
  leaderboard: null,
  activeFilter: "all",
  battleSpeedMs: 520,
  battleRunning: false,
};

function haptic(type = "light") {
  try {
    if (tg?.HapticFeedback) {
      if (type === "success" || type === "error") {
        tg.HapticFeedback.notificationOccurred(type);
      } else {
        tg.HapticFeedback.impactOccurred(type);
      }
    }
  } catch (_) {}
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.add("hidden"), 2600);
}

async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (tg && tg.initData) {
    headers["X-Telegram-Init-Data"] = tg.initData;
  }

  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let detail = "Request failed";
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}


async function renderWorlds() {
  const grid = document.getElementById("worlds-grid");
  if (!grid) return;
  try {
    const worlds = await api("/api/arena/worlds");
    grid.innerHTML = worlds.map((w) => {
      const done = w.owned.length;
      const pct = Math.round((done / w.total) * 100);
      const color = { origin: "#ffb703", shadow: "#a78bfa", ice: "#38bdf8", fire: "#fb7185", sky: "#5eead4", forest: "#4ade80" }[w.id] || "#ffb703";
      const emoji = { origin: "🌟", shadow: "🌘", ice: "❄️", fire: "🔥", sky: "🏰", forest: "🌳" }[w.id] || "🌟";
      return `
      <article class="world-card" style="--world-accent:${color}">
        <div class="world-card-top"><span class="world-emoji">${emoji}</span><span class="world-status">${done}/${w.total}</span></div>
        <h3>${w.name}</h3>
        <p class="world-type">${done === w.total ? "To‘liq yig‘ildi ✅" : "Yig‘ilmoqda"}</p>
        ${w.unlocked ? `<button type="button" data-world="${w.id}" style="padding:10px 16px;border:0;border-radius:12px;font-weight:700;color:#fff;background:linear-gradient(135deg,#8b5cf6,#38bdf8)">${(localStorage.getItem("world") || "origin") === w.id ? "✔ Tanlangan" : "Tanlash"}</button>` : `<p>🔒 Avvalgi olamni to‘liq yig‘ing</p>`}
        <div style="height:8px;border-radius:4px;background:rgba(255,255,255,.12);margin-top:12px;">
          <div style="height:100%;width:${pct}%;border-radius:4px;background:${color};"></div>
        </div>
        ${done === w.total || w.legacy ? (w.claimed
          ? `<p style="margin-top:12px;">Mukofot olingan</p>`
          : `<button data-claim="${w.id}" style="margin-top:12px;width:100%;padding:10px;border:0;border-radius:12px;background:${color};color:#111;font-weight:800;">◆ ${w.reward} olish</button>`) : ""}
      </article>`;
    }).join("");
    grid.querySelectorAll("[data-claim]").forEach((btn) => {
      btn.onclick = async () => {
        btn.disabled = true;
        try {
          const r = await api(`/api/arena/worlds/${btn.dataset.claim}/claim`, { method: "POST" });
          haptic("success");
          showToast(`+${r.reward} tanga olindi!`);
          setTimeout(() => location.reload(), 1500);
        } catch (e) {
          showToast(e.message);
          btn.disabled = false;
        }
      };
    });
  } catch (e) {
    showToast("Olamlar yuklanmadi");
  }
}

function switchTab(tabName) {
  haptic("light");
  if (tabName === "worlds") renderWorlds();
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));

  const panel = document.getElementById(`tab-${tabName}`);
  const nav = document.querySelector(`.nav-item[data-nav="${tabName}"]`);
  if (panel) panel.classList.add("active");
  if (nav) nav.classList.add("active");

  if (tabName === "collection") loadCollection();
  if (tabName === "worlds") renderWorlds();
  if (tabName === "arena") loadTiers();
  if (tabName === "missions") loadMissions();
  if (tabName === "profile") loadProfile();
}

function openLeaderboardView() {
  switchTab("arena");
  showArenaSubTab("leaderboard");
}

function showArenaSubTab(mode) {
  const battleView = document.getElementById("arena-battle-view");
  const lbView = document.getElementById("arena-leaderboard-view");
  const btnB = document.getElementById("seg-battle-btn");
  const btnR = document.getElementById("seg-rank-btn");

  if (mode === "leaderboard") {
    battleView.classList.add("hidden");
    lbView.classList.remove("hidden");
    btnB.classList.remove("active");
    btnR.classList.add("active");
    loadLeaderboard();
  } else {
    lbView.classList.add("hidden");
    battleView.classList.remove("hidden");
    btnR.classList.remove("active");
    btnB.classList.add("active");
  }
}

function renderProfile() {
  const p = state.profile;
  if (!p) return;

  if (p.dev_mode) {
    document.getElementById("dev-banner").classList.remove("hidden");
  }

  document.getElementById("hud-username").textContent = `@${p.username}`;
  document.getElementById("hud-level").textContent = p.level;
  document.getElementById("hud-coins").textContent = p.coins;

  document.getElementById("home-squad-power").textContent = p.squad_power;
  document.getElementById("home-level").textContent = p.level;
  document.getElementById("home-xp-text").textContent = `${p.xp} / ${p.xp_to_next} XP`;
  const xpPct = Math.min(100, Math.round((p.xp / p.xp_to_next) * 100));
  document.getElementById("home-xp-bar").style.width = `${xpPct}%`;

  const squadGrid = document.getElementById("home-squad-grid");
  const slotMap = new Map(p.team.map((t) => [t.slot_index, t.card]));
  squadGrid.innerHTML = [1, 2, 3]
    .map((idx) => {
      const card = slotMap.get(idx);
      if (!card) {
        return `<div class="mini-slot empty" data-nav="collection">+ Slot ${idx}</div>`;
      }
      return `
        <div class="mini-slot" onclick="switchTab('collection')">
          <div class="stars" style="font-size:10px">${LegendArt.stars(card.hero.rarity)}</div>
${LegendArt.renderHeroSVG(card.hero)}
          <div style="font-weight:800;font-size:13px;margin:4px 0;">${card.hero.name}</div>
          <div style="font-size:10px;color:#94a3b8;">${card.hero.element} • Lv.${card.card_level}</div>
          <div style="font-size:11px;color:#38bdf8;font-weight:700;margin-top:4px;">PWR ${card.power}</div>
        </div>
      `;
    })
    .join("");

  // Profile tab
  document.getElementById("profile-display-name").textContent = p.display_name;
  document.getElementById("profile-username").textContent = `@${p.username}`;
  const photo = p.avatar || tg?.initDataUnsafe?.user?.photo_url;
  if (photo) document.getElementById("profile-avatar").innerHTML = "<img src='" + photo + "' style='width:100%;height:100%;border-radius:50%;object-fit:cover'>";
  document.getElementById("prof-level").textContent = p.level;
  document.getElementById("prof-coins").textContent = p.coins;
  document.getElementById("prof-wins").textContent = p.wins;
  const wr = p.battles_played ? Math.round((p.wins / p.battles_played) * 100) : 0;
  document.getElementById("prof-winrate").textContent = `${wr}%`;

  const logsEl = document.getElementById("recent-battles-list");
  if (!p.recent_battles.length) {
    logsEl.innerHTML = `<div class="glass-card log-row" style="color:#94a3b8;">No Arena battles fought yet.</div>`;
  } else {
    logsEl.innerHTML = p.recent_battles
      .map(
        (b) => `
        <div class="glass-card log-row" style="display:flex;justify-content:space-between;align-items:center;">
          <div>
            <strong>${b.won ? "🏆 Victory" : "💥 Defeat"}</strong> vs ${b.opponent_name}
            <div style="font-size:11px;color:#94a3b8;">${b.rounds} rounds</div>
          </div>
          <div style="text-align:right;font-size:11px;color:#fcd34d;font-weight:700;">
            +${b.coins_earned} ◆ • +${b.xp_earned} XP
          </div>
        </div>
      `
      )
      .join("");
  }
}

async function loadProfile() {
  state.profile = await api("/api/profile");
  renderProfile();
}

function renderCollection() {
  const cards = state.collection;
  const p = state.profile;
  if (p) {
    document.getElementById("collection-count").textContent = `${p.owned_heroes_count} / ${p.total_heroes_count} Heroes`;
  }

  // Team slots bar
  const slotsMap = new Map();
  cards.forEach((c) => {
    if (c.slot_index) slotsMap.set(c.slot_index, c);
  });

  const bar = document.getElementById("team-slots-bar");
  bar.innerHTML = [1, 2, 3]
    .map((slot) => {
      const c = slotsMap.get(slot);
      if (!c) {
        return `<div class="mini-slot empty">Empty Slot ${slot}</div>`;
      }
      return `
        <div class="mini-slot" data-card-id="${c.card_id}">
          <div style="font-size:10px;color:#38bdf8;font-weight:800;">SLOT ${slot}</div>
${LegendArt.renderHeroSVG(c.hero)}
          <div style="font-weight:800;font-size:13px;margin:3px 0;">${c.hero.name}</div>
          <div class="stars" style="font-size:10px">${LegendArt.stars(c.hero.rarity)}</div>
          <div style="font-size:10px;color:#94a3b8;">PWR ${c.power}</div>
        </div>
      `;
    })
    .join("");

  bar.querySelectorAll("[data-card-id]").forEach((el) => {
    el.addEventListener("click", () => {
      const card = cards.find((c) => c.card_id === Number(el.dataset.cardId));
      if (card) openCardModal(card);
    });
  });

  const filtered =
    state.activeFilter === "all"
      ? cards
      : cards.filter((c) => String(c.hero.rarity) === state.activeFilter);

  const grid = document.getElementById("collection-grid");
  grid.innerHTML = filtered
    .map(
      (c) => `
      <div class="hero-card rarity-${c.hero.rarity}" data-card-id="${c.card_id}">
        <div class="card-top-row">
          <span class="stars">${LegendArt.stars(c.hero.rarity)}</span>
          ${c.slot_index ? `<span class="squad-tag">SLOT ${c.slot_index}</span>` : `<span style="color:#94a3b8;">Lv.${c.card_level}</span>`}
        </div>
        ${LegendArt.renderHeroSVG(c.hero)}
        <div class="card-name">${c.hero.name}</div>
        <div class="card-title">${c.hero.title} • ${c.hero.element}</div>
        <div class="card-stats-row">
          <div>ATK<strong>${c.attack}</strong></div>
          <div>DEF<strong>${c.defense}</strong></div>
          <div>SPD<strong>${c.speed}</strong></div>
        </div>
      </div>
    `
    )
    .join("");

  grid.querySelectorAll(".hero-card").forEach((el) => {
    el.addEventListener("click", () => {
      const card = cards.find((c) => c.card_id === Number(el.dataset.cardId));
      if (card) openCardModal(card);
    });
  });
}

async function loadCollection() {
  state.collection = await api("/api/collection");
  renderCollection();
}

async function assignCardToSlot(cardId, targetSlot) {
  haptic("medium");
  const slots = [null, null, null];
  state.collection.forEach((c) => {
    if (c.slot_index >= 1 && c.slot_index <= 3) {
      slots[c.slot_index - 1] = c.card_id;
    }
  });

  const existingIdx = slots.indexOf(cardId);
  const replaced = slots[targetSlot - 1];
  if (existingIdx !== -1) {
    slots[existingIdx] = replaced;
  }
  slots[targetSlot - 1] = cardId;

  const finalIds = slots.filter(Boolean);
  await api("/api/team", {
    method: "PUT",
    body: JSON.stringify({ card_ids: finalIds }),
  });

  closeModal();
  showToast(`Assigned to Squad Slot ${targetSlot}`);
  await Promise.all([loadProfile(), loadCollection()]);
}

function openCardModal(card, summonInfo = null) {
  haptic("light");
  const modal = document.getElementById("modal-content");
  const overlay = document.getElementById("modal-overlay");

  const summonBanner = summonInfo
    ? `<div class="badge-neon" style="margin-bottom:8px;">
         ${summonInfo.is_duplicate ? `DUPLICATE MERGED! +${summonInfo.bonus_coins} ◆` : "NEW GUARDIAN UNLOCKED!"}
       </div>`
    : "";

  modal.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <span class="stars">${LegendArt.stars(card.hero.rarity)}</span>
      <button class="chip-btn" id="modal-close-btn">✕ Close</button>
    </div>
    ${summonBanner}
    ${LegendArt.renderHeroSVG(card.hero)}
    <h2 style="margin:6px 0 2px;">${card.hero.name} — ${card.hero.title}</h2>
    <div style="font-size:12px;color:#94a3b8;margin-bottom:10px;">
      ${card.hero.element} • ${card.hero.role} • Card Lv.${card.card_level} (Copies: ${card.copies})
    </div>
    <div class="card-stats-row" style="margin-bottom:10px;padding:8px;">
      <div>ATK<strong>${card.attack}</strong></div>
      <div>DEF<strong>${card.defense}</strong></div>
      <div>SPD<strong>${card.speed}</strong></div>
    </div>
    <div style="background:rgba(255,255,255,0.05);padding:10px;border-radius:10px;font-size:12px;margin-bottom:8px;">
      <strong style="color:#7dd3fc;">Ability: ${card.hero.ability_name}</strong>
      <div style="color:#cbd5e1;margin-top:3px;">${card.hero.ability_desc}</div>
    </div>
    <p style="font-size:11px;color:#94a3b8;margin:0 0 12px;">${card.hero.lore}</p>
    <div style="font-size:11px;font-weight:700;color:#cbd5e1;">Faol jamoaga qo‘shish:</div>
    <div class="slot-picker-row">
      <button class="btn btn-blue" data-assign="1">Slot 1</button>
      <button class="btn btn-blue" data-assign="2">Slot 2</button>
      <button class="btn btn-blue" data-assign="3">Slot 3</button>
    </div>
  `;

  overlay.classList.remove("hidden");
  document.getElementById("modal-close-btn").onclick = closeModal;
  modal.querySelectorAll("[data-assign]").forEach((btn) => {
    btn.onclick = () => assignCardToSlot(card.card_id, Number(btn.dataset.assign));
  });
}

document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-world]");
  if (!btn) return;
  localStorage.setItem("world", btn.dataset.world);
  renderWorlds();
  showToast("Olam tanlandi");
});

function closeModal() {
  document.getElementById("modal-overlay").classList.add("hidden");
}

function openTenModal(results) {
  const modal = document.getElementById("modal-content");
  modal.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <strong>10 ta karta</strong>
      <button class="chip-btn" id="modal-close-btn">✕ Yopish</button>
    </div>
    <div class="cards-grid" style="max-height:70vh;overflow-y:auto;">
      ${results
        .map(
          (r, i) => `
        <div data-result="${i}" style="text-align:center;font-size:12px;">
          <span class="stars">${LegendArt.stars(r.card.hero.rarity)}</span>
          ${LegendArt.renderHeroSVG(r.card.hero)}
          <div><strong>${r.card.hero.name}</strong></div>
          <div style="color:#94a3b8;">${r.is_duplicate ? `Takroriy +${r.bonus_coins} ◆` : "YANGI!"}</div>
        </div>`
        )
        .join("")}
    </div>
  `;
  document.getElementById("modal-overlay").classList.remove("hidden");
  document.getElementById("modal-close-btn").onclick = closeModal;
  modal.querySelectorAll("[data-result]").forEach((el) => {
    el.onclick = () => {
      const r = results[Number(el.dataset.result)];
      openCardModal(r.card, r);
    };
  });
}

async function loadReferral() {
  try {
    const res = await api("/api/referral");
    document.getElementById("ref-info").textContent =
      `Siz +${res.inviter_coins} ◆, do‘stingiz +${res.invitee_coins} ◆ oladi • Taklif qilinganlar: ${res.count}`;
    const btn = document.getElementById("btn-invite");
    btn.disabled = false;
    btn.onclick = () => {
      if (tg && tg.openTelegramLink) tg.openTelegramLink(res.share_url);
      else window.open(res.share_url, "_blank");
    };
  } catch (_) {
    document.getElementById("ref-info").textContent = "Havolani yuklab bo‘lmadi.";
  }
}

const freeCapsule = { stock: 0, max: 5, readyAt: 0, loading: false };

async function loadFreeCapsule() {
  if (freeCapsule.loading) return;
  freeCapsule.loading = true;
  try {
    const res = await api("/api/gacha/free");
    freeCapsule.stock = res.stock;
    freeCapsule.max = res.max;
    freeCapsule.readyAt = res.next_in ? Date.now() + res.next_in * 1000 : 0;
    renderFreeCapsule();
  } catch (_) {
    freeCapsule.readyAt = Date.now() + 30000;
  }
  freeCapsule.loading = false;
}

function renderFreeCapsule() {
  const btn = document.getElementById("btn-summon-free");
  const info = document.getElementById("free-info");
  const left = Math.max(0, Math.ceil((freeCapsule.readyAt - Date.now()) / 1000));
  const pad = (n) => String(n).padStart(2, "0");
  const timer = `${Math.floor(left / 3600)}:${pad(Math.floor((left % 3600) / 60))}:${pad(left % 60)}`;
  btn.disabled = freeCapsule.stock < 1;
  btn.textContent = freeCapsule.stock > 0 ? "Bepul ochish" : `Kutish: ${timer}`;
  info.textContent = `Zaxira ${freeCapsule.stock}/${freeCapsule.max}` +
    (freeCapsule.stock > 0 && freeCapsule.readyAt ? ` • Yangisi: ${timer}` : " • Har 2 soatda 1 ta");
}

function tickFreeCapsule() {
  if (!freeCapsule.readyAt) return;
  if (Date.now() >= freeCapsule.readyAt) loadFreeCapsule();
  else renderFreeCapsule();
}

async function summonCapsule(capsuleType) {
  haptic("medium");
  try {
    const res = await api("/api/gacha/open", {
      method: "POST",
      body: JSON.stringify({ capsule_type: capsuleType, world_id: localStorage.getItem("world") || "origin" }),
    });
    haptic("success");
    await Promise.all([loadProfile(), loadCollection()]);
    if (res.results.length > 1) openTenModal(res.results);
    else openCardModal(res.card, res.results[0]);
    if (res.leveled_up) {
      showToast(`Level Up! Qo‘riqchi darajasi ${res.level}`);
    }
  } catch (err) {
    haptic("error");
    showToast(err.message);
  }
}

async function loadTiers() {
  if (!state.tiers.length) {
    state.tiers = await api("/api/arena/tiers");
  }
  const container = document.getElementById("tiers-list");
  container.innerHTML = state.tiers
    .map(
      (t) => `
      <div class="glass-card tier-card">
        <div class="tier-head">
          <h3>${t.name}</h3>
          <span class="tier-pwr">Rec. PWR ${t.recommended_power}</span>
        </div>
        <div class="tier-enemies">
          ${t.subtitle} • Rewards: <strong>+${t.reward_coins} ◆</strong>, <strong>+${t.reward_xp} XP</strong>
        </div>
        <button class="btn btn-primary btn-full battle-launch-btn" data-tier="${t.code}">
          ⚔️ Jangni boshlash
        </button>
      </div>
    `
    )
    .join("");

  container.querySelectorAll(".battle-launch-btn").forEach((btn) => {
    btn.addEventListener("click", () => runAutomatedBattle(btn.dataset.tier));
  });
}

const ENEMY_ART = {
  "Phantom Magnus": "/static/images/heroes/magnus.jpg",
  "Apex Akira": "/static/images/heroes/akira.jpg",
};

function battleArt(u, side) {
  if (side === "player") {
    const card = state.collection.find((c) => c.hero.name === u.name);
    if (card) return LegendArt.renderHeroSVG(card.hero);
  }
  const slug = u.name.toLowerCase().replace(/[^a-z0-9]+/g, "_");
  const src = ENEMY_ART[u.name] || `/static/images/enemies/${slug}.jpg`;
  return `<div class="enemy-art"><span>${LegendArt.elementSymbol(u.element)}</span><img src="${src}" alt="" onerror="this.remove()"></div>`;
}

function renderUnitBars(units, side) {
  return units
    .map(
      (u) => `
      <div class="unit-bar bu" id="unit-${side}-${u.name.replace(/\s+/g, "_")}">
        <div class="stars">${LegendArt.stars(u.rarity)}</div>
        ${battleArt(u, side)}
        <div class="bu-name">${u.name}</div>
        <div class="hp-track">
          <div class="hp-fill ${side === "enemy" ? "enemy-hp" : ""}" style="width:100%"></div>
        </div>
        <span class="hp-text">${u.max_hp}/${u.max_hp}</span>
      </div>
    `
    )
    .join("");
}

async function runAutomatedBattle(tierCode) {
  if (state.battleRunning) return;
  state.battleRunning = true;
  haptic("medium");

  const stage = document.getElementById("battle-stage");
  const feed = document.getElementById("battle-feed");
  const summary = document.getElementById("battle-summary");

  try {
    const res = await api("/api/arena/battle", {
      method: "POST",
      body: JSON.stringify({ tier_code: tierCode }),
    });

    document.body.appendChild(stage);
    stage.classList.add("battle-screen");
    stage.classList.remove("hidden");
    let actions = document.getElementById("battle-actions");
    if (!actions) {
      actions = document.createElement("div");
      actions.id = "battle-actions";
      actions.innerHTML = `
        <button type="button" class="btn btn-ghost" id="battle-close">Yopish</button>
        <button type="button" class="btn btn-primary" id="battle-again">⚔️ Qayta jang</button>
      `;
      stage.appendChild(actions);
      actions.querySelector("#battle-close").onclick = () => stage.classList.add("hidden");
      actions.querySelector("#battle-again").onclick = () => runAutomatedBattle(actions.dataset.tier);
    }
    actions.dataset.tier = tierCode;
    actions.classList.add("hidden");
    summary.classList.add("hidden");
    document.getElementById("battle-stage-title").textContent = res.tier_name;
    document.getElementById("battle-player-units").innerHTML = renderUnitBars(res.player_units, "player");
    document.getElementById("battle-enemy-units").innerHTML = renderUnitBars(res.enemy_units, "enemy");
    feed.innerHTML = "";
    stage.scrollTop = 0;

    for (const ev of res.events) {
      const targetId = `unit-${ev.target_side}-${ev.target_name.replace(/\s+/g, "_")}`;
      const bar = document.getElementById(targetId);
      if (bar) {
        const pct = Math.max(0, Math.round((ev.target_hp_after / ev.target_max_hp) * 100));
        bar.querySelector(".hp-fill").style.width = `${pct}%`;
        bar.querySelector(".hp-text").textContent = `${ev.target_hp_after}/${ev.target_max_hp}`;
        bar.classList.add("hit");
        if (ev.target_hp_after === 0) bar.classList.add("ko");
        setTimeout(() => bar.classList.remove("hit"), 220);
      }

      const line = document.createElement("div");
      line.className = `feed-line ${ev.is_crit ? "feed-crit" : ""}`;
      line.textContent = `[R${ev.round}] ${ev.message}`;
      feed.appendChild(line);
      feed.scrollTop = feed.scrollHeight;

      await new Promise((r) => setTimeout(r, state.battleSpeedMs));
    }

    summary.classList.remove("hidden", "defeat");
    if (!res.won) summary.classList.add("defeat");

    summary.innerHTML = `
      <div style="font-size:16px;font-weight:800;margin-bottom:4px;">
        ${res.won ? "🏆 G‘ALABA!" : "💥 MAG‘LUBIYAT"}
      </div>
      <div style="font-size:12px;">
        <strong>+${res.coins_earned} ◆</strong>, <strong>+${res.xp_earned} XP</strong> • ${res.rounds} raund
      </div>
      ${res.leveled_up ? `<div style="color:#fde047;font-weight:800;margin-top:4px;">Yangi daraja: ${res.new_level}!</div>` : ""}
    `;

    actions.classList.remove("hidden");
    haptic(res.won ? "success" : "error");
    await loadProfile();
  } catch (err) {
    haptic("error");
    showToast(err.message);
  } finally {
    state.battleRunning = false;
  }
}

async function loadMissions() {
  state.missions = await api("/api/missions");
  const container = document.getElementById("missions-list");
  container.innerHTML = state.missions
    .map((m) => {
      const pct = Math.min(100, Math.round((m.progress / m.target) * 100));
      let btnHtml = `<button class="btn btn-ghost" disabled>In Progress</button>`;
      if (m.claimed) {
        btnHtml = `<button class="btn btn-ghost" disabled>✓ Claimed</button>`;
      } else if (m.completed) {
        btnHtml = `<button class="btn btn-gold claim-mission-btn" data-code="${m.code}">Claim Reward</button>`;
      }
      return `
        <div class="glass-card mission-card">
          <div class="mission-top">
            <strong>${m.title}</strong>
            <span class="mission-reward">+${m.reward_coins} ◆ • +${m.reward_xp} XP</span>
          </div>
          <p class="mission-desc">${m.description}</p>
          <div class="progress-track">
            <div class="progress-fill xp-fill" style="width:${pct}%"></div>
          </div>
          <div class="mission-foot">
            <span style="font-size:11px;color:#94a3b8;">Progress: ${m.progress} / ${m.target}</span>
            ${btnHtml}
          </div>
        </div>
      `;
    })
    .join("");

  container.querySelectorAll(".claim-mission-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      haptic("medium");
      try {
        const res = await api(`/api/missions/${btn.dataset.code}/claim`, { method: "POST" });
        haptic("success");
        showToast(`Claimed +${res.reward_coins} ◆ & +${res.reward_xp} XP!`);
        await Promise.all([loadMissions(), loadProfile()]);
      } catch (err) {
        haptic("error");
        showToast(err.message);
      }
    });
  });
}

const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

async function loadLeaderboard() {
  const data = await api("/api/leaderboard");
  const container = document.getElementById("leaderboard-list");
  const days = Math.floor(data.seconds_left / 86400);
  const hours = Math.floor((data.seconds_left % 86400) / 3600);
  const num = (n) => n.toLocaleString("ru-RU");
  const [icon, ...words] = data.league.split(" ");
  const league = words.join(" ") || data.league;
  const stat = (label, value) => `<div class="lb-stat"><span>${label}</span><b>${value}</b></div>`;
  const head = `
    <div class="lb-head">
      <div class="lb-medal">${words.length ? icon : "🎯"}</div>
      <div class="lb-league">${league}</div>
      <div class="lb-progress"><i style="width:${data.progress}%"></i></div>
      <div class="lb-next">${data.next ? `${data.next.name} gacha ${num(data.next.need)} ball` : "Eng yuqori bo‘lim"}</div>
      <div class="lb-stats">
        ${stat("Bu hafta", num(data.my_points))}
        ${stat("Umumiy", num(data.total_points))}
        ${stat("O‘rningiz", data.my_rank ? `#${data.my_rank}` : "—")}
      </div>
      <div class="lb-timer">⏳ Hafta tugashiga: ${days} kun ${hours} soat</div>
      ${data.reward ? `<button class="btn btn-primary btn-full" id="btn-claim-week" style="margin-top:12px">🎁 ${data.reward.league} mukofoti: ${data.reward.coins} ◆</button>` : ""}
    </div>`;
  const rows = data.entries
    .map(
      (e) => `
      <div class="glass-card lb-row ${e.is_me ? "me" : ""}">
        <div class="lb-left">
          <div class="rank-badge">#${e.rank}</div>
          ${e.avatar ? `<img src="${e.avatar}" alt="" style="width:32px;height:32px;border-radius:50%;object-fit:cover">` : ""}
          <div>
            <div style="font-weight:800;font-size:13px;">${esc(e.name)} ${e.is_me ? "(Siz)" : ""}</div>
            <div style="font-size:11px;color:#94a3b8;">${e.icon} ${e.league}</div>
          </div>
        </div>
        <div class="lb-score">
          <b>${num(e.points)}</b><small>bu hafta</small>
          <span>Umumiy: ${num(e.total)}</span>
        </div>
      </div>`
    )
    .join("");
  container.innerHTML = head + (rows || `<div class="glass-card">Bu hafta hali hech kim ball olmadi.</div>`);

  document.getElementById("btn-claim-week")?.addEventListener("click", async (ev) => {
    ev.currentTarget.disabled = true;
    await api("/api/leaderboard/claim", { method: "POST" });
    location.reload();
  });
}

function bindEvents() {
  document.querySelectorAll("[data-nav]").forEach((el) => {
    el.addEventListener("click", () => switchTab(el.dataset.nav));
  });

  document.getElementById("btn-summon-standard").addEventListener("click", () => summonCapsule("standard"));
  document.getElementById("btn-summon-free").addEventListener("click", async (e) => {
    e.currentTarget.disabled = true;
    await summonCapsule("free");
    await loadFreeCapsule();
  });
  document.getElementById("btn-summon-ten").addEventListener("click", () => summonCapsule("ten"));

  document.querySelectorAll("#rarity-filters .filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#rarity-filters .filter-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.activeFilter = chip.dataset.rarity;
      renderCollection();
    });
  });

  document.getElementById("seg-battle-btn").addEventListener("click", () => showArenaSubTab("battle"));
  document.getElementById("seg-rank-btn").addEventListener("click", () => showArenaSubTab("leaderboard"));
  document.getElementById("btn-refresh-leaderboard").addEventListener("click", loadLeaderboard);
  document.getElementById("btn-home-leaderboard").addEventListener("click", openLeaderboardView);
  document.getElementById("btn-profile-leaderboard").addEventListener("click", openLeaderboardView);
  document.getElementById("btn-profile-refresh").addEventListener("click", async () => {
    await loadProfile();
    showToast("Profile synced!");
  });

  document.getElementById("btn-speed-toggle").addEventListener("click", (e) => {
    if (state.battleSpeedMs === 520) {
      state.battleSpeedMs = 220;
      e.target.textContent = "2x tezlik";
    } else {
      state.battleSpeedMs = 520;
      e.target.textContent = "1x tezlik";
    }
  });

  document.getElementById("modal-overlay").addEventListener("click", (e) => {
    if (e.target.id === "modal-overlay") closeModal();
  });
}

async function initApp() {
  if (tg) {
    tg.ready();
    tg.expand();
    try {
      tg.setHeaderColor("#070612");
      tg.setBackgroundColor("#070612");
    } catch (_) {}
  }

  bindEvents();

  try {
    await Promise.all([loadProfile(), loadCollection()]);
  } catch (err) {
    showToast(err.message);
  }

  loadReferral();
  await loadFreeCapsule();
  setInterval(tickFreeCapsule, 1000);
}

document.addEventListener("DOMContentLoaded", initApp);
