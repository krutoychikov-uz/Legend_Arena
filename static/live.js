// Qo'lda jang: app.js dagi avtomatik jang o'rnini egallaydi
(() => {
  const ICON = { Pyro: "🔥", Cryo: "❄️", Aero: "🌪", Geo: "🪨", Volt: "⚡", Solar: "☀️", Void: "🌑", Prism: "🔮" };
  let box, view, tier, target, busy = false;
  const post = (url, body) => api(url, { method: "POST", body: JSON.stringify(body) });

  // kartalar bir marta yaratiladi, keyin faqat raqamlar yangilanadi
  const CSS = `
    .lv-title{text-align:center;font-weight:700;padding:6px}
    .lv-field{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0 8px}
    .lv-col{display:flex;flex-direction:column;gap:6px;min-height:0}
    .lv-card{flex:1;min-height:0;position:relative;overflow:hidden;border:2px solid #334155;border-radius:12px;background:#111827}
    .lv-art,.lv-art>*{position:absolute;inset:0;width:100%;height:100%}
    .lv-art .card-art,.lv-art .enemy-art{position:absolute;inset:0;width:100%;height:100%!important;max-height:none!important;aspect-ratio:auto!important;margin:0;border-radius:0}
    .lv-art img{width:100%;height:100%;object-fit:cover!important;object-position:50% 20%}
    .lv-art .enemy-art span{display:none}
    .lv-info{position:absolute;left:0;right:0;bottom:0;padding:14px 6px 4px;font-size:12px;background:linear-gradient(transparent,rgba(0,0,0,.92))}
    .lv-track{height:5px;background:#1e293b;border-radius:3px;margin:2px 0}
    .lv-hp{height:5px;border-radius:3px;transition:width .3s}
    .lv-bar{padding:6px 8px calc(8px + env(safe-area-inset-bottom));background:#0f172a;border-top:1px solid #334155;text-align:center}
    .lv-log{font-size:11px;color:#cbd5e1;height:30px;overflow:hidden}
    .lv-hint{font-size:12px;margin:2px 0 6px}
    .lv-row{display:flex;gap:8px}
    .lv-btn{flex:1;border:1px solid rgba(255,255,255,.25);border-radius:14px;padding:8px 4px;color:#fff;font-weight:700;font-size:12px;box-shadow:0 4px 0 rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.3)}
    .lv-btn b{display:block;font-size:22px}
    .lv-btn:active{transform:translateY(3px);box-shadow:0 1px 0 rgba(0,0,0,.45)}
    .lv-btn:disabled{filter:grayscale(.8);opacity:.45}
    .lv-attack{background:linear-gradient(#f97316,#b91c1c)}
    .lv-guard{background:linear-gradient(#38bdf8,#1d4ed8)}
    .lv-ability{background:linear-gradient(#c084fc,#6d28d9)}
    .lv-close{background:linear-gradient(#475569,#1e293b)}`;

  function build() {
    const card = (u) => `<div class="lv-card" data-uid="${u.uid}" data-side="${u.side}">
      <div class="lv-art">${battleArt(u, u.side)}</div>
      <div class="lv-info">${ICON[u.element] || ""} ${u.name}
        <div class="lv-track"><div class="lv-hp" style="background:${u.side === "player" ? "#34d399" : "#fb7185"}"></div></div>
        <small></small></div></div>`;
    const side = (s) => view.units.filter((u) => u.side === s).map(card).join("");
    box.style.cssText = "position:fixed;inset:0;z-index:999;display:flex;flex-direction:column;background:#0b1020;color:#fff";
    box.innerHTML = `<style>${CSS}</style><div class="lv-title"></div>
      <div class="lv-field"><div class="lv-col">${side("player")}</div><div class="lv-col">${side("enemy")}</div></div>
      <div class="lv-bar"></div>`;
  }

  function draw() {
    box.querySelector(".lv-title").textContent = `${view.title} • ${view.round}-raund`;
    view.units.forEach((u) => {
      const el = box.querySelector(`[data-uid="${u.uid}"]`);
      const mark = u.uid === view.turn ? "#facc15" : u.uid === target ? "#fb7185" : "";
      el.style.borderColor = mark || "#334155";
      el.style.boxShadow = mark ? `0 0 12px ${mark}` : "none";
      el.style.opacity = u.hp ? 1 : 0.3;
      el.querySelector(".lv-hp").style.width = `${(100 * u.hp) / u.max_hp}%`;
      el.querySelector("small").textContent = `${u.hp}/${u.max_hp} ${"●".repeat(u.energy)}`;
    });
    const me = view.units.find((u) => u.uid === view.turn);
    const btn = (a, cls, icon, text, off) => `<button class="lv-btn lv-${cls}" data-act="${a}" ${off ? "disabled" : ""}><b>${icon}</b>${text}</button>`;
    box.querySelector(".lv-bar").innerHTML = `<div class="lv-log">${view.log.slice(-2).join("<br>")}</div>
      ${view.done
        ? `<div class="lv-hint"><b>${view.won ? "G‘alaba!" : "Mag‘lubiyat"}</b> +${view.coins} tanga, +${view.xp} XP</div>
           <div class="lv-row">${btn("again", "ability", "⚔️", "Qayta jang")}${btn("close", "close", "✖", "Yopish")}</div>`
        : `<div class="lv-hint">${view.warning ? `<b style="color:#facc15">${view.warning}</b><br>` : ""}<b>${me.name}</b> navbati • dushmanni tanlang</div>
           <div class="lv-row">${btn("attack", "attack", "🗡", "Zarba")}${btn("guard", "guard", "🛡", "Himoya")}${btn("ability", "ability", "✨", me.ability, me.energy < 2)}${btn("close", "close", "✖", "Yopish")}</div>`}`;
  }

  async function click(e) {
    const foe = e.target.closest('[data-side="enemy"]');
    if (foe) { target = foe.dataset.uid; return draw(); }
    const act = e.target.closest("[data-act]")?.dataset.act;
    if (!act || busy) return;
    if (act === "close") {
      box.remove();
      if (view.done) { loadProfile(); loadTiers(); }
      return;
    }
    if (act === "again") return runAutomatedBattle(tier);
    busy = true;
    const pressed = e.target.closest("[data-act]");
    pressed.textContent = "⏳ ...";
    try { view = await post("/api/arena/live/act", { action: act, target }); draw(); }
    catch (err) { showToast(err.message); draw(); }
    busy = false;
  }

  window.runAutomatedBattle = async (code) => {
    try {
      view = await post("/api/arena/live", { tier_code: code });
      tier = code;
      target = null;
      box?.remove();
      box = document.createElement("div");
      box.style.cssText = "position:fixed;inset:0;z-index:999;overflow:auto;background:#0b1020;color:#fff;padding:16px";
      box.onclick = click;
      document.body.appendChild(box);
      build();
      draw();
    } catch (err) { showToast(err.message); }
  };
})();
