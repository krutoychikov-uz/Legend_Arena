// Qo'lda jang: app.js dagi avtomatik jang o'rnini egallaydi
(() => {
  const ICON = { Pyro: "🔥", Cryo: "❄️", Aero: "🌪", Geo: "🪨", Volt: "⚡", Solar: "☀️", Void: "🌑", Prism: "🔮" };
  let box, view, tier, target, busy = false;
  const post = (url, body) => api(url, { method: "POST", body: JSON.stringify(body) });

  // kartalar bir marta yaratiladi, keyin faqat raqamlar yangilanadi
  function build() {
    const card = (u) => `<div data-uid="${u.uid}" data-side="${u.side}" style="border:2px solid #334155;border-radius:10px;padding:6px;margin-bottom:6px">
      <div class="lv-art">${battleArt(u, u.side)}</div>
      <div>${ICON[u.element] || ""} ${u.name}</div>
      <div style="height:6px;background:#1e293b;margin:4px 0"><div class="lv-hp" style="height:6px;background:${u.side === "player" ? "#34d399" : "#fb7185"}"></div></div>
      <small></small></div>`;
    const side = (s) => view.units.filter((u) => u.side === s).map(card).join("");
    box.innerHTML = `<style>.lv-art{height:84px;overflow:hidden;border-radius:8px}.lv-art>*{width:100%;height:100%}.lv-art img{width:100%;height:100%;object-fit:cover}.lv-art .enemy-art span{display:none}</style>
      <h3 class="lv-title"></h3>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><div>${side("player")}</div><div>${side("enemy")}</div></div>
      <div class="lv-bottom"></div>`;
  }

  function draw() {
    box.querySelector(".lv-title").textContent = `${view.title} • ${view.round}-raund`;
    view.units.forEach((u) => {
      const el = box.querySelector(`[data-uid="${u.uid}"]`);
      el.style.borderColor = u.uid === view.turn ? "#facc15" : u.uid === target ? "#fb7185" : "#334155";
      el.style.opacity = u.hp ? 1 : 0.35;
      el.querySelector(".lv-hp").style.width = `${(100 * u.hp) / u.max_hp}%`;
      el.querySelector("small").textContent = `${u.hp}/${u.max_hp} ${"●".repeat(u.energy)}`;
    });
    const me = view.units.find((u) => u.uid === view.turn);
    const btn = (a, text, off) => `<button class="btn btn-primary" data-act="${a}" ${off ? "disabled style='opacity:.4'" : ""}>${text}</button>`;
    box.querySelector(".lv-bottom").innerHTML = `<div style="min-height:60px;font-size:13px;margin:8px 0">${view.log.join("<br>")}</div>
      ${view.done
        ? `<h2>${view.won ? "G‘alaba!" : "Mag‘lubiyat"}</h2><p>+${view.coins} tanga, +${view.xp} XP</p>${btn("again", "⚔️ Qayta jang")}`
        : `<p><b>${me.name}</b> navbati. Nishon uchun dushmanni bosing.</p>
           <div style="display:grid;gap:6px">${btn("attack", "🗡 Zarba")}${btn("guard", "🛡 Himoya")}${btn("ability", "✨ " + me.ability + " (●●)", me.energy < 2)}</div>`}
      <button class="btn btn-ghost" data-act="close" style="margin-top:8px">Yopish</button>
      <p style="font-size:11px;color:#94a3b8">🔥>❄️>🌪>🪨>⚡>🔥 • ☀️⇄🌑</p>`;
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
