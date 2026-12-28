"use strict";
const one = selector => document.querySelector(selector);
one("#menu")?.addEventListener("click", event => {
  event.currentTarget.setAttribute("aria-expanded", one("nav").classList.toggle("open"));
});
one("[data-demo]")?.addEventListener("click", event => {
  one("[name=username]").value = one("[name=username]").defaultValue;
  one("[name=password]").value = event.currentTarget.dataset.demo;
});
one("#search")?.addEventListener("input", event => {
  const query = event.target.value.trim().toLowerCase();
  document.querySelectorAll(".meeting").forEach(row => {
    row.hidden = !row.textContent.toLowerCase().includes(query);
  });
  one("#no-match").hidden = !!one(".meeting:not([hidden])");
});
const form = one("#new");
if (form) {
  const box = one("#speakers"), consent = form.elements.consent;
  let revision = 0;
  function reset() {
    revision++;
    box.replaceChildren();
    consent.checked = false;
    one("#extract").disabled = true;
  }
  function update() {
    one("#extract").disabled = !consent.checked || !box.querySelector(":checked");
    const provider = one("#provider").dataset.provider;
    one("#provider").textContent = form.elements.version.value === "v0_rules"
      ? "Rules mode · Local processing" : provider === "mock"
      ? "Mock provider · No external calls" : "Selected speakers’ text will be sent to " + provider + ".";
  }
  async function detect() {
    reset();
    const current = revision;
    box.textContent = "Detecting speakers…";
    try {
      const response = await fetch("/meetings/speakers", {method:"POST", body:new FormData(form)});
      const data = await response.json();
      if (current !== revision) return;
      box.replaceChildren();
      if (!response.ok) {
        box.textContent = data.detail;
        return;
      }
      for (const name of data.speakers) {
        const label = document.createElement("label");
        const input = document.createElement("input");
        Object.assign(input, {name:"speakers", type:"checkbox", value:name});
        label.className = "choice";
        label.append(input, document.createTextNode(name));
        box.append(label);
      }
    } catch {
      if (current === revision) box.textContent = "Check the file size and your session, then retry.";
    }
  }
  one("#detect").onclick = detect;
  form.elements.file.onchange = detect;
  form.elements.transcript.oninput = reset;
  form.onchange = event => {
    if (event.target.name === "speakers" || event.target.name === "version") consent.checked = false;
    update();
  };
  form.onsubmit = () => { one("#extract").disabled = true; };
  update();
  if (form.elements.transcript.value) detect();
}
document.querySelectorAll(".edit").forEach(button => {
  button.onclick = () => {
    const edit = button.form.elements.edit;
    edit.disabled = !edit.disabled;
    edit.closest("div").hidden = edit.disabled;
    button.form.querySelector("[value=approve]").hidden = !edit.disabled;
    button.textContent = edit.disabled ? "Edit" : "Cancel edit";
    if (!edit.disabled) edit.focus();
  };
});
const canvas = one("[data-chart]");
if (canvas && window.Chart) {
  const data = JSON.parse(canvas.dataset.chart);
  new Chart(canvas, {type:"doughnut",data:{labels:Object.keys(data),datasets:[{
    data:Object.values(data),backgroundColor:["#7049df","#34ba96","#ffb744"]
  }]},options:{maintainAspectRatio:false,animation:false,cutout:"70%"}});
}
