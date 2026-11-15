// Request form: switch between the Semester and Monthly plans, and preview the fee
// by asking Flask (/api/fee) with the chosen plan.
const feeForm = document.querySelector("[data-fee-form]");
if (feeForm) {
  const box = document.getElementById("preview");
  const rate = feeForm.dataset.rate;
  const sem = document.getElementById("sem");
  const months = document.getElementById("months");
  const plan = () => feeForm.querySelector("input[name=plan]:checked").value;

  async function preview() {
    const monthly = plan() === "Monthly";
    const semesterId = monthly ? months.dataset.semester : sem.value;
    if (!semesterId) { box.textContent = `Choose a semester to see the fee (₱${rate} per day)`; return; }
    const q = new URLSearchParams({ semester_id: semesterId, plan: plan() });
    if (monthly) q.set("months", months.value);
    try {
      const r = await fetch("/api/fee?" + q);
      const d = await r.json();
      box.textContent = d.error ? d.error
        : `${d.days} days (${d.start} to ${d.end}) × ₱${rate} = ₱${d.fee}`;
    } catch { box.textContent = "Could not compute the fee. Try again."; }
  }

  function showPlan() {
    const p = plan();
    feeForm.querySelectorAll("[data-plan-field]").forEach(f => {
      const on = f.dataset.planField === p;
      f.hidden = !on;
      f.querySelectorAll("select").forEach(el => { el.disabled = !on; });   // only the visible one is sent
    });
    feeForm.querySelectorAll(".plan-option").forEach(o =>
      o.classList.toggle("is-selected", o.querySelector("input").checked));
    preview();
  }

  feeForm.querySelectorAll("input[name=plan]").forEach(r => r.addEventListener("change", showPlan));
  sem.addEventListener("change", preview);
  months?.addEventListener("change", preview);
  showPlan();
}

// Ask before approve / reject / release / delete / cancel.
// Uses the confirm dialog from the app layout; falls back to window.confirm.
const confirmDialog = document.getElementById("confirm-modal");
let pendingForm = null;
document.querySelectorAll("form[data-confirm]").forEach(f =>
  f.addEventListener("submit", e => {
    e.preventDefault();
    if (!confirmDialog || typeof confirmDialog.showModal !== "function") {
      if (confirm(f.dataset.confirm)) f.submit();
      return;
    }
    pendingForm = f;
    document.getElementById("confirm-modal-message").textContent = f.dataset.confirm;
    confirmDialog.returnValue = "";
    confirmDialog.showModal();
  }));
if (confirmDialog) {
  confirmDialog.addEventListener("close", () => {
    // form.submit() skips the submit listener, so this does not reopen the dialog.
    if (confirmDialog.returnValue === "confirm" && pendingForm) pendingForm.submit();
    pendingForm = null;
  });
  // Click on the backdrop closes like Cancel.
  confirmDialog.addEventListener("click", e => { if (e.target === confirmDialog) confirmDialog.close("cancel"); });
}

// Dialogs: [data-dialog-open="id"] opens one; [data-dialog-close] or a backdrop click closes it.
document.querySelectorAll("[data-dialog-open]").forEach(btn =>
  btn.addEventListener("click", () => document.getElementById(btn.dataset.dialogOpen)?.showModal()));
document.querySelectorAll("dialog").forEach(d => {
  if (d.id === "confirm-modal") return;             // handled above
  d.querySelectorAll("[data-dialog-close]").forEach(b => b.addEventListener("click", () => d.close()));
  d.addEventListener("click", e => { if (e.target === d) d.close(); });
});

// Manage lockers: clicking a cabinet door opens that locker's panel. Only the actions that
// apply to its status are shown (same rules the server enforces).
const panel = document.getElementById("locker-panel");
if (panel) {
  const field = name => panel.querySelector(`[data-panel="${name}"]`);
  document.querySelectorAll("[data-locker]").forEach(door =>
    door.addEventListener("click", () => {
      const d = door.dataset;
      field("id").textContent = d.locker;
      field("place").textContent = `${d.building} · Floor ${d.floor}`;
      panel.querySelectorAll("[data-panel-value=id]").forEach(i => { i.value = d.locker; });
      panel.querySelectorAll("[data-badge]").forEach(b => { b.hidden = b.dataset.badge !== d.status; });
      document.getElementById("panel-building").value = d.building;
      document.getElementById("panel-floor").value = d.floor;

      field("holder").classList.toggle("hidden", !d.holder);   // a class, so it can switch to grid
      field("holder").classList.toggle("grid", Boolean(d.holder));
      field("holder-name").textContent = d.holderName || d.holder;
      field("holder-id").textContent = d.holderName ? d.holder : "";
      field("ends").textContent = d.ends || "-";

      const show = {
        maintain: d.status === "Available",
        repair: d.status === "Under Maintenance",
        release: Boolean(d.assignment),
        remove: d.status === "Available",
      };
      panel.querySelectorAll("[data-panel-show]").forEach(f => { f.hidden = !show[f.dataset.panelShow]; });
      const release = panel.querySelector("[data-panel-show=release]");
      if (d.assignment) release.action = `/admin/release/${encodeURIComponent(d.assignment)}`;
      panel.querySelector("[data-panel-show=remove]").dataset.confirm = `Remove locker ${d.locker}? This cannot be undone.`;
      panel.showModal();
    }));
}

// Color-blind mode switch (Settings page / renter menu). Saved in this browser;
// base.html applies it before the page paints on the next load.
document.querySelectorAll("[data-cvd-toggle]").forEach(sw => {
  const sync = () => sw.setAttribute("aria-checked", String(document.documentElement.dataset.cvd === "on"));
  sync();
  sw.addEventListener("click", () => {
    const on = document.documentElement.dataset.cvd !== "on";
    if (on) document.documentElement.dataset.cvd = "on";
    else delete document.documentElement.dataset.cvd;
    try { localStorage.setItem("lockerlog-cvd", on ? "on" : "off"); } catch (e) {}
    document.querySelectorAll("[data-cvd-toggle]").forEach(other =>
      other.setAttribute("aria-checked", String(on)));
  });
});

// Dismiss flash messages
document.querySelectorAll("[data-flash-dismiss]").forEach(btn =>
  btn.addEventListener("click", () => {
    const msg = btn.closest(".flash");
    msg.classList.add("hide");
    setTimeout(() => msg.remove(), matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 200);
  }));
