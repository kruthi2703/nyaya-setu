const API = "http://127.0.0.1:5001/api";
const root = document.getElementById("chat-root");
const token = Auth.getToken();
const user = Auth.getUser();
const apptId = Number(new URLSearchParams(window.location.search).get("appointment"));

let lastId = 0;
let polling = false;
let listEl = null;
let form = null;
let textarea = null;
let sendBtn = null;
let closedNote = null;
let errBox = null;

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

function prettyDate(iso) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
}

function formatTime(iso) {
  return new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

function authHeaders() {
  return { Authorization: `Bearer ${token}` };
}

function addMessages(list, forceScroll) {
  if (list.length === 0) return;
  const nearBottom = listEl.scrollHeight - listEl.scrollTop - listEl.clientHeight < 80;
  const empty = listEl.querySelector(".chat-empty");
  if (empty) empty.remove();

  list.forEach((m) => {
    const row = el("div", `msg ${m.mine ? "mine" : "theirs"}`);
    row.appendChild(el("p", "", m.body));
    row.appendChild(el("span", "msg-time", formatTime(m.created_at)));
    listEl.appendChild(row);
    if (m.id > lastId) lastId = m.id;
  });

  if (forceScroll || nearBottom) listEl.scrollTop = listEl.scrollHeight;
}

function setCanSend(can) {
  form.hidden = !can;
  closedNote.hidden = can;
}

async function poll() {
  if (polling) return;
  polling = true;
  try {
    const res = await fetch(`${API}/appointments/${apptId}/messages?after=${lastId}`, { headers: authHeaders() });
    if (res.ok) {
      const data = await res.json();
      addMessages(data.messages, false);
      setCanSend(data.can_send);
    }
  } catch (err) { /* try again on the next tick */ }
  polling = false;
}

function buildChat(data) {
  const panel = el("section", "panel chat-panel");

  const head = el("div", "chat-head");
  const title = el("div");
  title.appendChild(el("h2", "", `Conversation with ${data.other_name}`));
  title.appendChild(el("p", "lawyer-meta", `Appointment ${data.reference} · ${prettyDate(data.date)} at ${data.slot}`));
  head.appendChild(title);

  const back = el("a", "btn btn-outline btn-sm", "← Back");
  back.href = user.role === "lawyer" ? "dashboard.html" : "my-appointments.html";
  head.appendChild(back);
  panel.appendChild(head);

  listEl = el("div", "chat-list");
  listEl.setAttribute("role", "log");
  listEl.setAttribute("aria-label", "Messages");
  listEl.appendChild(el("p", "chat-empty", "No messages yet. Say hello and share the details of your matter."));
  panel.appendChild(listEl);

  closedNote = el("div", "notice chat-closed", "This conversation is closed because the appointment is no longer confirmed. You can still read earlier messages.");
  closedNote.hidden = true;
  panel.appendChild(closedNote);

  form = el("form", "chat-form");
  errBox = el("div", "form-error");
  errBox.hidden = true;
  textarea = el("textarea");
  textarea.maxLength = 1000;
  textarea.placeholder = "Type your message…";
  textarea.setAttribute("aria-label", "Type your message");
  sendBtn = el("button", "btn btn-primary", "Send");
  sendBtn.type = "submit";
  form.appendChild(textarea);
  form.appendChild(sendBtn);

  panel.appendChild(errBox);
  panel.appendChild(form);
  panel.appendChild(el("p", "note", "Do not share Aadhaar, bank details or other sensitive documents in this chat."));

  textarea.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const body = textarea.value.trim();
    if (!body) return;
    errBox.hidden = true;
    sendBtn.disabled = true;

    try {
      const res = await fetch(`${API}/appointments/${apptId}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({ body }),
      });
      const result = await res.json();
      if (res.ok) {
        textarea.value = "";
        await poll();
        listEl.scrollTop = listEl.scrollHeight;
      } else {
        errBox.textContent = (result.errors && result.errors.body) || result.error || "Could not send your message.";
        errBox.hidden = false;
      }
    } catch (err) {
      errBox.textContent = "Could not reach the server. Please try again.";
      errBox.hidden = false;
    }
    sendBtn.disabled = false;
    textarea.focus();
  });

  return panel;
}

async function init() {
  if (!token || !user) return notice("Please log in to read your messages.", true);
  if (user.role !== "client" && user.role !== "lawyer") return notice("Messaging is available for clients and lawyers.", false);
  if (!apptId) return notice("No conversation selected.", false);

  try {
    const res = await fetch(`${API}/appointments/${apptId}/messages`, { headers: authHeaders() });
    if (res.status === 401) return notice("Your session has expired. Please log in again.", true);
    if (res.status === 404) return notice("This conversation was not found.", false);
    if (!res.ok) throw new Error("Server error");
    const data = await res.json();

    root.replaceChildren(buildChat(data));
    addMessages(data.messages, true);
    setCanSend(data.can_send);
    setInterval(() => { if (!document.hidden) poll(); }, 5000);
  } catch (err) {
    root.replaceChildren(el("div", "error-box", "Could not reach the Nyaya Setu server. Please make sure the backend is running."));
  }
}

init();
