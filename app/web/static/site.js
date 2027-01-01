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
    edit.closest("div").querySelectorAll("input").forEach(input => input.disabled = edit.disabled);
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

const invite = one("#invite");
if (invite) {
  const link = invite.elements.url;
  function validate() {
    const value = link.value.trim();
    const meet = /^https:\/\/meet\.google\.com\/[a-z]{3}-[a-z]{4}-[a-z]{3}$/.test(value);
    const zoom = /^https:\/\/(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)?zoom\.(?:us|com)\/j\/[0-9]{9,11}(?:\?pwd=(?:[A-Za-z0-9._~+=-]|%[0-9a-fA-F]{2})+)?$/.test(value);
    const error = value && !meet && !zoom ? "Enter a valid Google Meet or Zoom link." : "";
    link.setCustomValidity(error);
    one("#platform").textContent = error || (meet ? "Google Meet" : zoom ? "Zoom" : "Use a synthetic link only.");
    one("#platform").classList.toggle("danger", !!error);
  }
  link.oninput = validate;
  document.querySelectorAll("[data-example]").forEach(button => {
    button.onclick = () => { link.value = button.dataset.example; validate(); };
  });
}
document.addEventListener("submit", event => {
  const target = event.target;
  if (target.dataset.confirm && !confirm(target.dataset.confirm)) {
    event.preventDefault();
  } else if (target.matches("[data-once], #invite")) {
    const button = event.submitter || target.querySelector("button.primary");
    button.disabled = true;
    button.textContent = "Working…";
  }
});
window.addEventListener("pageshow", event => {
  if (event.persisted && (invite || one("#room"))) location.reload();
});

const room = one("#room");
if (room) {
  let busy = false, polling = false, timer;
  const snapshot = () => one("#snapshot");
  function tick() {
    const duration = one("[data-seconds]");
    if (duration) {
      const n = Number(duration.dataset.seconds);
      duration.textContent = Math.floor(n/60) + ":" + String(n%60).padStart(2,"0");
      duration.dataset.seconds = n + Number(duration.dataset.flow);
    }
    const left = one("[data-remaining]");
    if (left) {
      const n = Number(left.dataset.remaining);
      left.textContent = n ? n + "s" : "Waiting for confirmation";
      left.dataset.remaining = Math.max(0,n-1);
    }
  }
  function schedule() {
    clearTimeout(timer);
    if (snapshot().dataset.active === "1") timer = setTimeout(refresh, Number(room.dataset.poll)*1000);
  }
  function refresh() {
    if (busy || polling || document.hidden) return schedule();
    polling = true;
    htmx.trigger(room,"refreshRoom");
  }
  room.addEventListener("htmx:beforeSwap", event => {
    const incoming = new DOMParser().parseFromString(event.detail.xhr.responseText,"text/html").querySelector("#snapshot");
    if (!incoming || busy) event.detail.shouldSwap = false;
    else if (incoming.dataset.version === snapshot().dataset.version) {
      event.detail.shouldSwap = false;
      for (const key of ["seconds","remaining"]) {
        const selector = "[data-" + key + "]";
        if (one(selector) && incoming.querySelector(selector))
          one(selector).dataset[key] = incoming.querySelector(selector).dataset[key];
      }
    }
  });
  room.addEventListener("htmx:afterRequest", event => {
    polling = false;
    if (!busy && event.detail.successful) room.querySelectorAll("button").forEach(b => b.disabled = false);
    one("#connection").textContent = busy || event.detail.successful ? "" : "Update unavailable. Reconnecting…";
    schedule();
  });
  room.addEventListener("htmx:afterSwap", () => { tick(); schedule(); });
  room.addEventListener("submit", async event => {
    const form = event.target;
    if (!form.matches(".choices")) return;
    event.preventDefault();
    if (busy) return;
    const choice = event.submitter.value;
    if (choice === "denied" && form.querySelector('[value="withdrawn"]') && !confirm("Deny permission and remove this participant’s buffered speech?")) return;
    if (choice === "withdrawn" && !confirm("Withdraw permission and remove this participant’s buffered speech?")) return;
    const data = new FormData(form);
    data.set("choice",choice);
    busy = true;
    if (polling) htmx.trigger(room, "htmx:abort");
    room.querySelectorAll("button").forEach(b => b.disabled = true);
    const result = one("#result");
    result.textContent = "Recording decision…";
    try {
      const response = await fetch(form.action,{method:"POST",body:data,headers:{"HX-Request":"true"},signal:AbortSignal.timeout(10000)});
      if (response.status === 401 || response.redirected) return location.assign("/login");
      const messages = {
        applied:"Decision recorded.", unchanged:"This decision already applies.",
        ineffective:"Grant not applied. Wait a moment and retry. Earlier speech stays excluded.",
        stale:"This join or session changed. Check the updated roster.",
        invalid_participant:"Participant unavailable. Check the roster.",
        unauthorised:"This meeting requires the owning host."
      };
      result.textContent = messages[response.headers.get("X-Consent-Result")] || "Session or request invalid. Reload before retrying.";
    } catch {
      result.textContent = "Decision unconfirmed. Check the updated roster before retrying.";
    } finally {
      busy = false;
      refresh();
    }
  });
  tick();
  setInterval(tick,1000);
  schedule();
}
