const Auth = (() => {
  const TOKEN_KEY = "nyaya_token";
  const USER_KEY = "nyaya_user";

  function read(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }

  function save(token, user) {
    try {
      localStorage.setItem(TOKEN_KEY, token);
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    } catch (e) { /* storage unavailable */ }
  }

  function getToken() { return read(TOKEN_KEY); }

  function getUser() {
    try { return JSON.parse(read(USER_KEY)); } catch (e) { return null; }
  }

  function logout() {
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    } catch (e) { /* ignore */ }
    window.location.href = "index.html";
  }

  function renderNav() {
    const nav = document.querySelector(".nav");
    const user = getUser();
    if (!nav || !user) return;

    nav.querySelectorAll('a[href="login.html"], a[href="register.html"]').forEach((a) => a.remove());

    if (user.role === "client") {
      const mine = document.createElement("a");
      mine.href = "my-appointments.html";
      mine.textContent = "My Appointments";
      nav.appendChild(mine);
    }

    if (user.role === "lawyer") {
      const dash = document.createElement("a");
      dash.href = "dashboard.html";
      dash.textContent = "Dashboard";
      nav.appendChild(dash);
    }

    if (user.role === "admin") {
      const adminLink = document.createElement("a");
      adminLink.href = "admin.html";
      adminLink.textContent = "Admin Panel";
      nav.appendChild(adminLink);
    }

    const hello = document.createElement("span");
    hello.className = "nav-user";
    hello.textContent = `Hello, ${user.full_name.split(" ")[0]}`;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-outline";
    btn.textContent = "Logout";
    btn.addEventListener("click", logout);

    nav.appendChild(hello);
    nav.appendChild(btn);
  }

  document.addEventListener("DOMContentLoaded", renderNav);

  return { save, getToken, getUser, logout };
})();
