/* Student Portal Views: Dashboard, Browse & Register Courses, Results/GPA, Printable Slip */

const StudentModule = (() => {
  let state = {
    selectedSemesterId: null,
  };

  async function renderDashboard(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading student dashboard...</p></div>`;
    const qs = state.selectedSemesterId ? `?semester_id=${state.selectedSemesterId}` : "";
    const data = await UI.api(`/api/student/dashboard${qs}`);

    const p = data.profile;
    const semId = data.selected_semester_id;
    state.selectedSemesterId = semId;
    const maxCr = data.max_credits_per_semester || 18;
    const pct = Math.min(100, Math.round((data.total_credits / maxCr) * 100));
    const gpa = data.gpa_summary && data.gpa_summary.gpa !== null ? Number(data.gpa_summary.gpa).toFixed(2) : "N/A";
    const earnedCredits = data.gpa_summary ? data.gpa_summary.earned_credits : 0;

    const semOptions = (data.semesters || [])
      .map(
        (s) =>
          `<option value="${s.semester_id}" ${s.semester_id === semId ? "selected" : ""}>${UI.esc(
            s.semester_name
          )} (${UI.esc(s.start_date)} to ${UI.esc(s.end_date)})</option>`
      )
      .join("");

    const regRows = (data.registrations || [])
      .map(
        (r) => `
      <tr>
        <td><strong>${UI.esc(r.course_code)}</strong></td>
        <td>${UI.esc(r.title)}</td>
        <td>${r.credit_hours}</td>
        <td>${UI.esc(r.instructor_name)}</td>
        <td>${UI.esc(r.reg_date)}</td>
        <td>${r.marks !== null ? `${r.marks} (${UI.statusBadge(r.grade)})` : UI.statusBadge("In Progress")}</td>
        <td>
          ${
            r.result_id === null
              ? `<button class="btn btn-danger btn-sm drop-reg-btn" data-reg-id="${r.reg_id}" data-code="${UI.esc(
                  r.course_code
                )}">Drop</button>`
              : `<span class="muted">Graded</span>`
          }
        </td>
      </tr>`
      )
      .join("");

    const enrollRows = (data.enrollments || [])
      .map(
        (e) => `
      <tr>
        <td><strong>${UI.esc(e.semester_name)}</strong></td>
        <td>${UI.esc(e.enrollment_date)}</td>
        <td>${UI.statusBadge(e.status)}</td>
        <td>${e.course_count}</td>
        <td>${e.total_credits}</td>
      </tr>`
      )
      .join("");

    container.innerHTML = `
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">Student Profile</div>
          <div class="stat-value" style="font-size:1.25rem">${UI.esc(p.full_name)}</div>
          <div class="stat-sub">ID #${p.student_id} &bull; ${UI.esc(p.dept_name)} (${UI.esc(p.building || "-")})</div>
          <div style="margin-top:0.4rem">${UI.statusBadge(p.status)}</div>
        </div>

        <div class="stat-card">
          <div class="stat-label">Selected Semester Credits</div>
          <div class="stat-value">${data.total_credits} <span class="muted" style="font-size:1rem">/ ${maxCr}</span></div>
          <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>
          <div class="stat-sub" style="margin-top:0.35rem">${data.registrations.length} course(s) registered</div>
        </div>

        <div class="stat-card">
          <div class="stat-label">Cumulative GPA</div>
          <div class="stat-value">${gpa}</div>
          <div class="stat-sub">${earnedCredits} earned credit hours</div>
        </div>

        <div class="stat-card">
          <div class="stat-label">Academic Standing</div>
          <div class="stat-value" style="font-size:1.25rem">${UI.esc(
            data.active_semester ? data.active_semester.semester_name : "-"
          )}</div>
          <div class="stat-sub">Admitted ${UI.esc(p.admission_date)}</div>
        </div>
      </div>

      <div class="stack-lg">
        <div class="card">
          <div class="card-header">
            <div>
              <h3>Registered Courses</h3>
              <p class="muted">Filter by semester or drop an ungraded course in an active term.</p>
            </div>
            <div class="row-gap">
              <select id="dash-sem-select" style="width:auto;min-width:230px">${semOptions}</select>
              <button id="dash-go-browse" class="btn btn-primary btn-sm" type="button">+ Register Course</button>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Code</th><th>Title</th><th>Credits</th><th>Instructor</th><th>Reg. Date</th><th>Result</th><th>Action</th>
                </tr>
              </thead>
              <tbody>
                ${regRows || `<tr><td colspan="7" class="muted">No courses registered for this semester yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <h3>Semester Enrollments (<code>enrollment</code> table)</h3>
              <p class="muted">Your term-by-term enrollment history across semesters.</p>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>Semester</th><th>Enrollment Date</th><th>Status</th><th>Courses</th><th>Credits</th></tr>
              </thead>
              <tbody>
                ${enrollRows || `<tr><td colspan="5" class="muted">No semester enrollments recorded.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    document.getElementById("dash-sem-select").addEventListener("change", (e) => {
      state.selectedSemesterId = Number(e.target.value);
      renderDashboard(container);
    });

    document.getElementById("dash-go-browse").addEventListener("click", () => {
      window.PortalApp.navigate("student-courses");
    });

    container.querySelectorAll(".drop-reg-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const regId = btn.dataset.regId;
        const code = btn.dataset.code;
        if (!confirm(`Drop ${code} from this semester?`)) return;
        try {
          const res = await UI.api(`/api/student/registrations/${regId}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderDashboard(container);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      });
    });
  }

  async function renderBrowseCourses(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading course catalog...</p></div>`;

    let filters = {
      semester_id: state.selectedSemesterId || "",
      dept_id: "",
      instructor_id: "",
      q: "",
    };

    async function loadCatalog() {
      const params = new URLSearchParams();
      if (filters.semester_id) params.set("semester_id", filters.semester_id);
      if (filters.dept_id) params.set("dept_id", filters.dept_id);
      if (filters.instructor_id) params.set("instructor_id", filters.instructor_id);
      if (filters.q) params.set("q", filters.q);

      const data = await UI.api(`/api/student/courses?${params.toString()}`);
      filters.semester_id = data.selected_semester_id;
      state.selectedSemesterId = data.selected_semester_id;

      const semOptions = data.semesters
        .map(
          (s) =>
            `<option value="${s.semester_id}" ${s.semester_id === filters.semester_id ? "selected" : ""}>${UI.esc(
              s.semester_name
            )}</option>`
        )
        .join("");

      const deptOptions =
        `<option value="">All Departments</option>` +
        data.departments
          .map(
            (d) =>
              `<option value="${d.dept_id}" ${String(d.dept_id) === String(filters.dept_id) ? "selected" : ""}>${UI.esc(
                d.dept_name
              )}</option>`
          )
          .join("");

      const instOptions =
        `<option value="">All Instructors</option>` +
        data.instructors
          .map(
            (i) =>
              `<option value="${i.instructor_id}" ${
                String(i.instructor_id) === String(filters.instructor_id) ? "selected" : ""
              }>${UI.esc(i.full_name)}</option>`
          )
          .join("");

      const rows = data.courses
        .map(
          (c) => `
        <tr>
          <td><strong>${UI.esc(c.course_code)}</strong></td>
          <td>${UI.esc(c.title)}</td>
          <td>${c.credit_hours} cr</td>
          <td>${UI.esc(c.dept_name)} <small class="muted">(${UI.esc(c.building || "-")})</small></td>
          <td>${UI.esc(c.instructor_name)}</td>
          <td><span class="badge badge-blue">${c.semester_enrolled_count} enrolled</span></td>
          <td>
            ${
              c.is_registered_by_me
                ? `<button class="btn btn-danger btn-sm catalog-drop-btn" data-reg-id="${c.my_reg_id}" data-code="${UI.esc(
                    c.course_code
                  )}">Drop</button>`
                : `<button class="btn btn-primary btn-sm catalog-reg-btn" data-course-id="${c.course_id}" data-code="${UI.esc(
                    c.course_code
                  )}">Register</button>`
            }
          </td>
        </tr>`
        )
        .join("");

      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div>
              <h3>Course Catalog & Registration</h3>
              <p class="muted">Transactional registration checks Active status, semester window, duplicate enrollment, and credit limit.</p>
            </div>
            <button type="button" id="enroll-term-btn" class="btn btn-outline btn-sm">Enroll in Selected Semester</button>
          </div>

          <div class="filter-bar">
            <div class="form-group">
              <label>Target Semester</label>
              <select id="cat-sem">${semOptions}</select>
            </div>
            <div class="form-group">
              <label>Department</label>
              <select id="cat-dept">${deptOptions}</select>
            </div>
            <div class="form-group">
              <label>Instructor</label>
              <select id="cat-inst">${instOptions}</select>
            </div>
            <div class="form-group">
              <label>Search Code / Title / Instructor</label>
              <input type="text" id="cat-search" value="${UI.esc(filters.q)}" placeholder="e.g., CSE205 or Database" />
            </div>
            <div>
              <button type="button" id="cat-apply-btn" class="btn btn-secondary btn-block">Apply Filters</button>
            </div>
          </div>

          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Code</th><th>Course Title</th><th>Credits</th><th>Department</th><th>Instructor</th><th>Term Count</th><th>Action</th>
                </tr>
              </thead>
              <tbody>
                ${rows || `<tr><td colspan="7" class="muted">No matching courses found.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      `;

      document.getElementById("cat-apply-btn").onclick = () => {
        filters.semester_id = Number(document.getElementById("cat-sem").value);
        filters.dept_id = document.getElementById("cat-dept").value;
        filters.instructor_id = document.getElementById("cat-inst").value;
        filters.q = document.getElementById("cat-search").value.trim();
        loadCatalog();
      };

      document.getElementById("cat-sem").onchange = () => {
        filters.semester_id = Number(document.getElementById("cat-sem").value);
        loadCatalog();
      };

      document.getElementById("enroll-term-btn").onclick = async () => {
        try {
          const res = await UI.api("/api/student/enroll", {
            method: "POST",
            body: JSON.stringify({ semester_id: Number(filters.semester_id) }),
          });
          UI.toast(res.message, "success");
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };

      container.querySelectorAll(".catalog-reg-btn").forEach((btn) => {
        btn.onclick = async () => {
          btn.disabled = true;
          try {
            const res = await UI.api("/api/student/register", {
              method: "POST",
              body: JSON.stringify({
                course_id: Number(btn.dataset.courseId),
                semester_id: Number(filters.semester_id),
              }),
            });
            UI.toast(res.message, "success");
            await loadCatalog();
          } catch (err) {
            UI.toast(err.message, "error");
            btn.disabled = false;
          }
        };
      });

      container.querySelectorAll(".catalog-drop-btn").forEach((btn) => {
        btn.onclick = async () => {
          if (!confirm(`Drop ${btn.dataset.code}?`)) return;
          btn.disabled = true;
          try {
            const res = await UI.api(`/api/student/registrations/${btn.dataset.regId}`, { method: "DELETE" });
            UI.toast(res.message, "success");
            await loadCatalog();
          } catch (err) {
            UI.toast(err.message, "error");
            btn.disabled = false;
          }
        };
      });
    }

    await loadCatalog();
  }

  async function renderResults(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading academic results...</p></div>`;
    const data = await UI.api("/api/student/results");
    const gpa = data.gpa_summary || {};

    const transcriptRows = (data.transcript || [])
      .map(
        (t) => `
      <tr>
        <td>${UI.esc(t.semester_name)}</td>
        <td><strong>${UI.esc(t.course_code)}</strong></td>
        <td>${UI.esc(t.title)}</td>
        <td>${t.credit_hours}</td>
        <td>${UI.esc(t.instructor_name || "-")}</td>
        <td>${t.marks !== null && t.marks !== undefined ? Number(t.marks).toFixed(2) : "-"}</td>
        <td>${UI.statusBadge(t.grade || "In Progress")}</td>
        <td>${t.grade_point !== null && t.grade_point !== undefined ? Number(t.grade_point).toFixed(2) : "-"}</td>
      </tr>`
      )
      .join("");

    container.innerHTML = `
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">Weighted GPA (4.00 Scale)</div>
          <div class="stat-value">${gpa.gpa !== null && gpa.gpa !== undefined ? Number(gpa.gpa).toFixed(2) : "N/A"}</div>
          <div class="stat-sub">Computed via <code>v_student_gpa</code></div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Average Marks</div>
          <div class="stat-value">${gpa.avg_marks !== null && gpa.avg_marks !== undefined ? Number(gpa.avg_marks).toFixed(2) : "N/A"}</div>
          <div class="stat-sub">${gpa.graded_courses || 0} graded courses</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Earned Credits</div>
          <div class="stat-value">${gpa.earned_credits || 0}</div>
          <div class="stat-sub">${gpa.attempted_credits || 0} attempted credits</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h3>Official Academic Transcript</h3>
            <p class="muted">Generated from stored procedure <code>sp_get_student_transcript</code> &amp; view <code>v_student_results</code> (grades derived in 3NF).</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Semester</th><th>Code</th><th>Course Title</th><th>Credits</th><th>Instructor</th><th>Marks</th><th>Grade</th><th>Grade Point</th>
              </tr>
            </thead>
            <tbody>
              ${transcriptRows || `<tr><td colspan="8" class="muted">No registration records found.</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  async function renderSlip(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading registration slip...</p></div>`;
    const dash = await UI.api("/api/student/dashboard");
    let semId = state.selectedSemesterId || dash.selected_semester_id;

    async function loadSlip() {
      const data = await UI.api(`/api/student/slip?semester_id=${semId}`);
      const st = data.student;
      const sem = data.semester || {};
      const enr = data.enrollment;

      const semOptions = (dash.semesters || [])
        .map(
          (s) =>
            `<option value="${s.semester_id}" ${s.semester_id === semId ? "selected" : ""}>${UI.esc(
              s.semester_name
            )}</option>`
        )
        .join("");

      const courseRows = (data.courses || [])
        .map(
          (c, idx) => `
        <tr>
          <td>${idx + 1}</td>
          <td><strong>${UI.esc(c.course_code)}</strong></td>
          <td>${UI.esc(c.title)}</td>
          <td>${UI.esc(c.dept_name)}</td>
          <td>${UI.esc(c.instructor_name)}</td>
          <td>${c.credit_hours}</td>
          <td>${UI.esc(c.reg_date)}</td>
        </tr>`
        )
        .join("");

      container.innerHTML = `
        <div class="card no-print" style="margin-bottom:1.25rem">
          <div class="row-between">
            <div class="row-gap">
              <label for="slip-sem-select" style="font-weight:600">Select Semester:</label>
              <select id="slip-sem-select" style="width:auto;min-width:200px">${semOptions}</select>
            </div>
            <button type="button" id="print-slip-btn" class="btn btn-primary">Print / Save as PDF</button>
          </div>
        </div>

        <div class="slip-sheet">
          <div class="slip-header">
            <div>
              <h2 style="margin:0;color:var(--navy-900)">University Course Registration Slip</h2>
              <p class="muted" style="margin:0.2rem 0 0">Office of the Registrar &bull; Official Term Confirmation</p>
            </div>
            <div style="text-align:right">
              <strong>${UI.esc(sem.semester_name || "-")}</strong>
              <div class="muted">Generated: ${UI.esc(data.generated_on)}</div>
            </div>
          </div>

          <div class="slip-meta">
            <div><strong>Student Name:</strong> ${UI.esc(st.full_name)}</div>
            <div><strong>Student ID:</strong> #${st.student_id}</div>
            <div><strong>Email:</strong> ${UI.esc(st.email)}</div>
            <div><strong>Department:</strong> ${UI.esc(st.dept_name)} (${UI.esc(st.building || "-")})</div>
            <div><strong>Student Status:</strong> ${UI.esc(st.status)}</div>
            <div><strong>Term Enrollment:</strong> ${enr ? `${UI.esc(enr.status)} (${UI.esc(enr.enrollment_date)})` : "Not Enrolled"}</div>
          </div>

          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>#</th><th>Course Code</th><th>Course Title</th><th>Department</th><th>Instructor</th><th>Credits</th><th>Reg. Date</th></tr>
              </thead>
              <tbody>
                ${courseRows || `<tr><td colspan="7" class="muted">No courses registered in this semester.</td></tr>`}
              </tbody>
              <tfoot>
                <tr>
                  <th colspan="5" style="text-align:right">Total Registered Credit Hours:</th>
                  <th>${data.total_credits} / ${data.max_credits_per_semester}</th>
                  <th></th>
                </tr>
              </tfoot>
            </table>
          </div>

          <div class="slip-signatures">
            <div><div class="sig-line">Student Signature</div></div>
            <div><div class="sig-line">Academic Advisor</div></div>
            <div><div class="sig-line">Registrar Office</div></div>
          </div>
        </div>
      `;

      document.getElementById("slip-sem-select").onchange = (e) => {
        semId = Number(e.target.value);
        state.selectedSemesterId = semId;
        loadSlip();
      };
      document.getElementById("print-slip-btn").onclick = () => window.print();
    }

    await loadSlip();
  }

  return { renderDashboard, renderBrowseCourses, renderResults, renderSlip };
})();
