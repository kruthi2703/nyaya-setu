const API_URL = "http://127.0.0.1:5001/api/lawyers";

const form = document.getElementById("filter-form");
const resultsEl = document.getElementById("results");
const countEl = document.getElementById("count");
const resetBtn = document.getElementById("reset-btn");

// Pre-fill the filters from the page address (e.g. from the home page search)
const startParams = new URLSearchParams(window.location.search);
["specialization", "city", "experience", "max_fee", "sort"].forEach((key) => {
  const value = startParams.get(key);
  if (value && form.elements[key]) form.elements[key].value = value;
});

function makeEl(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function initials(name) {
  return name.replace("Adv.", "").trim().split(" ").slice(0, 2).map((w) => w[0]).join("");
}

function buildCard(lw) {
  const card = makeEl("article", "lawyer-card");
  card.appendChild(makeEl("div", "avatar", initials(lw.name)));

  const info = makeEl("div");
  info.appendChild(makeEl("h3", "", lw.name));
  info.appendChild(
    makeEl("p", "lawyer-meta", `${lw.specialization} · ${lw.city} · ${lw.experience} years experience`)
  );
  info.appendChild(makeEl("p", "lawyer-meta", `Languages: ${lw.languages.join(", ")}`));

  const tags = makeEl("div", "tags");
  tags.appendChild(lw.verified ? makeEl("span", "tag ok", "✓ Verified") : makeEl("span", "tag warn", "Verification pending"));
  tags.appendChild(lw.available ? makeEl("span", "tag ok", "Available") : makeEl("span", "tag off", "Currently unavailable"));
  info.appendChild(tags);
  card.appendChild(info);

  const fee = makeEl("div", "fee");
  fee.appendChild(makeEl("strong", "", `₹${lw.fee.toLocaleString("en-IN")}`));
  fee.appendChild(makeEl("span", "", "per consultation"));
  const link = makeEl("a", "btn btn-primary", "View profile");
  link.href = `lawyer-profile.html?id=${lw.id}`;
  fee.appendChild(document.createElement("br"));
  fee.appendChild(link);
  card.appendChild(fee);

  return card;
}

function render(lawyers) {
  resultsEl.replaceChildren();
  if (lawyers.length === 0) {
    countEl.textContent = "0 lawyers found";
    resultsEl.appendChild(makeEl("div", "empty", "No lawyers match these filters. Try removing a filter or searching another city."));
    return;
  }
  countEl.textContent = `${lawyers.length} lawyer${lawyers.length === 1 ? "" : "s"} found`;
  lawyers.forEach((lw) => resultsEl.appendChild(buildCard(lw)));
}

async function loadLawyers() {
  const query = new URLSearchParams(new FormData(form));
  [...query.keys()].forEach((key) => {
    if (!query.get(key)) query.delete(key);
  });

  countEl.textContent = "Loading…";
  try {
    const response = await fetch(`${API_URL}?${query.toString()}`);
    if (!response.ok) throw new Error("Server error");
    render(await response.json());
  } catch (err) {
    countEl.textContent = "";
    resultsEl.replaceChildren(
      makeEl("div", "error-box", "Could not reach the Nyaya Setu server. Please make sure the backend is running and try again.")
    );
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  loadLawyers();
});

resetBtn.addEventListener("click", () => {
  form.reset();
  loadLawyers();
});

loadLawyers();
