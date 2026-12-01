const API = "http://127.0.0.1:5001/api";
const root = document.getElementById("appt-root");
const token = Auth.getToken();
const user = Auth.getUser();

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

function buildCard(a) {
  const card = el("article", "appt-card");

  const head = el("div", "appt-head");
  const title = el("div");
  title.appendChild(el("h3", "", a.lawyer_name));
  title.appendChild(el("p", "lawyer-meta", a.specialization));
  head.appendChild(title);
  head.appendChild(el("span", statusClass(a.status), a.status));
  card.appendChild(head);

  const body = el("div", "appt-body");
  body.appendChild(el("p", "", `📅 ${prettyDate(a.date)} at ${a.slot}`));
  body.appendChild(el("p", "", `Issue: ${a.issue}`));
  body.appendChild(el("p", "appt-ref", `Reference: ${a.reference}`));
  card.appendChild(body);

  if (a.status === "Pending" || a.status === "Confirmed") {
    const actions = el("div", "appt-actions");
    const cancel = el("button", "btn btn-danger", "Cancel appointment");
    cancel.type = "button";
    cancel.addEventListener("click", async () => {
      if (!window.confirm("Cancel this appointment?")) return;
      cancel.disabled = true;
      try {
        const res = await fetch(`${API}/appointments/${a.id}/cancel`, {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          const data = await res.json();
          window.alert(data.error || "Could not cancel this appointment.");
        }
      } catch (err) {
        window.alert("Could not reach the server.");
      }
      load();
    });
    actions.appendChild(cancel);
    card.appendChild(actions);
  }
  if (a.status === "Confirmed") {
    const chat = el("div", "appt-actions");
    const chatLink = el("a", "btn btn-primary btn-sm", "Message lawyer");
    chatLink.href = `messages.html?appointment=${a.id}`;
    chat.appendChild(chatLink);
    card.appendChild(chat);
  }

  if (a.status === "Confirmed") {
    const box = el("div", "report-box");
    const toggle = el("button", "btn-link", "Report a problem with this lawyer");
    toggle.type = "button";
    box.appendChild(toggle);

    const form = el("form");
    form.hidden = true;
    form.noValidate = true;
    const message = el("div", "form-error");
    message.hidden = true;
    const wrap = el("div", "field");
    const text = el("textarea");
    text.placeholder = "Describe what went wrong (at least 20 characters)";
    text.maxLength = 1000;
    text.setAttribute("aria-label", "Describe the problem");
    wrap.appendChild(text);
    const send = el("button", "btn btn-primary btn-sm", "Submit report");
    send.type = "submit";
    const close = el("button", "btn btn-outline btn-sm", "Cancel");
    close.type = "button";
    form.appendChild(message);
    form.appendChild(wrap);
    form.appendChild(send);
    form.appendChild(close);
    box.appendChild(form);

    toggle.addEventListener("click", () => { form.hidden = !form.hidden; });
    close.addEventListener("click", () => { form.hidden = true; });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      message.hidden = true;
      send.disabled = true;
      try {
        const res = await fetch(`${API}/complaints`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
          body: JSON.stringify({ appointment_id: a.id, details: text.value }),
        });
        const data = await res.json();
        if (res.ok) {
          box.replaceChildren(el("p", "note", "Report submitted. Our admin team will review it."));
          return;
        }
        message.textContent = (data.errors && data.errors.details) || data.error || "Could not submit the report.";
      } catch (err) {
        message.textContent = "Could not reach the server.";
      }
      message.hidden = false;
      send.disabled = false;
    });

    card.appendChild(box);
  }

  return card;
}

async function load() {
  try {
    const res = await fetch(`${API}/appointments/mine`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.status === 401) return notice("Your session has expired. Please log in again.", true);
    if (!res.ok) throw new Error("Server error");
    const list = await res.json();

    if (list.length === 0) {
      const box = el("div", "empty", "You have no appointments yet. ");
      const find = el("a", "", "Find a lawyer");
      find.href = "lawyers.html";
      box.appendChild(find);
      root.replaceChildren(box);
      return;
    }
    root.replaceChildren(...list.map(buildCard));
  } catch (err) {
    root.replaceChildren(el("div", "error-box", "Could not reach the Nyaya Setu server. Please make sure the backend is running."));
  }
}

if (!token || !user) {
  notice("Please log in to see your appointments.", true);
} else if (user.role !== "client") {
  notice("This page is for client accounts.", false);
} else {
  load();
}
