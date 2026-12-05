/* Main Portal Router & Role-Based Shell Controller */

window.PortalApp = (() => {
  let currentUser = null;
  let activeRoute = null;

  const ROLE_NAV = {
    student: [
      { id: "student-dashboard", label: "Dashboard", subtitle: "Profile, enrollments & active courses" },
      { id: "student-courses", label: "Browse & Register", subtitle: "Search catalog and register transactionally" },
      { id: "student-results", label: "Results & GPA", subtitle: "3NF derived grades & stored procedure transcript" },
      { id: "student-slip", label: "Registration Slip", subtitle: "Official printable term confirmation" },
      { id: "viva-sql", label: "SQL Queries Used", subtitle: "Live DBMS viva reference" },
    ],
    faculty: [
      { id: "faculty-courses", label: "My Courses & Grades", subtitle: "View rosters and enter/update student marks" },
      { id: "viva-sql", label: "SQL Queries Used", subtitle: "Live DBMS viva reference" },
    ],
    admin: [
      { id: "admin-manage", label: "Manage Records", subtitle: "CRUD for students, courses, departments, semesters & registrations" },
      { id: "admin-reports", label: "Reports & Charts", subtitle: "SQL Views, GROUP BY + HAVING, JOIN gap analysis & audit log" },
      { id: "viva-sql", label: "SQL Queries Used", subtitle: "Live DBMS viva reference" },
    ],
  };

  function renderSidebar() {
    const navItems = ROLE_NAV[currentUser.role] || [];
    const navEl = document.getElementById("sidebar-nav");
    navEl.innerHTML = navItems
      .map(
        (item) => `
      <button type="button" class="nav-item ${item.id === activeRoute ? "active" : ""}" data-route="${item.id}">
        <span>${UI.esc(item.label)}</span>
      </button>`
      )
      .join("");

    navEl.querySelectorAll(".nav-item").forEach((btn) => {
      btn.onclick = () => {
        document.getElementById("sidebar").classList.remove("open");
        navigate(btn.dataset.route);
      };
    });
  }

  async function navigate(routeId) {
    const navItems = ROLE_NAV[currentUser.role] || [];
    const target = navItems.find((n) => n.id === routeId) || navItems[0];
    if (!target) return;

    activeRoute = target.id;
    renderSidebar();
    document.getElementById("page-title").textContent = target.label;
    document.getElementById("page-subtitle").textContent = target.subtitle;

    const main = document.getElementById("main-content");
    AdminModule.destroyCharts();

    try {
      if (target.id === "student-dashboard") await StudentModule.renderDashboard(main);
      else if (target.id === "student-courses") await StudentModule.renderBrowseCourses(main);
      else if (target.id === "student-results") await StudentModule.renderResults(main);
      else if (target.id === "student-slip") await StudentModule.renderSlip(main);
      else if (target.id === "faculty-courses") await FacultyModule.render(main);
      else if (target.id === "admin-manage") await AdminModule.renderManage(main);
      else if (target.id === "admin-reports") await AdminModule.renderReports(main);
      else if (target.id === "viva-sql") await VivaModule.render(main);
    } catch (err) {
      main.innerHTML = `<div class="card"><h3>Error Loading View</h3><p class="muted">${UI.esc(err.message)}</p></div>`;
      UI.toast(err.message, "error");
    }
  }

  async function refreshHealthPill() {
    const pill = document.querySelector(".db-pill");
    if (!pill) return;
    try {
      const h = await UI.api("/health");
      pill.textContent = h.db_type === "sqlite" ? "SQLite • university_reg.db" : "MySQL • university_reg";
    } catch {
      pill.textContent = "DB Disconnected";
    }
  }

  async function refreshSession() {
    try {
      await refreshHealthPill();
      const data = await UI.api("/api/auth/me");
      if (!data.authenticated) {
        currentUser = null;
        document.getElementById("login-view").classList.remove("hidden");
        document.getElementById("app-shell").classList.add("hidden");
        return;
      }

      currentUser = data.user;
      document.getElementById("login-view").classList.add("hidden");
      document.getElementById("app-shell").classList.remove("hidden");

      document.getElementById("sidebar-role-badge").textContent = currentUser.role.toUpperCase();
      document.getElementById("user-display-name").textContent = currentUser.full_name;
      document.getElementById("user-display-sub").textContent = currentUser.email;
      document.getElementById("user-avatar").textContent = (currentUser.full_name || "U").charAt(0).toUpperCase();

      const defaultRoute = ROLE_NAV[currentUser.role][0].id;
      await navigate(defaultRoute);
    } catch (err) {
      UI.toast(err.message, "error");
    }
  }

  function init() {
    AuthModule.init(refreshSession);

    document.getElementById("logout-btn").onclick = async () => {
      await UI.api("/api/auth/logout", { method: "POST" });
      UI.toast("Signed out.", "info");
      await refreshSession();
      AuthModule.loadDemoAccounts();
    };

    document.getElementById("mobile-menu-btn").onclick = () => {
      document.getElementById("sidebar").classList.add("open");
    };
    document.getElementById("sidebar-close-btn").onclick = () => {
      document.getElementById("sidebar").classList.remove("open");
    };

    refreshSession();
  }

  document.addEventListener("DOMContentLoaded", init);

  return { navigate, refreshSession };
})();
