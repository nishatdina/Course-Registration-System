/* Authentication, Sign Up & 3 Demo Credentials Helper */

const AuthModule = (() => {
  let selectedRole = "student";
  let onLoginSuccess = null;

  function setAuthMode(mode) {
    document.querySelectorAll("#auth-mode-tabs .auth-mode-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === mode);
    });
    document.getElementById("signin-panel").classList.toggle("hidden", mode !== "login");
    document.getElementById("signup-panel").classList.toggle("hidden", mode !== "signup");
  }

  function updateRoleUI(role) {
    selectedRole = role;
    document.querySelectorAll("#login-role-tabs .role-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.role === role);
    });

    const idLabel = document.getElementById("login-identifier-label");
    const idInput = document.getElementById("login-identifier");

    if (role === "student") {
      idLabel.textContent = "Student Email (or ID)";
      idInput.placeholder = "e.g., rahim.uddin@student.uni.edu";
    } else if (role === "faculty") {
      idLabel.textContent = "Faculty Email (or ID)";
      idInput.placeholder = "e.g., karim.hossain@uni.edu";
    } else {
      idLabel.textContent = "Administrator Email";
      idInput.placeholder = "admin@uni.edu";
    }
  }

  async function loadDepartmentsForSignup() {
    const sel = document.getElementById("signup-dept");
    try {
      const data = await UI.api("/api/auth/departments");
      sel.innerHTML = (data.departments || [])
        .map((d) => `<option value="${d.dept_id}">${UI.esc(d.dept_name)}</option>`)
        .join("");
    } catch {
      sel.innerHTML = `<option value="1">Computer Science</option>`;
    }
  }

  async function loadDemoAccounts() {
    const container = document.getElementById("demo-accounts-list");
    try {
      const data = await UI.api("/api/auth/demo-accounts");
      const featured = data.featured || [];
      const chips = featured.map(
        (acc) => `
        <button type="button" class="demo-chip"
                data-role="${UI.esc(acc.role)}"
                data-email="${UI.esc(acc.email)}"
                data-password="${UI.esc(acc.password)}">
          <div>
            <strong>${UI.esc(acc.label)}</strong> &bull; <span class="muted">${UI.esc(acc.note)}</span><br>
            <code>${UI.esc(acc.email)}</code>
          </div>
          <div><code>${UI.esc(acc.password)}</code></div>
        </button>`
      );

      // Also offer quick test chip for Student #12 (Enrolled in Fall 2026 with 0 courses)
      const st12 = (data.students || []).find((s) => s.student_id === 12);
      if (st12) {
        chips.push(`
          <button type="button" class="demo-chip"
                  data-role="student"
                  data-email="${UI.esc(st12.email)}"
                  data-password="student123">
            <div>
              <strong>Extra Student (#12)</strong> &bull; <span class="muted">${UI.esc(st12.full_name)} (0 courses)</span><br>
              <code>${UI.esc(st12.email)}</code>
            </div>
            <div><code>student123</code></div>
          </button>
        `);
      }

      container.innerHTML = chips.join("");
      container.querySelectorAll(".demo-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          setAuthMode("login");
          updateRoleUI(chip.dataset.role);
          document.getElementById("login-identifier").value = chip.dataset.email;
          document.getElementById("login-password").value = chip.dataset.password;
          UI.toast(`Filled ${chip.dataset.role} demo credentials — click Sign In!`, "info");
        });
      });
    } catch (err) {
      container.innerHTML = `<span class="muted">Could not load demo accounts (${UI.esc(err.message)}).</span>`;
    }
  }

  function init(loginCallback) {
    onLoginSuccess = loginCallback;

    document.querySelectorAll("#auth-mode-tabs .auth-mode-tab").forEach((btn) => {
      btn.addEventListener("click", () => setAuthMode(btn.dataset.mode));
    });

    document.querySelectorAll("#login-role-tabs .role-tab").forEach((btn) => {
      btn.addEventListener("click", () => updateRoleUI(btn.dataset.role));
    });

    document.getElementById("login-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const identifier = document.getElementById("login-identifier").value.trim();
      const password = document.getElementById("login-password").value;
      const submitBtn = document.getElementById("login-submit-btn");
      submitBtn.disabled = true;

      try {
        const res = await UI.api("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ role: selectedRole, identifier, password }),
        });
        UI.toast(res.message, "success");
        if (onLoginSuccess) await onLoginSuccess();
      } catch (err) {
        UI.toast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });

    document.getElementById("signup-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("signup-submit-btn");
      submitBtn.disabled = true;

      const payload = {
        role: document.getElementById("signup-role").value,
        full_name: document.getElementById("signup-name").value.trim(),
        email: document.getElementById("signup-email").value.trim(),
        dept_id: Number(document.getElementById("signup-dept").value),
        phone: document.getElementById("signup-phone").value.trim(),
        password: document.getElementById("signup-password").value,
      };

      try {
        const res = await UI.api("/api/auth/register-account", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        UI.toast(res.message, "success");
        document.getElementById("signup-form").reset();
        if (onLoginSuccess) await onLoginSuccess();
      } catch (err) {
        UI.toast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });

    updateRoleUI("student");
    loadDepartmentsForSignup();
    loadDemoAccounts();
  }

  return { init, loadDemoAccounts, loadDepartmentsForSignup };
})();
