const API_BASE_URL = window.location.origin;

let currentUser = null;
let csrfToken = null;
let activeSection = "dashboard";

const app = document.querySelector("#app");

async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (csrfToken && ["POST", "PUT", "PATCH", "DELETE"].includes((options.method || "GET").toUpperCase())) {
    headers.set("X-CSRF-Token", csrfToken);
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json()
      : await response.text();

    if (!response.ok) {
      const message = payload && typeof payload === "object"
        ? payload.error || payload.message
        : payload;
      throw new Error(message || `Request failed (${response.status})`);
    }
    return payload;
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Cannot reach the server. Make sure Flask is running.");
    }
    throw error;
  }
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[character]);
}

function loadingMarkup(label = "Loading...") {
  return `<div class="loading-state" role="status"><span class="spinner" aria-hidden="true"></span><span>${escapeHtml(label)}</span></div>`;
}

function errorMarkup(message) {
  return `<div class="error-state" role="alert"><strong>Something went wrong</strong><p>${escapeHtml(message)}</p></div>`;
}

function sectionTitle(section) {
  return section.charAt(0).toUpperCase() + section.slice(1);
}

function loginMarkup() {
  app.innerHTML = `
    <main class="login-page">
      <section class="login-panel" aria-labelledby="login-title">
        <a class="brand" href="/" aria-label="GymFlow home">
          <span class="brand-mark" aria-hidden="true">G</span>
          <span>GYM<span class="brand-light">FLOW</span></span>
        </a>
        <div class="login-copy">
          <p class="eyebrow">SECURE GYMFLOW PORTAL</p>
          <h1 id="login-title">Welcome back.</h1>
          <p>Sign in to manage your gym operations.</p>
        </div>
        <form id="login-form" class="login-form" novalidate>
          <fieldset class="role-selector">
            <legend>Sign in as</legend>
            <div class="role-options">
              <label><input type="radio" name="role" value="admin" checked><span>Admin</span></label>
              <label><input type="radio" name="role" value="member"><span>Member</span></label>
              <label><input type="radio" name="role" value="coach"><span>Coach</span></label>
            </div>
          </fieldset>
          <label for="username">Email or username
            <input id="username" name="username" type="text" autocomplete="username" placeholder="Enter your username or email" required>
          </label>
          <label for="password">Password
            <input id="password" name="password" type="password" autocomplete="current-password" placeholder="Enter your password" required>
          </label>
          <div id="login-error" class="form-error" role="alert" hidden></div>
          <button id="login-button" class="primary-button" type="submit"><span class="button-label">Sign in</span></button>
        </form>
      </section>
      <aside class="login-visual" aria-label="GymFlow management system">
        <div class="visual-grid" aria-hidden="true"></div>
        <div class="visual-content">
          <p class="eyebrow">YOUR GYM, IN SYNC</p>
          <h2>A stronger way<br>to manage your gym.</h2>
          <p>Members, trainers, plans and operations in one workspace.</p>
        </div>
      </aside>
    </main>
  `;
  document.querySelector("#login-form").addEventListener("submit", handleLogin);
  document.querySelector("#username").focus();
}

async function handleLogin(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const username = form.elements.username.value.trim();
  const password = form.elements.password.value;
  const role = form.elements.role.value;
  const errorBox = document.querySelector("#login-error");
  const button = document.querySelector("#login-button");

  errorBox.hidden = true;
  if (!username || !password) {
    errorBox.textContent = "Enter both your email or username and password.";
    errorBox.hidden = false;
    return;
  }

  button.disabled = true;
  button.innerHTML = '<span class="spinner dark-spinner" aria-hidden="true"></span><span>Signing in...</span>';
  try {
    const result = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, role }),
    });
    csrfToken = result.csrf_token;
    await checkSession();
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.hidden = false;
  } finally {
    button.disabled = false;
    button.innerHTML = '<span class="button-label">Sign in</span>';
  }
}

async function checkSession() {
  try {
    currentUser = await apiRequest("/api/auth/me");
    csrfToken = currentUser.csrf_token || csrfToken;
    if (currentUser.role === "member") {
      await renderMemberPortal();
    } else if (currentUser.role === "coach") {
      await renderCoachPortal();
    } else if (currentUser.role === "admin") {
      renderAdminPortal();
    } else {
      loginMarkup();
    }
  } catch (error) {
    currentUser = null;
    csrfToken = null;
    loginMarkup();
  }
}

async function logout() {
  try {
    await apiRequest("/api/auth/logout", { method: "POST" });
  } catch (error) {
    console.error(error);
  } finally {
    currentUser = null;
    csrfToken = null;
    activeSection = "dashboard";
    loginMarkup();
  }
}

function roleShellMarkup(roleLabel, navItems, contentId) {
  return `
    <div class="app-shell">
      <aside id="sidebar" class="sidebar">
        <a class="brand sidebar-brand" href="#"><span class="brand-mark" aria-hidden="true">G</span><span>GYM<span class="brand-light">FLOW</span></span></a>
        <nav class="sidebar-nav" aria-label="Portal navigation">${navItems}</nav>
        <div class="sidebar-footer">
          <div class="admin-avatar" aria-hidden="true">${escapeHtml((currentUser.username || "U").charAt(0).toUpperCase())}</div>
          <div class="admin-meta"><strong>${escapeHtml(currentUser.username || roleLabel)}</strong><span>${roleLabel}</span></div>
          <button class="icon-button logout-button" type="button" title="Logout" aria-label="Logout">&#8594;</button>
        </div>
      </aside>
      <div class="main-column">
        <header class="app-header">
          <button class="menu-button role-menu-button" type="button" aria-label="Open navigation" aria-expanded="false">&#9776;</button>
          <div><p class="header-label">${roleLabel.toUpperCase()} PORTAL</p><h1>${roleLabel} dashboard</h1></div>
        </header>
        <div id="${contentId}" class="page-content">${loadingMarkup("Loading your portal...")}</div>
      </div>
    </div>
  `;
}

function bindLogoutAndMenu() {
  document.querySelector(".logout-button")?.addEventListener("click", logout);
  document.querySelector(".role-menu-button")?.addEventListener("click", toggleMobileMenu);
  document.querySelector("#logout-button")?.addEventListener("click", logout);
  document.querySelector("#menu-button")?.addEventListener("click", toggleMobileMenu);
}

function toggleMobileMenu() {
  const sidebar = document.querySelector("#sidebar");
  const button = document.querySelector(".role-menu-button") || document.querySelector("#menu-button");
  const open = sidebar?.classList.toggle("open");
  button?.setAttribute("aria-expanded", String(open));
}

async function renderMemberPortal() {
  const navItems = `
    <a class="nav-link active" href="#"><span class="nav-icon">01</span><span>Overview</span></a>
    <a class="nav-link" href="#"><span class="nav-icon">02</span><span>Membership</span></a>
    <a class="nav-link" href="#"><span class="nav-icon">03</span><span>Payments</span></a>
    <a class="nav-link" href="#"><span class="nav-icon">04</span><span>Attendance</span></a>
    <a class="nav-link" href="#"><span class="nav-icon">05</span><span>Workouts</span></a>
  `;
  app.innerHTML = roleShellMarkup("Member", navItems, "member-content");
  bindLogoutAndMenu();
  await loadMemberDashboard();
}

async function loadMemberDashboard() {
  const content = document.querySelector("#member-content");
  try {
    const [profile, membership, payments, attendance, workouts] = await Promise.all([
      apiRequest("/api/members/me/profile"),
      apiRequest("/api/members/me/membership"),
      apiRequest("/api/members/me/payments"),
      apiRequest("/api/members/me/attendance"),
      apiRequest("/api/members/me/workouts"),
    ]);
    const activeVisit = attendance.find((record) => !record.check_out);
    const today = new Date().toISOString().slice(0, 10);
    const todayVisit = attendance.find((record) => record.check_in && record.check_in.startsWith(today));
    const pendingPayments = payments.filter((payment) => ["pending", "failed"].includes(payment.payment_status));

    content.innerHTML = `
      <section>
        <div class="section-toolbar">
          <div><p class="eyebrow">PERSONAL OVERVIEW</p><h2>Hello, ${escapeHtml(profile.first_name)}</h2></div>
          <div class="attendance-actions">
            <button id="member-check-in" class="primary-button compact-button" type="button" ${activeVisit ? "disabled" : ""}>Check In</button>
            <button id="member-check-out" class="secondary-button compact-button" type="button" ${activeVisit ? "" : "disabled"}>Check Out</button>
          </div>
        </div>
        <div class="stats-grid">
          <article class="stat-card"><span class="stat-label">Current status</span><strong class="stat-value small-stat">${activeVisit ? "Checked In" : "Checked Out"}</strong><span class="stat-caption">${todayVisit ? `Today: ${escapeHtml(todayVisit.check_in.slice(11, 16))}` : "No visit recorded today"}</span></article>
          <article class="stat-card"><span class="stat-label">Membership</span><strong class="stat-value small-stat">${escapeHtml(membership.plan_name || "None")}</strong><span class="stat-caption">${membership.end_date ? `Expires ${escapeHtml(membership.end_date)}` : "No active plan"}</span></article>
          <article class="stat-card"><span class="stat-label">Workouts</span><strong class="stat-value">${workouts.length}</strong><span class="stat-caption">${pendingPayments.length} payment records need attention</span></article>
        </div>
        <div class="portal-grid">
          <article class="data-panel"><h3>Recent attendance</h3>${attendance.length ? `<div class="simple-list">${attendance.slice(0, 6).map((record) => `<div><span>${escapeHtml(record.check_in.replace("T", " ").slice(0, 16))}</span><strong>${record.check_out ? "Checked out" : "Active"}</strong></div>`).join("")}</div>` : '<p class="muted-copy">No attendance records yet.</p>'}</article>
          <article class="data-panel"><h3>Your workouts</h3>${workouts.length ? `<div class="simple-list">${workouts.slice(0, 5).map((workout) => `<div><span>${escapeHtml(workout.title)}</span><strong>${workout.exercises?.length || 0} exercises</strong></div>`).join("")}</div>` : '<p class="muted-copy">No workout plans assigned yet.</p>'}</article>
        </div>
      </section>
    `;
    document.querySelector("#member-check-in").addEventListener("click", () => memberAttendanceAction("check-in"));
    document.querySelector("#member-check-out").addEventListener("click", () => memberAttendanceAction("check-out"));
  } catch (error) {
    content.innerHTML = errorMarkup(error.message);
  }
}

async function memberAttendanceAction(action) {
  try {
    await apiRequest(`/api/attendance/me/${action}`, { method: "POST" });
    await loadMemberDashboard();
  } catch (error) {
    document.querySelector("#member-content")?.insertAdjacentHTML("afterbegin", errorMarkup(error.message));
  }
}

async function renderCoachPortal() {
  const navItems = `
    <a class="nav-link active" href="#"><span class="nav-icon">01</span><span>Overview</span></a>
    <a class="nav-link" href="#"><span class="nav-icon">02</span><span>Assigned members</span></a>
    <a class="nav-link" href="#"><span class="nav-icon">03</span><span>Workouts</span></a>
  `;
  app.innerHTML = roleShellMarkup("Coach", navItems, "coach-content");
  bindLogoutAndMenu();
  const content = document.querySelector("#coach-content");
  try {
    const [profile, members, workouts] = await Promise.all([
      apiRequest("/api/trainers/me/profile"),
      apiRequest("/api/trainers/me/members"),
      apiRequest("/api/workouts/me/plans"),
    ]);
    content.innerHTML = `
      <div class="section-toolbar"><div><p class="eyebrow">COACH OVERVIEW</p><h2>Hello, ${escapeHtml(profile.first_name)}</h2></div></div>
      <div class="stats-grid">
        <article class="stat-card"><span class="stat-label">Assigned members</span><strong class="stat-value">${members.length}</strong><span class="stat-caption">Current assignments</span></article>
        <article class="stat-card"><span class="stat-label">Workout plans</span><strong class="stat-value">${workouts.length}</strong><span class="stat-caption">Created plans</span></article>
        <article class="stat-card"><span class="stat-label">Specialization</span><strong class="stat-value small-stat">${escapeHtml(profile.specialization)}</strong><span class="stat-caption">Coach profile</span></article>
      </div>
      <article class="data-panel coach-members-panel"><h3>Assigned members</h3>${members.length ? `<div class="simple-list">${members.map((member) => `<div><span>${escapeHtml(member.first_name)} ${escapeHtml(member.last_name)}</span><strong>${escapeHtml(member.membership_status)}</strong></div>`).join("")}</div>` : '<p class="muted-copy">No members are assigned yet.</p>'}</article>
    `;
  } catch (error) {
    content.innerHTML = errorMarkup(error.message);
  }
}

function navigationMarkup() {
  const items = [
    ["dashboard", "Dashboard", "⌂"], ["members", "Members", "01"], ["trainers", "Trainers", "02"],
    ["memberships", "Memberships", "03"], ["payments", "Payments", "04"],
    ["attendance", "Attendance", "05"], ["workouts", "Workouts", "06"],
  ];
  return items.map(([section, label, icon]) =>
    `<a class="nav-link ${activeSection === section ? "active" : ""}" href="#" data-section="${section}"><span class="nav-icon">${icon}</span><span>${label}</span></a>`
  ).join("");
}

function renderAdminPortal() {
  app.innerHTML = `
    <div class="app-shell">
      <aside id="sidebar" class="sidebar">
        <a class="brand sidebar-brand" href="#" data-section="dashboard"><span class="brand-mark" aria-hidden="true">G</span><span>GYM<span class="brand-light">FLOW</span></span></a>
        <nav class="sidebar-nav" aria-label="Main navigation">${navigationMarkup()}</nav>
        <div class="sidebar-footer">
          <div class="admin-avatar" aria-hidden="true">${escapeHtml((currentUser.username || "A").charAt(0).toUpperCase())}</div>
          <div class="admin-meta"><strong>${escapeHtml(currentUser.username || "Admin")}</strong><span>Administrator</span></div>
          <button id="logout-button" class="icon-button" type="button" title="Logout" aria-label="Logout">&#8594;</button>
        </div>
      </aside>
      <div class="main-column">
        <header class="app-header">
          <button id="menu-button" class="menu-button" type="button" aria-label="Open navigation" aria-expanded="false">&#9776;</button>
          <div><p class="header-label">GYMFLOW CONTROL CENTER</p><h1 id="page-heading">${sectionTitle(activeSection)}</h1></div>
        </header>
        <div id="page-content" class="page-content"></div>
      </div>
    </div>
  `;
  document.querySelectorAll("[data-section]").forEach((link) =>
    link.addEventListener("click", (event) => {
      event.preventDefault();
      navigateTo(link.dataset.section);
    })
  );
  bindLogoutAndMenu();
  navigateTo(activeSection);
}

function navigateTo(section) {
  const validSections = ["dashboard", "members", "trainers", "memberships", "payments", "attendance", "workouts"];
  activeSection = validSections.includes(section) ? section : "dashboard";

  document.querySelector("#page-heading").textContent = sectionTitle(activeSection);
  document.querySelectorAll(".nav-link").forEach((link) =>
    link.classList.toggle("active", link.dataset.section === activeSection)
  );

  const sidebar = document.querySelector("#sidebar");
  sidebar?.classList.remove("open");
  if (activeSection === "dashboard") {
    loadAdminDashboard();
  } else {
    loadAdminSection(activeSection);
  }
}

async function loadAdminDashboard() {
  const content = document.querySelector("#page-content");
  content.innerHTML = `
    <section class="dashboard">
      <div class="section-toolbar"><div><p class="eyebrow">OVERVIEW</p><h2>Gym at a glance</h2></div><button id="refresh-dashboard" class="secondary-button" type="button">Refresh</button></div>
      <div id="dashboard-error"></div>
      <div id="dashboard-stats" class="stats-grid">${loadingMarkup("Loading dashboard data...")}</div>
    </section>
  `;
  await renderAdminDashboard();
  document.querySelector("#refresh-dashboard")?.addEventListener("click", renderAdminDashboard);
}

async function renderAdminDashboard() {
  const statsContainer = document.querySelector("#dashboard-stats");
  const errorContainer = document.querySelector("#dashboard-error");
  if (!statsContainer) return;

  errorContainer.innerHTML = "";
  statsContainer.innerHTML = loadingMarkup("Loading dashboard data...");
  const endpoints = [
    ["Members", "/api/members"],
    ["Trainers", "/api/trainers"],
    ["Memberships", "/api/memberships"],
    ["Payments", "/api/payments"],
    ["Attendance", "/api/attendance"],
    ["Workouts", "/api/workouts"],
  ];
  try {
    const results = await Promise.all(endpoints.map(([, path]) => apiRequest(path)));
    statsContainer.innerHTML = results.map((rows, index) => `
      <article class="stat-card">
        <span class="stat-label">${escapeHtml(endpoints[index][0])}</span>
        <strong class="stat-value">${Array.isArray(rows) ? rows.length : 0}</strong>
        <span class="stat-caption">Total records</span>
      </article>
    `).join("");
  } catch (error) {
    statsContainer.innerHTML = "";
    errorContainer.innerHTML = errorMarkup(error.message);
  }
}

async function loadAdminSection(section) {
  const content = document.querySelector("#page-content");
  content.innerHTML = `
    <div class="section-toolbar"><div><p class="eyebrow">${section.toUpperCase()}</p><h2>${sectionTitle(section)} management</h2></div><button id="refresh-section" class="secondary-button" type="button">Refresh</button></div>
    <div id="section-state">${loadingMarkup(`Loading ${section}...`)}</div>
  `;
  await renderAdminTable(section);
  document.querySelector("#refresh-section")?.addEventListener("click", () => renderAdminTable(section));
}

async function renderAdminTable(section) {
  const state = document.querySelector("#section-state");
  if (!state) return;
  state.innerHTML = loadingMarkup(`Loading ${section}...`);
  const endpointMap = {
    members: "/api/members",
    trainers: "/api/trainers",
    memberships: "/api/memberships",
    payments: "/api/payments",
    attendance: "/api/attendance",
    workouts: "/api/workouts",
  };

  try {
    const rows = await apiRequest(endpointMap[section]);
    if (!Array.isArray(rows) || rows.length === 0) {
      state.innerHTML = `<div class="surface-placeholder"><strong>No ${section} records found</strong><p>The database returned an empty result.</p></div>`;
      return;
    }

    const fieldsMap = {
      members: ["member_id", "first_name", "last_name", "email", "phone", "status"],
      trainers: ["trainer_id", "first_name", "last_name", "email", "specialization", "status"],
      memberships: ["membership_id", "first_name", "last_name", "plan_name", "start_date", "end_date", "status"],
      payments: ["payment_id", "first_name", "last_name", "amount", "payment_method", "payment_status", "payment_date"],
      attendance: ["attendance_id", "first_name", "last_name", "check_in", "check_out"],
      workouts: ["workout_id", "first_name", "last_name", "title", "trainer_id", "created_at"],
    };
    const fields = fieldsMap[section].filter((field) => Object.prototype.hasOwnProperty.call(rows[0], field));
    state.innerHTML = `
      <div class="table-wrap"><table>
        <thead><tr>${fields.map((field) => `<th>${escapeHtml(field.replaceAll("_", " "))}</th>`).join("")}</tr></thead>
        <tbody>${rows.map((row) => `<tr>${fields.map((field) => `<td>${escapeHtml(row[field] ?? "—")}</td>`).join("")}</tr>`).join("")}</tbody>
      </table></div>
    `;
  } catch (error) {
    state.innerHTML = errorMarkup(error.message);
  }
}

checkSession();
