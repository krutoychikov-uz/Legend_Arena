// Profilni tahrirlash: taxallus va avatar
(() => {
  const actions = document.querySelector("#tab-profile .profile-actions");
  const box = document.createElement("div");
  box.className = "glass-card hidden";
  box.style.cssText = "padding:16px;margin-top:12px;text-align:center";
  box.innerHTML = `
    <input id="nick-input" maxlength="20" placeholder="Yangi taxallus"
      style="width:100%;box-sizing:border-box;padding:10px;border-radius:10px;border:1px solid #334155;background:#0f172a;color:#fff">
    <div id="nick-price" style="font-size:11px;color:#94a3b8;margin:6px 0"></div>
    <button class="btn btn-primary btn-full" id="nick-save">Taxallusni saqlash</button>
    <button class="btn btn-ghost btn-full" id="avatar-pick" style="margin-top:8px">🖼 Rasm yuklash</button>
    <input type="file" id="avatar-file" accept="image/*" hidden>`;

  const open = document.createElement("button");
  open.className = "btn btn-ghost";
  open.textContent = "✏️ Tahrirlash";
  actions.appendChild(open);
  actions.closest(".profile-hero").after(box);

  const $ = (id) => box.querySelector("#" + id);
  const price = () => {
    const p = state.profile?.name_price;
    $("nick-price").textContent = p ? `O‘zgartirish narxi: ${p} ◆` : "Birinchi o‘zgartirish bepul";
  };
  open.onclick = () => { box.classList.toggle("hidden"); price(); };

  async function send(path, body) {
    try {
      await api(path, { method: "POST", body: JSON.stringify(body) });
      await loadProfile();
      price();
      showToast("Saqlandi ✅");
    } catch (err) { showToast(err.message); }
  }

  $("nick-save").onclick = () => send("/api/me/name", { name: $("nick-input").value });
  $("avatar-pick").onclick = () => $("avatar-file").click();
  $("avatar-file").onchange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const img = new Image();
    img.onload = () => {
      // markazidan kvadrat qirqib, 200x200 ga kichraytiramiz
      const side = Math.min(img.width, img.height);
      const c = document.createElement("canvas");
      c.width = c.height = 200;
      c.getContext("2d").drawImage(img, (img.width - side) / 2, (img.height - side) / 2, side, side, 0, 0, 200, 200);
      URL.revokeObjectURL(img.src);
      send("/api/me/avatar", { image: c.toDataURL("image/jpeg", 0.8) });
    };
    img.onerror = () => showToast("Bu rasmni ochib bo‘lmadi.");
    img.src = URL.createObjectURL(file);
    e.target.value = "";
  };
})();
