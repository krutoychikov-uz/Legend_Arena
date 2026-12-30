// Qo'lda jang: app.js dagi avtomatik jang o'rnini egallaydi
(() => {
  const ICON = { Pyro: "🔥", Cryo: "❄️", Aero: "🌪", Geo: "🪨", Volt: "⚡", Solar: "☀️", Void: "🌑", Prism: "🔮" };
  let box, view, tier, target, busy = false;
  const post = (url, body) => api(url, { method: "POST", body: JSON.stringify(body) });

  function unit(u) {
    const mark = u.uid === view.turn ? "#facc15" : u.uid === target ? "#fb7185" : "#334155";
    return `<div data-uid="${u.uid}" data-side="${u.side}" style="border:2px solid ${mark};border-radius:10px;padding:8px;margin-bottom:6px;opacity:${u.hp ? 1 : 0.35}">
      <div>${ICON[u.element] || ""} ${u.name}</div>
      <div style="height:6px;background:#1e293b;margin:4px 0"><div style="height:6px;width:${(100 * u.hp) / u.max_hp}%;background:${u.side === "player" ? "#34d399" : "#fb7185"}"></div></div>
      <small>${u.hp}/${u.max_hp} ${"●".repeat(u.energy)}</small></div>`;
  }

  function draw() {
    const side = (s) => view.units.filter((u) => u.side === s).map(unit).join("");
    const me = view.units.find((u) => u.uid === view.turn);
    const btn = (a, text, off) => `<button class="btn btn-primary" data-act="${a}" ${off ? "disabled style='opacity:.4'" : ""}>${text}</button>`;
    box.innerHTML = `<h3>${view.title} • ${view.round}-raund</h3>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><div>${side("player")}</div><div>${side("enemy")}</div></div>
      <div style="min-height:80px;font-size:13px;margin:8px 0">${view.log.join("<br>")}</div>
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
      if (view.done) location.reload();
      return;
    }
    if (act === "again") return runAutomatedBattle(tier);
    busy = true;
    try { view = await post("/api/arena/live/act", { action: act, target }); draw(); }
    catch (err) { showToast(err.message); }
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
      draw();
    } catch (err) { showToast(err.message); }
  };
})();
