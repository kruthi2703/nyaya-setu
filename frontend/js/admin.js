const API = "http://127.0.0.1:5001/api/admin";
const root = document.getElementById("admin-root");
const token = Auth.getToken();
const user = Auth.getUser();

let content = null;
let tabButtons = [];

const TABS = [
  { id: "overview", label: "Overview", load: loadOverview },
  { id: "lawyers", label: "Lawyers", load: loadLawyers },
  { id: "complaints", label: "Complaints", load: loadComplaints },
  { id: "users", label: "Users", load: loadUsers },
];

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
  });
  let data = null;
  try { data = await res.json(); } catch (e) { /* no body */ }
  if (!res.ok) {
    const err = new Error((data && data.error) || "Request failed");
    err.status = res.status;
    throw err;
  }
  return data;
}

function showError(err) {
  let text = "Could not reach the Nyaya Setu server. Please make sure the backend is running.";
  if (err.status === 401) text = "Your session has expired. Please log in again.";
  else if (err.status) text = err.message;
  content.replaceChildren(el("div", "error-box", text));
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

function prettyDate(iso) {
  if (!iso) return "-";
  return new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

function table(headers, rows) {
  const wrap = el("div", "table-wrap");
  const t = el("table");
  const thead = el("thead");
  const hr = el("tr");
  headers.forEach((h) => hr.appendChild(el("th", "", h)));
  thead.appendChild(hr);
  t.appendChild(thead);
  const tbody = el("tbody");
  rows.forEach((cells) => {
    const tr = el("tr");
    cells.forEach((cell) => {
      const td = el("td");
      if (cell instanceof Node) td.appendChild(cell);
      else td.textContent = cell;
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  wrap.appendChild(t);
  return wrap;
}

/* ---------- Overview ---------- */
async function loadOverview() {
  try {
    const s = await api("/stats");
    const items = [
      [s.users.client, "Client accounts"],
      [s.users.lawyer, "Lawyer accounts"],
      [s.lawyers.verified, "Verified lawyers"],
      [s.lawyers.pending, "Awaiting verification"],
      [s.appointments.total, "Total appointments"],
      [s.open_complaints, "Open complaints"],
    ];
    const grid = el("div", "grid-3");
    items.forEach(([value, label]) => {
      const card = el("div", "card");
      card.appendChild(el("div", "big-num", String(value)));
      card.appendChild(el("p", "", label));
      grid.appendChild(card);
    });
    const breakdown = el("p", "note", `Appointments: ${s.appointments.Pending} pending, ${s.appointments.Confirmed} confirmed, ${s.appointments.Declined} declined, ${s.appointments.Cancelled} cancelled.`);
    breakdown.style.marginTop = "16px";
    content.replaceChildren(grid, breakdown);
  } catch (err) { showError(err); }
}

/* ---------- Lawyers ---------- */
async function setVerified(lawyer, flag) {
  const question = flag
    ? `Verify ${lawyer.name}? Only do this after checking their credentials.`
    : `Remove the verified badge from ${lawyer.name}?`;
  if (!window.confirm(question)) return;
  try {
    await api(`/lawyers/${lawyer.id}/verify`, { method: "POST", body: JSON.stringify({ verified: flag }) });
  } catch (err) {
    window.alert(err.status ? err.message : "Could not reach the server.");
  }
  loadLawyers();
}

async function loadLawyers() {
  try {
    const list = await api("/lawyers");
    if (list.length === 0) {
      content.replaceChildren(el("div", "empty", "No lawyer profiles yet."));
      return;
    }
    const rows = list.map((lw) => {
      const status = el("span", lw.verified ? "tag ok" : "tag warn", lw.verified ? "✓ Verified" : "Pending");
      const btn = el("button", lw.verified ? "btn btn-danger btn-sm" : "btn btn-primary btn-sm", lw.verified ? "Revoke" : "Verify");
      btn.type = "button";
      btn.addEventListener("click", () => setVerified(lw, !lw.verified));
      return [
        lw.name,
        lw.specialization,
        lw.city,
        `${lw.experience} yrs`,
        lw.account_email || "Sample profile",
        status,
        btn,
      ];
    });
    content.replaceChildren(
      table(["Name", "Practice area", "City", "Experience", "Account", "Status", "Action"], rows)
    );
  } catch (err) { showError(err); }
}

/* ---------- Users ---------- */
async function loadUsers() {
  try {
    const list = await api("/users");
    const rows = list.map((u) => [
      u.full_name,
      u.email,
      el("span", u.role === "admin" ? "tag warn" : "tag", u.role),
      prettyDate(u.created_at),
    ]);
    content.replaceChildren(table(["Name", "Email", "Role", "Joined"], rows));
  } catch (err) { showError(err); }
}

/* ---------- Complaints ---------- */
async function closeComplaint(id, action) {
  const note = window.prompt("Add a note for the record (optional):", "");
  if (note === null) return; // cancelled
  try {
    await api(`/complaints/${id}/resolve`, { method: "POST", body: JSON.stringify({ action, note }) });
  } catch (err) {
    window.alert(err.status ? err.message : "Could not reach the server.");
  }
  loadComplaints();
}

function complaintCard(c) {
  const card = el("article", "appt-card");
  const head = el("div", "appt-head");
  const title = el("div");
  title.appendChild(el("h3", "", `Against ${c.lawyer_name}`));
  title.appendChild(el("p", "lawyer-meta", `Reported by ${c.client_name} · ${prettyDate(c.created_at)}`));
  head.appendChild(title);
  head.appendChild(el("span", c.status === "Open" ? "tag warn" : "tag off", c.status));
  card.appendChild(head);

  const body = el("div", "appt-body");
  body.appendChild(el("p", "", c.details));
  body.appendChild(el("p", "appt-ref", `Appointment: ${c.reference}`));
  card.appendChild(body);

  if (c.admin_note) card.appendChild(el("div", "admin-note", `Admin note: ${c.admin_note}`));

  if (c.status === "Open") {
    const actions = el("div", "appt-actions");
    const resolve = el("button", "btn btn-primary btn-sm", "Mark resolved");
    resolve.type = "button";
    resolve.addEventListener("click", () => closeComplaint(c.id, "resolve"));
    const dismiss = el("button", "btn btn-outline btn-sm", "Dismiss");
    dismiss.type = "button";
    dismiss.addEventListener("click", () => closeComplaint(c.id, "dismiss"));
    actions.appendChild(resolve);
    actions.appendChild(dismiss);
    card.appendChild(actions);
  }
  return card;
}

async function loadComplaints() {
  try {
    const list = await api("/complaints");
    if (list.length === 0) {
      content.replaceChildren(el("div", "empty", "No complaints have been filed."));
      return;
    }
    content.replaceChildren(...list.map(complaintCard));
  } catch (err) { showError(err); }
}

/* ---------- Tabs ---------- */
function select(tab) {
  tabButtons.forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab.id)));
  content.replaceChildren(el("p", "note", "Loading…"));
  tab.load();
}

function init() {
  if (!token || !user) return notice("Please log in to open the admin panel.", true);
  if (user.role !== "admin") return notice("This page is for administrators only.", false);

  const bar = el("div", "tabs");
  bar.setAttribute("role", "tablist");
  TABS.forEach((tab) => {
    const b = el("button", "tab", tab.label);
    b.type = "button";
    b.dataset.tab = tab.id;
    b.setAttribute("role", "tab");
    b.addEventListener("click", () => select(tab));
    tabButtons.push(b);
    bar.appendChild(b);
  });
  content = el("div");
  root.replaceChildren(bar, content);
  select(TABS[0]);
}

init();
