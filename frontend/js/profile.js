const API_BASE = "http://127.0.0.1:5001/api";
const SLOTS = ["10:00 AM", "11:00 AM", "12:00 PM", "2:00 PM", "3:00 PM", "4:00 PM", "5:00 PM"];
const root = document.getElementById("profile-root");
const lawyerId = Number(new URLSearchParams(window.location.search).get("id"));

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function initials(name) {
  return name.replace("Adv.", "").trim().split(" ").slice(0, 2).map((w) => w[0]).join("");
}

function showMessage(text, isError) {
  root.replaceChildren(el("div", isError ? "error-box" : "empty", text));
  root.firstChild.style.margin = "40px 0";
}

function statBox(value, label) {
  const box = el("div", "stat-box");
  box.appendChild(el("strong", "", value));
  box.appendChild(el("span", "", label));
  return box;
}

function detailRow(label, value) {
  const li = el("li");
  li.appendChild(el("span", "", label));
  li.appendChild(el("strong", "", value));
  return li;
}

function field(labelText, id, control) {
  const wrap = el("div", "field");
  const label = el("label", "", labelText);
  label.htmlFor = id;
  control.id = id;
  control.name = id;
  wrap.appendChild(label);
  wrap.appendChild(control);
  wrap.appendChild(el("div", "err"));
  return wrap;
}

function buildProfilePanel(lw) {
  const left = el("div");

  const top = el("section", "panel");
  const head = el("div", "profile-top");
  head.appendChild(el("div", "avatar", initials(lw.name)));
  const titles = el("div");
  titles.appendChild(el("h1", "", lw.name));
  titles.appendChild(el("p", "lawyer-meta", `${lw.specialization} · ${lw.city}`));
  const tags = el("div", "tags");
  tags.appendChild(lw.verified ? el("span", "tag ok", "✓ Verified") : el("span", "tag warn", "Verification pending"));
  tags.appendChild(lw.available ? el("span", "tag ok", "Available") : el("span", "tag off", "Currently unavailable"));
  titles.appendChild(tags);
  head.appendChild(titles);
  top.appendChild(head);

  const stats = el("div", "stat-row");
  stats.appendChild(statBox(`${lw.experience} yrs`, "Experience"));
  stats.appendChild(statBox(`₹${lw.fee.toLocaleString("en-IN")}`, "Consultation fee"));
  stats.appendChild(statBox(String(lw.languages.length), "Languages"));
  top.appendChild(stats);
  left.appendChild(top);

  const about = el("section", "panel");
  about.appendChild(el("h2", "", "Professional details"));
  const list = el("ul", "detail-list");
  list.appendChild(detailRow("Practice area", lw.specialization));
  list.appendChild(detailRow("Location", lw.city));
  list.appendChild(detailRow("Languages", lw.languages.join(", ")));
  list.appendChild(detailRow("Verification", lw.verified ? "Credentials verified by admin" : "Pending admin verification"));
  about.appendChild(list);
  about.appendChild(el("p", "note", "Profile details are sample data for this prototype."));
  left.appendChild(about);

  return left;
}

function buildBooking(lw) {
  const panel = el("aside", "panel booking");
  panel.appendChild(el("h2", "", "Book a consultation"));

  if (!lw.available) {
    panel.appendChild(el("p", "lawyer-meta", "This lawyer is currently unavailable for new consultations. Please choose another lawyer."));
    const back = el("a", "btn btn-primary", "Find another lawyer");
    back.href = `lawyers.html?specialization=${encodeURIComponent(lw.specialization)}`;
    back.style.marginTop = "14px";
    panel.appendChild(back);
    return panel;
  }

  const form = el("form");
  form.noValidate = true;
  const formError = el("div", "form-error");
  formError.hidden = true;
  form.appendChild(formError);

  const name = el("input"); name.type = "text"; name.autocomplete = "name";
  const phone = el("input"); phone.type = "tel"; phone.autocomplete = "tel"; phone.placeholder = "10-digit mobile number";
  const email = el("input"); email.type = "email"; email.autocomplete = "email";
  const date = el("input"); date.type = "date";
  date.min = new Date().toISOString().split("T")[0];
  const slot = el("select");
  const placeholder = el("option", "", "Choose a time slot"); placeholder.value = "";
  slot.appendChild(placeholder);
  SLOTS.forEach((s) => { const o = el("option", "", s); o.value = s; slot.appendChild(o); });
  const issue = el("textarea"); issue.placeholder = "Briefly describe your legal issue"; issue.maxLength = 1000;

  form.appendChild(field("Full name", "client_name", name));
  form.appendChild(field("Mobile number", "phone", phone));
  form.appendChild(field("Email", "email", email));
  form.appendChild(field("Preferred date", "date", date));
  form.appendChild(field("Preferred time", "slot", slot));
  form.appendChild(field("Your legal issue", "issue", issue));

  const submit = el("button", "btn btn-accent", "Request appointment");
  submit.type = "submit";
  form.appendChild(submit);
  form.appendChild(el("p", "note", "The lawyer will confirm your request. Do not share sensitive documents here."));

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    form.querySelectorAll(".err").forEach((n) => (n.textContent = ""));
    form.querySelectorAll(".invalid").forEach((n) => n.classList.remove("invalid"));
    formError.hidden = true;
    submit.disabled = true;
    submit.textContent = "Sending…";

    const payload = {
      lawyer_id: lw.id,
      client_name: name.value,
      phone: phone.value,
      email: email.value,
      date: date.value,
      slot: slot.value,
      issue: issue.value,
    };

    try {
      const res = await fetch(`${API_BASE}/appointments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (res.status === 201) {
        const box = el("div", "success-box");
        box.appendChild(el("h2", "", "Request sent ✓"));
        box.appendChild(el("p", "", `Your request to ${data.lawyer} for ${data.date} at ${data.slot} has been received.`));
        box.appendChild(el("div", "ref", data.reference));
        box.appendChild(el("p", "note", "Keep this reference number. The lawyer will confirm your appointment."));
        panel.replaceChildren(box);
        return;
      }

      if (data.errors) {
        Object.entries(data.errors).forEach(([key, message]) => {
          const control = form.elements[key];
          if (control) {
            control.classList.add("invalid");
            control.parentElement.querySelector(".err").textContent = message;
          } else {
            formError.textContent = message;
            formError.hidden = false;
          }
        });
      } else {
        throw new Error("Unexpected response");
      }
    } catch (err) {
      formError.textContent = "Could not reach the server. Please try again.";
      formError.hidden = false;
    }
    submit.disabled = false;
    submit.textContent = "Request appointment";
  });

  panel.appendChild(form);
  return panel;
}

async function init() {
  if (!lawyerId) return showMessage("No lawyer selected. Please go back and choose a lawyer.", false);
  try {
    const res = await fetch(`${API_BASE}/lawyers/${lawyerId}`);
    if (res.status === 404) return showMessage("This lawyer profile was not found.", false);
    if (!res.ok) throw new Error("Server error");
    const lw = await res.json();
    document.title = `${lw.name} | Nyaya Setu`;
    const layout = el("div", "profile-layout");
    layout.appendChild(buildProfilePanel(lw));
    layout.appendChild(buildBooking(lw));
    root.replaceChildren(layout);
  } catch (err) {
    showMessage("Could not reach the Nyaya Setu server. Please make sure the backend is running.", true);
  }
}

init();
