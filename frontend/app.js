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
    const [profile, membership, payments, attendance, workouts, progress] = await Promise.all([
      apiRequest("/api/members/me/profile"),
      apiRequest("/api/members/me/membership"),
      apiRequest("/api/members/me/payments"),
      apiRequest("/api/members/me/attendance"),
      apiRequest("/api/members/me/workouts"),
      apiRequest("/api/workouts/me/progress"),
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
          <article class="stat-card"><span class="stat-label">Assigned Coach</span><strong class="stat-value small-stat">${membership.coach_first_name ? `${escapeHtml(membership.coach_first_name)} ${escapeHtml(membership.coach_last_name)}` : "Not assigned"}</strong><span class="stat-caption">${membership.trainer_id ? `Coach ID ${membership.trainer_id}` : "Ask an administrator"}</span></article>
          <article class="stat-card"><span class="stat-label">Progress Entries</span><strong class="stat-value">${progress.length}</strong><span class="stat-caption">Recorded workout activities</span></article>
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
      <div class="section-toolbar"><div><p class="eyebrow">COACH OVERVIEW</p><h2>Hello, ${escapeHtml(profile.first_name)}</h2></div><button id="coach-create-workout" class="primary-button compact-button" type="button">Create Workout</button></div>
      <div class="stats-grid">
        <article class="stat-card"><span class="stat-label">Assigned members</span><strong class="stat-value">${members.length}</strong><span class="stat-caption">Current assignments</span></article>
        <article class="stat-card"><span class="stat-label">Workout plans</span><strong class="stat-value">${workouts.length}</strong><span class="stat-caption">Created plans</span></article>
        <article class="stat-card"><span class="stat-label">Specialization</span><strong class="stat-value small-stat">${escapeHtml(profile.specialization)}</strong><span class="stat-caption">Coach profile</span></article>
      </div>
      <article class="data-panel coach-members-panel"><h3>Assigned members</h3>${members.length ? `<div class="simple-list">${members.map((member) => `<div><span>${escapeHtml(member.first_name)} ${escapeHtml(member.last_name)}</span><strong>${escapeHtml(member.membership_status)}</strong></div>`).join("")}</div>` : '<p class="muted-copy">No members are assigned yet.</p>'}</article>
      <article class="data-panel coach-members-panel">
        <h3>Find assigned member</h3>
        <input id="coach-member-search" class="table-search" type="search" placeholder="Search name or email">
        <div id="coach-member-results" class="simple-list"></div>
      </article>
      <article id="coach-member-detail" class="data-panel coach-members-panel" hidden></article>
    `;
    document.querySelector("#coach-create-workout")?.addEventListener("click", () => openCoachWorkoutDialog(members));
    const search = document.querySelector("#coach-member-search");
    const results = document.querySelector("#coach-member-results");
    const renderResults = (query = "") => {
      const normalized = query.trim().toLowerCase();
      const filtered = members.filter((member) =>
        `${member.first_name} ${member.last_name} ${member.email}`.toLowerCase().includes(normalized)
      );
      results.innerHTML = filtered.length ? filtered.map((member) => `
        <button class="list-link" type="button" data-member-id="${member.member_id}">
          <span>${escapeHtml(member.first_name)} ${escapeHtml(member.last_name)}</span>
          <strong>${escapeHtml(member.membership_status)}</strong>
        </button>
      `).join("") : '<p class="muted-copy">No assigned members match.</p>';
      results.querySelectorAll("[data-member-id]").forEach((button) => {
        button.addEventListener("click", () => loadCoachMemberDetail(button.dataset.memberId));
      });
    };
    search.addEventListener("input", () => renderResults(search.value));
    renderResults();
  } catch (error) {
    content.innerHTML = errorMarkup(error.message);
  }
}

function openCoachWorkoutDialog(members) {
  if (!members.length) {
    openModal("Create workout", '<div class="form-error">No assigned members are available.</div>', "Close", async () => {});
    return;
  }
  openModal("Create workout", `
    <div class="form-grid">
      <label class="form-span">Assigned member
        <select name="member_id" required>
          ${members.map((member) => `<option value="${member.member_id}">${escapeHtml(member.first_name)} ${escapeHtml(member.last_name)}</option>`).join("")}
        </select>
      </label>
      <label class="form-span">Title<input name="title" required placeholder="Workout title"></label>
      <label class="form-span">Description<textarea name="description" rows="4" placeholder="Workout description"></textarea></label>
    </div>
  `, "Create workout", async (formData) => {
    const payload = Object.fromEntries(formData.entries());
    await apiRequest("/api/workouts/me/plans", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    await renderCoachPortal();
  });
}

async function loadCoachMemberDetail(memberId) {
  const detail = document.querySelector("#coach-member-detail");
  detail.hidden = false;
  detail.innerHTML = loadingMarkup("Loading member profile...");
  try {
    const [profile, attendance, workouts, progress] = await Promise.all([
      apiRequest(`/api/trainers/me/members/${memberId}`),
      apiRequest(`/api/trainers/me/members/${memberId}/attendance`),
      apiRequest("/api/workouts/me/plans"),
      apiRequest(`/api/workouts/me/members/${memberId}/progress`),
    ]);
    const memberWorkouts = workouts.filter((workout) => workout.member_id === Number(memberId));
    detail.innerHTML = `
      <h3>${escapeHtml(profile.first_name)} ${escapeHtml(profile.last_name)}</h3>
      <p class="muted-copy">${escapeHtml(profile.email)} · ${escapeHtml(profile.phone)}</p>
      <div class="stats-grid compact-stats">
        <article class="stat-card"><span class="stat-label">Membership</span><strong class="stat-value small-stat">${escapeHtml(profile.plan_name || "None")}</strong><span class="stat-caption">${escapeHtml(profile.membership_status || "No membership")}</span></article>
        <article class="stat-card"><span class="stat-label">Attendance</span><strong class="stat-value">${attendance.length}</strong><span class="stat-caption">Recorded visits</span></article>
        <article class="stat-card"><span class="stat-label">Workout plans</span><strong class="stat-value">${memberWorkouts.length}</strong><span class="stat-caption">Progress entries: ${progress.length}</span></article>
      </div>
    `;
  } catch (error) {
    detail.innerHTML = errorMarkup(error.message);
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
  try {
    const dashboard = await apiRequest("/api/admin/dashboard");
    const stats = [
      ["Members", dashboard.stats.total_members],
      ["Active Members", dashboard.stats.active_members],
      ["Coaches", dashboard.stats.total_coaches],
      ["Active Coaches", dashboard.stats.active_coaches],
      ["Memberships", dashboard.stats.total_memberships],
      ["Active Memberships", dashboard.stats.active_memberships],
    ];
    statsContainer.innerHTML = stats.map(([label, value]) => `
      <article class="stat-card">
        <span class="stat-label">${escapeHtml(label)}</span>
        <strong class="stat-value">${value}</strong>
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
    <div class="section-toolbar">
      <div><p class="eyebrow">${section.toUpperCase()}</p><h2>${sectionTitle(section)} management</h2></div>
      <div class="toolbar-actions">
        ${["members", "trainers", "memberships"].includes(section) ? `<button id="add-section-record" class="primary-button compact-button" type="button">${section === "members" ? "Add Member" : section === "trainers" ? "Add Coach" : "Add Membership"}</button>` : ""}
        <button id="refresh-section" class="secondary-button" type="button">Refresh</button>
      </div>
    </div>
    <div class="table-controls"><input id="table-search" class="table-search" type="search" placeholder="Search ${section}"></div>
    <div id="section-state">${loadingMarkup(`Loading ${section}...`)}</div>
  `;
  await renderAdminTable(section);
  document.querySelector("#refresh-section")?.addEventListener("click", () => renderAdminTable(section));
  document.querySelector("#table-search")?.addEventListener("input", (event) => renderAdminTable(section, event.target.value));
  document.querySelector("#add-section-record")?.addEventListener("click", () => {
    if (section === "members") openMemberDialog();
    if (section === "trainers") openTrainerDialog();
    if (section === "memberships") openMembershipDialog();
  });
}

async function renderAdminTable(section, searchQuery = "") {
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
      members: ["member_id", "first_name", "last_name", "email", "phone", "status", "coach_first_name", "coach_last_name"],
      trainers: ["trainer_id", "first_name", "last_name", "email", "specialization", "status", "assigned_members"],
      memberships: ["membership_id", "first_name", "last_name", "plan_name", "start_date", "end_date", "status", "coach_first_name", "coach_last_name"],
      payments: ["payment_id", "first_name", "last_name", "amount", "payment_method", "payment_status", "payment_date"],
      attendance: ["attendance_id", "first_name", "last_name", "check_in", "check_out"],
      workouts: ["workout_id", "first_name", "last_name", "title", "trainer_id", "created_at"],
    };
    const fields = fieldsMap[section].filter((field) => Object.prototype.hasOwnProperty.call(rows[0], field));
    const normalized = searchQuery.trim().toLowerCase();
    const filtered = normalized
      ? rows.filter((row) => Object.values(row).some((value) => String(value ?? "").toLowerCase().includes(normalized)))
      : rows;
    if (filtered.length === 0) {
      state.innerHTML = `<div class="surface-placeholder"><strong>No matching ${section} found</strong><p>Try another search.</p></div>`;
      return;
    }
    state.innerHTML = `
      <div class="table-wrap"><table>
        <thead><tr>${fields.map((field) => `<th>${escapeHtml(field.replaceAll("_", " "))}</th>`).join("")}<th>Actions</th></tr></thead>
        <tbody>${filtered.map((row) => `<tr>${fields.map((field) => `<td>${escapeHtml(row[field] ?? "—")}</td>`).join("")}<td>${tableActions(section, row)}</td></tr>`).join("")}</tbody>
      </table></div>
    `;
    state.querySelectorAll("[data-action]").forEach((button) => {
      button.addEventListener("click", async () => {
        const action = button.dataset.action;
        const id = button.dataset.id;
        if (action === "edit-member") openMemberDialog(Number(id));
        if (action === "status-member") {
          await apiRequest(`/api/members/${id}`, {
            method: "PATCH",
            body: JSON.stringify({ status: button.dataset.status }),
          });
          await renderAdminTable(section, searchQuery);
        }
        if (action === "edit-trainer") openTrainerDialog(Number(id));
        if (action === "status-trainer") {
          await apiRequest(`/api/trainers/${id}`, {
            method: "PATCH",
            body: JSON.stringify({ status: button.dataset.status }),
          });
          await renderAdminTable(section, searchQuery);
        }
        if (action === "assign-coach") openMembershipDialog(Number(id));
      });
    });
  } catch (error) {
    state.innerHTML = errorMarkup(error.message);
  }
}

function tableActions(section, row) {
  if (section === "members") {
    const nextStatus = row.status === "active" ? "inactive" : "active";
    return `
      <button class="table-action" type="button" data-action="edit-member" data-id="${row.member_id}">Edit</button>
      <button class="table-action" type="button" data-action="status-member" data-id="${row.member_id}" data-status="${nextStatus}">${nextStatus === "active" ? "Activate" : "Deactivate"}</button>
    `;
  }
  if (section === "trainers") {
    const nextStatus = row.status === "active" ? "inactive" : "active";
    return `
      <button class="table-action" type="button" data-action="edit-trainer" data-id="${row.trainer_id}">Edit</button>
      <button class="table-action" type="button" data-action="status-trainer" data-id="${row.trainer_id}" data-status="${nextStatus}">${nextStatus === "active" ? "Activate" : "Deactivate"}</button>
    `;
  }
  if (section === "memberships") {
    return `<button class="table-action" type="button" data-action="assign-coach" data-id="${row.membership_id}">Coach</button>`;
  }
  return "";
}

function openModal(title, bodyHtml, submitLabel, onSubmit) {
  const existing = document.querySelector(".modal-backdrop");
  existing?.remove();
  const backdrop = document.createElement("div");
  backdrop.className = "modal-backdrop";
  backdrop.innerHTML = `
    <section class="modal-card" role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div class="modal-header"><h2 id="modal-title">${escapeHtml(title)}</h2><button class="modal-close" type="button" aria-label="Close">&times;</button></div>
      <form id="management-modal-form">${bodyHtml}<div id="modal-error" class="form-error" role="alert" hidden></div><div class="modal-actions"><button class="secondary-button modal-cancel" type="button">Cancel</button><button class="primary-button compact-button" type="submit">${escapeHtml(submitLabel)}</button></div></form>
    </section>
  `;
  app.appendChild(backdrop);
  const close = () => backdrop.remove();
  backdrop.querySelector(".modal-close").addEventListener("click", close);
  backdrop.querySelector(".modal-cancel").addEventListener("click", close);
  backdrop.addEventListener("click", (event) => {
    if (event.target === backdrop) close();
  });
  backdrop.querySelector("#management-modal-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = backdrop.querySelector("#modal-error");
    errorBox.hidden = true;
    try {
      await onSubmit(new FormData(event.currentTarget), backdrop);
      close();
      const active = document.querySelector(".nav-link.active")?.dataset.section;
      if (active) await renderAdminTable(active);
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.hidden = false;
    }
  });
}

async function openMemberDialog(memberId = null) {
  let member = {};
  if (memberId) {
    member = await apiRequest(`/api/members/${memberId}`);
  }
  openModal(memberId ? "Edit member" : "Add member", `
    <div class="form-grid">
      <label>First name<input name="first_name" required value="${escapeHtml(member.first_name || "")}"></label>
      <label>Last name<input name="last_name" required value="${escapeHtml(member.last_name || "")}"></label>
      <label>Email<input name="email" type="email" required value="${escapeHtml(member.email || "")}"></label>
      <label>Phone<input name="phone" required value="${escapeHtml(member.phone || "")}"></label>
      <label>Date of birth<input name="date_of_birth" type="date" value="${escapeHtml(member.date_of_birth || "")}"></label>
      <label>Status<select name="status"><option value="active" ${member.status === "active" ? "selected" : ""}>Active</option><option value="inactive" ${member.status === "inactive" ? "selected" : ""}>Inactive</option><option value="suspended" ${member.status === "suspended" ? "selected" : ""}>Suspended</option></select></label>
      ${memberId ? "" : '<label>Password<input name="password" type="password" minlength="8" required></label>'}
      <label class="form-span">Address<input name="address" value="${escapeHtml(member.address || "")}"></label>
      <label class="form-span">Emergency contact<input name="emergency_contact" value="${escapeHtml(member.emergency_contact || "")}"></label>
    </div>
  `, memberId ? "Save changes" : "Add member", async (formData) => {
    const payload = Object.fromEntries(formData.entries());
    await apiRequest(memberId ? `/api/members/${memberId}` : "/api/members", {
      method: memberId ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
  });
}

async function openTrainerDialog(trainerId = null) {
  let trainer = {};
  if (trainerId) trainer = await apiRequest(`/api/trainers/${trainerId}`);
  openModal(trainerId ? "Edit coach" : "Add coach", `
    <div class="form-grid">
      <label>First name<input name="first_name" required value="${escapeHtml(trainer.first_name || "")}"></label>
      <label>Last name<input name="last_name" required value="${escapeHtml(trainer.last_name || "")}"></label>
      <label>Email<input name="email" type="email" required value="${escapeHtml(trainer.email || "")}"></label>
      <label>Phone<input name="phone" required value="${escapeHtml(trainer.phone || "")}"></label>
      <label>Specialization<input name="specialization" required value="${escapeHtml(trainer.specialization || "")}"></label>
      <label>Salary<input name="salary" type="number" min="0" step="0.01" required value="${escapeHtml(trainer.salary || "")}"></label>
      <label>Status<select name="status"><option value="active" ${trainer.status === "active" ? "selected" : ""}>Active</option><option value="inactive" ${trainer.status === "inactive" ? "selected" : ""}>Inactive</option><option value="on_leave" ${trainer.status === "on_leave" ? "selected" : ""}>On leave</option></select></label>
      ${trainerId ? "" : '<label>Password<input name="password" type="password" minlength="8" required></label>'}
    </div>
  `, trainerId ? "Save changes" : "Add coach", async (formData) => {
    const payload = Object.fromEntries(formData.entries());
    await apiRequest(trainerId ? `/api/trainers/${trainerId}` : "/api/trainers", {
      method: trainerId ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
  });
}

async function openMembershipDialog(membershipId = null) {
  const [plans, members, trainers] = await Promise.all([
    apiRequest("/api/memberships/plans"),
    apiRequest("/api/members"),
    apiRequest("/api/trainers"),
  ]);
  let membership = {};
  if (membershipId) membership = await apiRequest(`/api/memberships/${membershipId}`);
  openModal(membershipId ? "Change membership assignment" : "Add membership", `
    <div class="form-grid">
      ${membershipId ? "" : `<label class="form-span">Member<select name="member_id" required>${members.map((member) => `<option value="${member.member_id}">${escapeHtml(member.first_name)} ${escapeHtml(member.last_name)}</option>`).join("")}</select></label>`}
      <label>Plan<select name="plan_id" required>${plans.map((plan) => `<option value="${plan.plan_id}" ${membership.plan_id == plan.plan_id ? "selected" : ""}>${escapeHtml(plan.plan_name)}</option>`).join("")}</select></label>
      <label>Coach<select name="trainer_id"><option value="">No coach</option>${trainers.map((trainer) => `<option value="${trainer.trainer_id}" ${membership.trainer_id == trainer.trainer_id ? "selected" : ""}>${escapeHtml(trainer.first_name)} ${escapeHtml(trainer.last_name)}</option>`).join("")}</select></label>
      <label>Start date<input name="start_date" type="date" value="${escapeHtml(membership.start_date || "")}" ${membershipId ? "" : "required"}></label>
      <label>End date<input name="end_date" type="date" value="${escapeHtml(membership.end_date || "")}" ${membershipId ? "" : "required"}></label>
      <label>Status<select name="status"><option value="active" ${membership.status === "active" ? "selected" : ""}>Active</option><option value="pending" ${membership.status === "pending" ? "selected" : ""}>Pending</option><option value="expired" ${membership.status === "expired" ? "selected" : ""}>Expired</option><option value="cancelled" ${membership.status === "cancelled" ? "selected" : ""}>Cancelled</option></select></label>
    </div>
  `, membershipId ? "Save assignment" : "Add membership", async (formData) => {
    const payload = Object.fromEntries(formData.entries());
    if (!payload.trainer_id) payload.trainer_id = null;
    await apiRequest(membershipId ? `/api/memberships/${membershipId}` : "/api/memberships", {
      method: membershipId ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
  });
}

checkSession();
