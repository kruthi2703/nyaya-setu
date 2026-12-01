const API = "http://127.0.0.1:5001/api";
const SPECS = [
  "Criminal", "Family and Divorce", "Property and Land", "Civil",
  "Corporate and Business", "Labour and Employment", "Consumer Protection", "Cybercrime and IT",
];
const root = document.getElementById("dash-root");
const token = Auth.getToken();
const user = Auth.getUser();

let profile = null;
let statusSlot = null;
let requestsBody = null;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function notice(text, withLogin) {
  const box = el("div", "notice");
  box.appendChild(el("p", "", text));
  if (withLogin) {
    const login = el("a", "btn btn-primary", "Login");
    login.href = "login.html";
    box.appendChild(login);
  }
  root.replaceChildren(box);
}

function authJson() {
  return { "Content-Type": "application/json", Authorization: `Bearer ${token}` };
}

function field(labelText, id, control, hint) {
  const wrap = el("div", "field");
  const label = el("label", "", labelText);
  label.htmlFor = id;
  control.id = id;
  control.name = id;
  wrap.appendChild(label);
  wrap.appendChild(control);
  if (hint) wrap.appendChild(el("div", "hint", hint));
  wrap.appendChild(el("div", "err"));
  return wrap;
}

function input(type) {
  const i = el("input");
  i.type = type;
  return i;
}

function renderStatus() {
  statusSlot.replaceChildren();
  if (!profile) {
    statusSlot.appendChild(el("div", "notice", "You have no public profile yet. Fill in the form below so clients can find and book you."));
    return;
  }
  const tags = el("div", "tags");
  tags.style.marginBottom = "14px";
  tags.appendChild(profile.verified ? el("span", "tag ok", "✓ Verified") : el("span", "tag warn", "Verification pending"));
  tags.appendChild(profile.available ? el("span", "tag ok", "Accepting requests") : el("span", "tag off", "Not accepting requests"));
  statusSlot.appendChild(tags);
}

function buildProfilePanel() {
  const panel = el("section", "panel");
  panel.appendChild(el("h2", "", "My professional profile"));

  statusSlot = el("div");
  panel.appendChild(statusSlot);
  renderStatus();

  const form = el("form");
  form.noValidate = true;
  const message = el("div");
  message.hidden = true;
  form.appendChild(message);

  const name = input("text");
  name.value = profile ? profile.name : (user.full_name.toLowerCase().startsWith("adv") ? user.full_name : `Adv. ${user.full_name}`);
  const spec = el("select");
  const first = el("option", "", "Choose your main practice area"); first.value = "";
  spec.appendChild(first);
  SPECS.forEach((s) => { const o = el("option", "", s); o.value = s; spec.appendChild(o); });
  if (profile) spec.value = profile.specialization;
  const city = input("text"); if (profile) city.value = profile.city;
  const experience = input("number"); experience.min = "0"; experience.max = "60";
  if (profile) experience.value = profile.experience;
  const fee = input("number"); fee.min = "0"; fee.max = "100000";
  if (profile) fee.value = profile.fee;
  const languages = input("text"); languages.placeholder = "e.g. Kannada, English, Hindi";
  if (profile) languages.value = profile.languages.join(", ");

  form.appendChild(field("Display name", "name", name));
  form.appendChild(field("Main practice area", "specialization", spec));
  form.appendChild(field("City", "city", city));
  form.appendChild(field("Years of experience", "experience", experience));
  form.appendChild(field("Consultation fee (₹)", "fee", fee));
  form.appendChild(field("Languages", "languages", languages, "Separate with commas."));

  const checkLabel = el("label", "check-row");
  const available = el("input");
  available.type = "checkbox";
  available.checked = profile ? profile.available : true;
  checkLabel.appendChild(available);
  checkLabel.appendChild(document.createTextNode("I am accepting new consultation requests"));
  form.appendChild(checkLabel);

  const submit = el("button", "btn btn-primary", profile ? "Save changes" : "Create my profile");
  submit.type = "submit";
  form.appendChild(submit);
  form.appendChild(el("p", "note", "New profiles are reviewed by an administrator before they show a Verified badge."));

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    form.querySelectorAll(".err").forEach((n) => (n.textContent = ""));
    form.querySelectorAll(".invalid").forEach((n) => n.classList.remove("invalid"));
    message.hidden = true;
    submit.disabled = true;
    submit.textContent = "Saving…";

    const payload = {
      name: name.value,
      specialization: spec.value,
      city: city.value,
      experience: experience.value,
      fee: fee.value,
      languages: languages.value,
      available: available.checked,
    };

    try {
      const res = await fetch(`${API}/lawyer/profile`, {
        method: "PUT",
        headers: authJson(),
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (res.ok) {
        profile = data;
        name.value = data.name;
        renderStatus();
        message.className = "form-ok";
        message.textContent = "Profile saved ✓";
        message.hidden = false;
        loadRequests();
      } else if (data.errors) {
        Object.entries(data.errors).forEach(([key, text]) => {
          const control = form.elements[key];
          if (control && control.classList) {
            control.classList.add("invalid");
            control.parentElement.querySelector(".err").textContent = text;
          }
        });
      } else if (res.status === 401) {
        message.className = "form-error";
        message.textContent = "Your session has expired. Please log in again.";
        message.hidden = false;
      } else {
        throw new Error("Server error");
      }
    } catch (err) {
      message.className = "form-error";
      message.textContent = "Could not save. Please make sure the backend is running.";
      message.hidden = false;
    }
    submit.disabled = false;
    submit.textContent = profile ? "Save changes" : "Create my profile";
  });

  panel.appendChild(form);
  return panel;
}

function statusClass(status) {
  if (status === "Confirmed") return "tag ok";
  if (status === "Pending") return "tag warn";
  return "tag off";
}

function prettyDate(iso) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-IN", {
    weekday: "short", day: "numeric", month: "long", year: "numeric",
  });
}

async function respond(id, action) {
  try {
    const res = await fetch(`${API}/lawyer/appointments/${id}/respond`, {
      method: "POST",
      headers: authJson(),
      body: JSON.stringify({ action }),
    });
    if (!res.ok) {
      const data = await res.json();
      window.alert(data.error || "Could not update this request.");
    }
  } catch (err) {
    window.alert("Could not reach the server.");
  }
  loadRequests();
}

function buildRequestCard(a) {
  const card = el("article", "appt-card");

  const head = el("div", "appt-head");
  const title = el("div");
  title.appendChild(el("h3", "", a.client_name));
  title.appendChild(el("p", "lawyer-meta", `📅 ${prettyDate(a.date)} at ${a.slot}`));
  head.appendChild(title);
  head.appendChild(el("span", statusClass(a.status), a.status));
  card.appendChild(head);

  const body = el("div", "appt-body");
  body.appendChild(el("p", "", `Issue: ${a.issue}`));
  body.appendChild(el("p", "appt-ref", `Reference: ${a.reference}`));
  card.appendChild(body);

  if (a.status === "Confirmed" && a.client_phone) {
    const contact = el("div", "contact-box");
    contact.appendChild(el("p", "", `📞 ${a.client_phone}`));
    contact.appendChild(el("p", "", `✉️ ${a.client_email}`));
    card.appendChild(contact);
  }

  if (a.status === "Confirmed") {
    const chat = el("div", "appt-actions");
    const chatLink = el("a", "btn btn-primary btn-sm", "Message client");
    chatLink.href = `messages.html?appointment=${a.id}`;
    chat.appendChild(chatLink);
    card.appendChild(chat);
  }

  if (a.status === "Pending") {
    const actions = el("div", "appt-actions");
    const accept = el("button", "btn btn-primary", "Accept");
    accept.type = "button";
    accept.addEventListener("click", () => { accept.disabled = true; respond(a.id, "confirm"); });
    const decline = el("button", "btn btn-danger", "Decline");
    decline.type = "button";
    decline.addEventListener("click", () => {
      if (window.confirm("Decline this request?")) { decline.disabled = true; respond(a.id, "decline"); }
    });
    actions.appendChild(accept);
    actions.appendChild(decline);
    card.appendChild(actions);
  }
  return card;
}

async function loadRequests() {
  if (!profile) {
    requestsBody.replaceChildren(el("div", "empty", "Create your profile first. Requests from clients will appear here."));
    return;
  }
  try {
    const res = await fetch(`${API}/lawyer/appointments`, { headers: { Authorization: `Bearer ${token}` } });
    if (res.status === 401) {
      requestsBody.replaceChildren(el("div", "error-box", "Your session has expired. Please log in again."));
      return;
    }
    if (!res.ok) throw new Error("Server error");
    const list = await res.json();

    if (list.length === 0) {
      requestsBody.replaceChildren(el("div", "empty", "No consultation requests yet."));
      return;
    }
    const rank = { Pending: 0, Confirmed: 1 };
    list.sort((x, y) => (rank[x.status] ?? 2) - (rank[y.status] ?? 2));
    requestsBody.replaceChildren(...list.map(buildRequestCard));
  } catch (err) {
    requestsBody.replaceChildren(el("div", "error-box", "Could not load requests. Please make sure the backend is running."));
  }
}

function buildRequestsPanel() {
  const panel = el("section", "panel");
  panel.appendChild(el("h2", "", "Consultation requests"));
  requestsBody = el("div");
  panel.appendChild(requestsBody);
  return panel;
}

async function init() {
  if (!token || !user) return notice("Please log in to open your dashboard.", true);
  if (user.role !== "lawyer") return notice("This dashboard is for lawyer accounts.", false);

  try {
    const res = await fetch(`${API}/lawyer/profile`, { headers: { Authorization: `Bearer ${token}` } });
    if (res.status === 401) return notice("Your session has expired. Please log in again.", true);
    if (!res.ok) throw new Error("Server error");
    profile = await res.json();
  } catch (err) {
    root.replaceChildren(el("div", "error-box", "Could not reach the Nyaya Setu server. Please make sure the backend is running."));
    return;
  }

  const grid = el("div", "dash-grid");
  grid.appendChild(buildProfilePanel());
  grid.appendChild(buildRequestsPanel());
  root.replaceChildren(grid);
  loadRequests();
}

init();
