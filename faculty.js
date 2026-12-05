/* Faculty Portal Views: Assigned Courses & Student Grading */

const FacultyModule = (() => {
  let selectedSemesterId = "";
  let selectedCourseId = null;

  async function render(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading assigned courses...</p></div>`;

    async function load() {
      const qs = selectedSemesterId ? `?semester_id=${selectedSemesterId}` : "";
      const data = await UI.api(`/api/faculty/courses${qs}`);

      const semOptions =
        `<option value="">All Semesters</option>` +
        (data.semesters || [])
          .map(
            (s) =>
              `<option value="${s.semester_id}" ${
                String(s.semester_id) === String(selectedSemesterId) ? "selected" : ""
              }>${UI.esc(s.semester_name)}</option>`
          )
          .join("");

      const courseRows = (data.courses || [])
        .map(
          (c) => `
        <tr>
          <td><strong>${UI.esc(c.course_code)}</strong></td>
          <td>${UI.esc(c.title)}</td>
          <td>${c.credit_hours}</td>
          <td>${UI.esc(c.dept_name)}</td>
          <td>${c.total_registrations}</td>
          <td>${c.graded_count}</td>
          <td>
            <button type="button" class="btn btn-primary btn-sm view-roster-btn" data-course-id="${c.course_id}" data-label="${UI.esc(
              `${c.course_code} — ${c.title}`
            )}">Manage Grades</button>
          </td>
        </tr>`
        )
        .join("");

      container.innerHTML = `
        <div class="stack-lg">
          <div class="card">
            <div class="card-header">
              <div>
                <h3>Assigned Courses</h3>
                <p class="muted">Select a course to view enrolled students and enter/update marks (0–100).</p>
              </div>
              <div class="row-gap">
                <label for="fac-sem-filter" style="font-weight:600">Semester:</label>
                <select id="fac-sem-filter" style="width:auto;min-width:190px">${semOptions}</select>
              </div>
            </div>

            <div class="table-wrap">
              <table>
                <thead>
                  <tr><th>Code</th><th>Course Title</th><th>Credits</th><th>Department</th><th>Enrolled</th><th>Graded</th><th>Action</th></tr>
                </thead>
                <tbody>
                  ${courseRows || `<tr><td colspan="7" class="muted">No courses are currently assigned to you.</td></tr>`}
                </tbody>
              </table>
            </div>
          </div>

          <div id="faculty-roster-card" class="card ${selectedCourseId ? "" : "hidden"}"></div>
        </div>
      `;

      document.getElementById("fac-sem-filter").onchange = (e) => {
        selectedSemesterId = e.target.value;
        load();
      };

      container.querySelectorAll(".view-roster-btn").forEach((btn) => {
        btn.onclick = () => {
          selectedCourseId = Number(btn.dataset.courseId);
          loadRoster(selectedCourseId, btn.dataset.label);
        };
      });

      if (selectedCourseId) {
        const match = (data.courses || []).find((c) => c.course_id === selectedCourseId);
        if (match) {
          await loadRoster(selectedCourseId, `${match.course_code} — ${match.title}`);
        }
      }
    }

    async function loadRoster(courseId, label) {
      const card = document.getElementById("faculty-roster-card");
      card.classList.remove("hidden");
      card.innerHTML = `<p class="muted">Loading roster for ${UI.esc(label)}...</p>`;

      const qs = selectedSemesterId ? `?semester_id=${selectedSemesterId}` : "";
      const data = await UI.api(`/api/faculty/courses/${courseId}/roster${qs}`);

      const rows = (data.roster || [])
        .map(
          (r) => `
        <tr>
          <td>#${r.student_id}</td>
          <td><strong>${UI.esc(r.full_name)}</strong><br><small class="muted">${UI.esc(r.email)}</small></td>
          <td>${UI.esc(r.student_dept)}</td>
          <td>${UI.esc(r.semester_name)}</td>
          <td>${UI.statusBadge(r.grade)}</td>
          <td style="width:130px">
            <input type="number" step="0.01" min="0" max="100" class="marks-input" data-reg-id="${r.reg_id}"
                   value="${r.marks !== null && r.marks !== undefined ? r.marks : ""}" placeholder="0 - 100" />
          </td>
          <td>
            <button type="button" class="btn btn-secondary btn-sm save-marks-btn" data-reg-id="${r.reg_id}">
              Save Marks
            </button>
          </td>
        </tr>`
        )
        .join("");

      card.innerHTML = `
        <div class="card-header">
          <div>
            <h3>Student Roster: ${UI.esc(label)}</h3>
            <p class="muted">Grades are computed automatically from marks (3NF) via <code>v_student_results</code>.</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>ID</th><th>Student</th><th>Department</th><th>Semester</th><th>Current Grade</th><th>Marks</th><th>Save</th></tr>
            </thead>
            <tbody>
              ${rows || `<tr><td colspan="7" class="muted">No students registered in this course for the selected filter.</td></tr>`}
            </tbody>
          </table>
        </div>
      `;

      card.querySelectorAll(".save-marks-btn").forEach((btn) => {
        btn.onclick = async () => {
          const regId = Number(btn.dataset.regId);
          const input = card.querySelector(`.marks-input[data-reg-id="${regId}"]`);
          const marks = input.value;
          btn.disabled = true;
          try {
            const res = await UI.api("/api/faculty/results", {
              method: "PUT",
              body: JSON.stringify({ reg_id: regId, marks }),
            });
            UI.toast(res.message, "success");
            await load();
          } catch (err) {
            UI.toast(err.message, "error");
            btn.disabled = false;
          }
        };
      });
    }

    await load();
  }

  return { render };
})();
