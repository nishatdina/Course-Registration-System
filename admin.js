/* Admin Portal Views: Entity CRUD (7 tables), Registrations Manager, and Chart.js DBMS Reports */

const AdminModule = (() => {
  let activeCrudTab = "students";
  let charts = [];

  function destroyCharts() {
    charts.forEach((ch) => ch.destroy());
    charts = [];
  }

  async function renderManage(container) {
    container.innerHTML = `
      <div class="subtabs" id="admin-crud-tabs">
        <button class="subtab ${activeCrudTab === "students" ? "active" : ""}" data-tab="students">Students</button>
        <button class="subtab ${activeCrudTab === "courses" ? "active" : ""}" data-tab="courses">Courses</button>
        <button class="subtab ${activeCrudTab === "departments" ? "active" : ""}" data-tab="departments">Departments</button>
        <button class="subtab ${activeCrudTab === "instructors" ? "active" : ""}" data-tab="instructors">Instructors</button>
        <button class="subtab ${activeCrudTab === "semesters" ? "active" : ""}" data-tab="semesters">Semesters</button>
        <button class="subtab ${activeCrudTab === "enrollments" ? "active" : ""}" data-tab="enrollments">Enrollments</button>
        <button class="subtab ${activeCrudTab === "registrations" ? "active" : ""}" data-tab="registrations">Registrations</button>
      </div>
      <div id="admin-crud-body" class="card"><p class="muted">Loading...</p></div>
    `;

    container.querySelectorAll("#admin-crud-tabs .subtab").forEach((btn) => {
      btn.onclick = () => {
        activeCrudTab = btn.dataset.tab;
        renderManage(container);
      };
    });

    const body = document.getElementById("admin-crud-body");
    if (activeCrudTab === "students") await renderStudentsTab(body);
    else if (activeCrudTab === "courses") await renderCoursesTab(body);
    else if (activeCrudTab === "departments") await renderDepartmentsTab(body);
    else if (activeCrudTab === "instructors") await renderInstructorsTab(body);
    else if (activeCrudTab === "semesters") await renderSemestersTab(body);
    else if (activeCrudTab === "enrollments") await renderEnrollmentsTab(body);
    else if (activeCrudTab === "registrations") await renderRegistrationsTab(body);
  }

  // ---------------- Students CRUD ----------------
  async function renderStudentsTab(body) {
    const [stData, deptData] = await Promise.all([
      UI.api("/api/admin/students"),
      UI.api("/api/admin/departments"),
    ]);
    const depts = deptData.departments || [];
    const deptOptions = (selectedId) =>
      depts
        .map((d) => `<option value="${d.dept_id}" ${d.dept_id === selectedId ? "selected" : ""}>${UI.esc(d.dept_name)}</option>`)
        .join("");

    const openStudentModal = (existing = null) => {
      UI.openModal(
        existing ? `Edit Student #${existing.student_id}` : "Add New Student",
        `
          <div class="form-group"><label>Full Name</label><input name="full_name" required value="${UI.esc(existing?.full_name || "")}"></div>
          <div class="form-group"><label>Email</label><input name="email" type="email" required value="${UI.esc(existing?.email || "")}"></div>
          <div class="form-group"><label>Phone</label><input name="phone" value="${UI.esc(existing?.phone || "")}"></div>
          <div class="form-group"><label>Admission Date</label><input name="admission_date" type="date" required value="${UI.esc(existing?.admission_date || new Date().toISOString().slice(0, 10))}"></div>
          <div class="form-group"><label>Department</label><select name="dept_id" required>${deptOptions(existing?.dept_id)}</select></div>
          <div class="form-group"><label>Status</label>
            <select name="status">
              ${["Active", "Graduated", "Suspended"].map((s) => `<option ${existing?.status === s ? "selected" : ""}>${s}</option>`).join("")}
            </select>
          </div>
        `,
        async (fd, close) => {
          const payload = Object.fromEntries(fd.entries());
          payload.dept_id = Number(payload.dept_id);
          if (existing) {
            await UI.api(`/api/admin/students/${existing.student_id}`, { method: "PUT", body: JSON.stringify(payload) });
            UI.toast("Student updated.", "success");
          } else {
            await UI.api("/api/admin/students", { method: "POST", body: JSON.stringify(payload) });
            UI.toast("Student created.", "success");
          }
          close();
          await renderStudentsTab(body);
        }
      );
    };

    const rows = (stData.students || [])
      .map(
        (s) => `
      <tr>
        <td>#${s.student_id}</td>
        <td><strong>${UI.esc(s.full_name)}</strong><br><small class="muted">${UI.esc(s.email)}</small></td>
        <td>${UI.esc(s.dept_name)}</td>
        <td>${UI.esc(s.phone || "-")}</td>
        <td>${UI.esc(s.admission_date)}</td>
        <td>${UI.statusBadge(s.status)}</td>
        <td>${s.courses_registered}</td>
        <td class="row-gap">
          <button class="btn btn-outline btn-sm edit-btn" data-id="${s.student_id}">Edit</button>
          <button class="btn btn-danger btn-sm del-btn" data-id="${s.student_id}">Delete</button>
        </td>
      </tr>`
      )
      .join("");

    body.innerHTML = `
      <div class="card-header">
        <div><h3>Students (${stData.students.length})</h3><p class="muted">Manage student records and Active/Graduated/Suspended status.</p></div>
        <button id="add-student-btn" class="btn btn-primary btn-sm">+ Add Student</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Student</th><th>Department</th><th>Phone</th><th>Admitted</th><th>Status</th><th>Regs</th><th>Actions</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;

    document.getElementById("add-student-btn").onclick = () => openStudentModal(null);
    body.querySelectorAll(".edit-btn").forEach((b) => {
      b.onclick = () => openStudentModal(stData.students.find((x) => x.student_id === Number(b.dataset.id)));
    });
    body.querySelectorAll(".del-btn").forEach((b) => {
      b.onclick = async () => {
        if (!confirm(`Delete student #${b.dataset.id}?`)) return;
        try {
          const res = await UI.api(`/api/admin/students/${b.dataset.id}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderStudentsTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
  }

  // ---------------- Courses CRUD ----------------
  async function renderCoursesTab(body) {
    const [courseData, deptData, instData] = await Promise.all([
      UI.api("/api/admin/courses"),
      UI.api("/api/admin/departments"),
      UI.api("/api/admin/instructors"),
    ]);

    const deptOptions = (sel) =>
      (deptData.departments || [])
        .map((d) => `<option value="${d.dept_id}" ${d.dept_id === sel ? "selected" : ""}>${UI.esc(d.dept_name)}</option>`)
        .join("");

    const instOptions = (sel) =>
      `<option value="">-- Not assigned --</option>` +
      (instData.instructors || [])
        .map((i) => `<option value="${i.instructor_id}" ${i.instructor_id === sel ? "selected" : ""}>${UI.esc(i.full_name)} (${UI.esc(i.dept_name)})</option>`)
        .join("");

    const openCourseModal = (existing = null) => {
      UI.openModal(
        existing ? `Edit Course ${existing.course_code}` : "Add New Course",
        `
          <div class="form-group"><label>Course Code (max 10 chars)</label><input name="course_code" required maxlength="10" value="${UI.esc(existing?.course_code || "")}"></div>
          <div class="form-group"><label>Course Title</label><input name="title" required value="${UI.esc(existing?.title || "")}"></div>
          <div class="form-group"><label>Credit Hours (1 - 6)</label><input name="credit_hours" type="number" min="1" max="6" required value="${existing?.credit_hours || 3}"></div>
          <div class="form-group"><label>Department</label><select name="dept_id" required>${deptOptions(existing?.dept_id)}</select></div>
          <div class="form-group"><label>Assigned Instructor</label><select name="instructor_id">${instOptions(existing?.instructor_id)}</select></div>
        `,
        async (fd, close) => {
          const payload = Object.fromEntries(fd.entries());
          payload.dept_id = Number(payload.dept_id);
          payload.credit_hours = Number(payload.credit_hours);
          payload.instructor_id = payload.instructor_id ? Number(payload.instructor_id) : null;
          if (existing) {
            await UI.api(`/api/admin/courses/${existing.course_id}`, { method: "PUT", body: JSON.stringify(payload) });
            UI.toast("Course updated.", "success");
          } else {
            await UI.api("/api/admin/courses", { method: "POST", body: JSON.stringify(payload) });
            UI.toast("Course created.", "success");
          }
          close();
          await renderCoursesTab(body);
        }
      );
    };

    const rows = (courseData.courses || [])
      .map(
        (c) => `
      <tr>
        <td><strong>${UI.esc(c.course_code)}</strong></td>
        <td>${UI.esc(c.title)}</td>
        <td>${c.credit_hours} cr</td>
        <td>${UI.esc(c.dept_name)}</td>
        <td>${UI.esc(c.instructor_name)}</td>
        <td>${c.total_registrations}</td>
        <td class="row-gap">
          <button class="btn btn-outline btn-sm edit-btn" data-id="${c.course_id}">Edit / Assign</button>
          <button class="btn btn-danger btn-sm del-btn" data-id="${c.course_id}">Delete</button>
        </td>
      </tr>`
      )
      .join("");

    body.innerHTML = `
      <div class="card-header">
        <div><h3>Courses (${courseData.courses.length})</h3><p class="muted">Create courses, set credit hours (1–6), and assign instructors.</p></div>
        <button id="add-course-btn" class="btn btn-primary btn-sm">+ Add Course</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Code</th><th>Title</th><th>Credits</th><th>Department</th><th>Instructor</th><th>Total Regs</th><th>Actions</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;

    document.getElementById("add-course-btn").onclick = () => openCourseModal(null);
    body.querySelectorAll(".edit-btn").forEach((b) => {
      b.onclick = () => openCourseModal(courseData.courses.find((x) => x.course_id === Number(b.dataset.id)));
    });
    body.querySelectorAll(".del-btn").forEach((b) => {
      b.onclick = async () => {
        if (!confirm("Delete this course?")) return;
        try {
          const res = await UI.api(`/api/admin/courses/${b.dataset.id}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderCoursesTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
  }

  // ---------------- Departments CRUD ----------------
  async function renderDepartmentsTab(body) {
    const data = await UI.api("/api/admin/departments");
    const openDeptModal = (existing = null) => {
      UI.openModal(
        existing ? `Edit Department #${existing.dept_id}` : "Add New Department",
        `
          <div class="form-group"><label>Department Name</label><input name="dept_name" required value="${UI.esc(existing?.dept_name || "")}"></div>
          <div class="form-group"><label>Building</label><input name="building" value="${UI.esc(existing?.building || "")}" placeholder="e.g., Block A"></div>
        `,
        async (fd, close) => {
          const payload = Object.fromEntries(fd.entries());
          if (existing) {
            await UI.api(`/api/admin/departments/${existing.dept_id}`, { method: "PUT", body: JSON.stringify(payload) });
            UI.toast("Department updated.", "success");
          } else {
            await UI.api("/api/admin/departments", { method: "POST", body: JSON.stringify(payload) });
            UI.toast("Department created.", "success");
          }
          close();
          await renderDepartmentsTab(body);
        }
      );
    };

    const rows = (data.departments || [])
      .map(
        (d) => `
      <tr>
        <td>#${d.dept_id}</td>
        <td><strong>${UI.esc(d.dept_name)}</strong></td>
        <td>${UI.esc(d.building || "-")}</td>
        <td>${d.student_count}</td>
        <td>${d.instructor_count}</td>
        <td>${d.course_count}</td>
        <td class="row-gap">
          <button class="btn btn-outline btn-sm edit-btn" data-id="${d.dept_id}">Edit</button>
          <button class="btn btn-danger btn-sm del-btn" data-id="${d.dept_id}">Delete</button>
        </td>
      </tr>`
      )
      .join("");

    body.innerHTML = `
      <div class="card-header">
        <div><h3>Departments (${data.departments.length})</h3><p class="muted">Academic departments and campus buildings.</p></div>
        <button id="add-dept-btn" class="btn btn-primary btn-sm">+ Add Department</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Name</th><th>Building</th><th>Students</th><th>Instructors</th><th>Courses</th><th>Actions</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;

    document.getElementById("add-dept-btn").onclick = () => openDeptModal(null);
    body.querySelectorAll(".edit-btn").forEach((b) => {
      b.onclick = () => openDeptModal(data.departments.find((x) => x.dept_id === Number(b.dataset.id)));
    });
    body.querySelectorAll(".del-btn").forEach((b) => {
      b.onclick = async () => {
        if (!confirm("Delete this department?")) return;
        try {
          const res = await UI.api(`/api/admin/departments/${b.dataset.id}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderDepartmentsTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
  }

  // ---------------- Instructors CRUD ----------------
  async function renderInstructorsTab(body) {
    const [instData, deptData] = await Promise.all([
      UI.api("/api/admin/instructors"),
      UI.api("/api/admin/departments"),
    ]);

    const deptOptions = (sel) =>
      (deptData.departments || [])
        .map((d) => `<option value="${d.dept_id}" ${d.dept_id === sel ? "selected" : ""}>${UI.esc(d.dept_name)}</option>`)
        .join("");

    const openInstModal = (existing = null) => {
      UI.openModal(
        existing ? `Edit Instructor #${existing.instructor_id}` : "Add New Instructor",
        `
          <div class="form-group"><label>Full Name</label><input name="full_name" required value="${UI.esc(existing?.full_name || "")}"></div>
          <div class="form-group"><label>Email</label><input name="email" type="email" required value="${UI.esc(existing?.email || "")}"></div>
          <div class="form-group"><label>Hire Date</label><input name="hire_date" type="date" value="${UI.esc(existing?.hire_date || "")}"></div>
          <div class="form-group"><label>Department</label><select name="dept_id" required>${deptOptions(existing?.dept_id)}</select></div>
        `,
        async (fd, close) => {
          const payload = Object.fromEntries(fd.entries());
          payload.dept_id = Number(payload.dept_id);
          if (existing) {
            await UI.api(`/api/admin/instructors/${existing.instructor_id}`, { method: "PUT", body: JSON.stringify(payload) });
            UI.toast("Instructor updated.", "success");
          } else {
            await UI.api("/api/admin/instructors", { method: "POST", body: JSON.stringify(payload) });
            UI.toast("Instructor created.", "success");
          }
          close();
          await renderInstructorsTab(body);
        }
      );
    };

    const rows = (instData.instructors || [])
      .map(
        (i) => `
      <tr>
        <td>#${i.instructor_id}</td>
        <td><strong>${UI.esc(i.full_name)}</strong><br><small class="muted">${UI.esc(i.email)}</small></td>
        <td>${UI.esc(i.dept_name)}</td>
        <td>${UI.esc(i.hire_date || "-")}</td>
        <td>${i.assigned_courses}</td>
        <td class="row-gap">
          <button class="btn btn-outline btn-sm edit-btn" data-id="${i.instructor_id}">Edit</button>
          <button class="btn btn-danger btn-sm del-btn" data-id="${i.instructor_id}">Delete</button>
        </td>
      </tr>`
      )
      .join("");

    body.innerHTML = `
      <div class="card-header">
        <div><h3>Instructors (${instData.instructors.length})</h3><p class="muted">Deleting an instructor triggers <code>ON DELETE SET NULL</code> on assigned courses.</p></div>
        <button id="add-inst-btn" class="btn btn-primary btn-sm">+ Add Instructor</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Instructor</th><th>Department</th><th>Hire Date</th><th>Courses</th><th>Actions</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;

    document.getElementById("add-inst-btn").onclick = () => openInstModal(null);
    body.querySelectorAll(".edit-btn").forEach((b) => {
      b.onclick = () => openInstModal(instData.instructors.find((x) => x.instructor_id === Number(b.dataset.id)));
    });
    body.querySelectorAll(".del-btn").forEach((b) => {
      b.onclick = async () => {
        if (!confirm("Delete this instructor? Assigned courses will remain with instructor = NULL.")) return;
        try {
          const res = await UI.api(`/api/admin/instructors/${b.dataset.id}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderInstructorsTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
  }

  // ---------------- Semesters CRUD ----------------
  async function renderSemestersTab(body) {
    const data = await UI.api("/api/admin/semesters");
    const openSemModal = (existing = null) => {
      UI.openModal(
        existing ? `Edit Semester ${existing.semester_name}` : "Add New Semester",
        `
          <div class="form-group"><label>Semester Name</label><input name="semester_name" required value="${UI.esc(existing?.semester_name || "")}" placeholder="e.g., Spring 2027"></div>
          <div class="form-group"><label>Start Date</label><input name="start_date" type="date" required value="${UI.esc(existing?.start_date || "")}"></div>
          <div class="form-group"><label>End Date (must be after Start Date)</label><input name="end_date" type="date" required value="${UI.esc(existing?.end_date || "")}"></div>
        `,
        async (fd, close) => {
          const payload = Object.fromEntries(fd.entries());
          if (existing) {
            await UI.api(`/api/admin/semesters/${existing.semester_id}`, { method: "PUT", body: JSON.stringify(payload) });
            UI.toast("Semester updated.", "success");
          } else {
            await UI.api("/api/admin/semesters", { method: "POST", body: JSON.stringify(payload) });
            UI.toast("Semester created.", "success");
          }
          close();
          await renderSemestersTab(body);
        }
      );
    };

    const rows = (data.semesters || [])
      .map(
        (s) => `
      <tr>
        <td>#${s.semester_id}</td>
        <td><strong>${UI.esc(s.semester_name)}</strong></td>
        <td>${UI.esc(s.start_date)}</td>
        <td>${UI.esc(s.end_date)}</td>
        <td>${s.enrollment_count}</td>
        <td>${s.registration_count}</td>
        <td class="row-gap">
          <button class="btn btn-outline btn-sm edit-btn" data-id="${s.semester_id}">Edit</button>
          <button class="btn btn-danger btn-sm del-btn" data-id="${s.semester_id}">Delete</button>
        </td>
      </tr>`
      )
      .join("");

    body.innerHTML = `
      <div class="card-header">
        <div><h3>Semesters (${data.semesters.length})</h3><p class="muted">Academic terms enforced by <code>CHECK (end_date &gt; start_date)</code>.</p></div>
        <button id="add-sem-btn" class="btn btn-primary btn-sm">+ Add Semester</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Name</th><th>Start</th><th>End</th><th>Enrollments</th><th>Registrations</th><th>Actions</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;

    document.getElementById("add-sem-btn").onclick = () => openSemModal(null);
    body.querySelectorAll(".edit-btn").forEach((b) => {
      b.onclick = () => openSemModal(data.semesters.find((x) => x.semester_id === Number(b.dataset.id)));
    });
    body.querySelectorAll(".del-btn").forEach((b) => {
      b.onclick = async () => {
        if (!confirm("Delete this semester?")) return;
        try {
          const res = await UI.api(`/api/admin/semesters/${b.dataset.id}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderSemestersTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
  }

  // ---------------- Enrollments CRUD ----------------
  async function renderEnrollmentsTab(body) {
    const [enrData, stData, semData] = await Promise.all([
      UI.api("/api/admin/enrollments"),
      UI.api("/api/admin/students"),
      UI.api("/api/admin/semesters"),
    ]);

    const openEnrollModal = () => {
      UI.openModal(
        "Enroll Student in Semester",
        `
          <div class="form-group"><label>Student</label>
            <select name="student_id" required>
              ${(stData.students || []).map((s) => `<option value="${s.student_id}">#${s.student_id} ${UI.esc(s.full_name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group"><label>Semester</label>
            <select name="semester_id" required>
              ${(semData.semesters || []).map((s) => `<option value="${s.semester_id}">${UI.esc(s.semester_name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group"><label>Enrollment Date</label><input name="enrollment_date" type="date" required value="${new Date().toISOString().slice(0, 10)}"></div>
          <div class="form-group"><label>Status</label>
            <select name="status"><option>Enrolled</option><option>Completed</option><option>Dropped</option></select>
          </div>
        `,
        async (fd, close) => {
          const payload = Object.fromEntries(fd.entries());
          payload.student_id = Number(payload.student_id);
          payload.semester_id = Number(payload.semester_id);
          await UI.api("/api/admin/enrollments", { method: "POST", body: JSON.stringify(payload) });
          UI.toast("Enrollment created.", "success");
          close();
          await renderEnrollmentsTab(body);
        }
      );
    };

    const rows = (enrData.enrollments || [])
      .map(
        (e) => `
      <tr>
        <td>#${e.enrollment_id}</td>
        <td><strong>${UI.esc(e.student_name)}</strong> <small class="muted">(#${e.student_id})</small></td>
        <td>${UI.esc(e.semester_name)}</td>
        <td>${UI.esc(e.enrollment_date)}</td>
        <td>${UI.statusBadge(e.status)}</td>
        <td>${e.course_count}</td>
        <td class="row-gap">
          <select class="enr-status-select" data-id="${e.enrollment_id}" style="width:auto;padding:0.25rem 0.5rem">
            ${["Enrolled", "Completed", "Dropped"].map((st) => `<option ${e.status === st ? "selected" : ""}>${st}</option>`).join("")}
          </select>
          <button class="btn btn-danger btn-sm del-btn" data-id="${e.enrollment_id}">Delete</button>
        </td>
      </tr>`
      )
      .join("");

    body.innerHTML = `
      <div class="card-header">
        <div><h3>Semester Enrollments (${enrData.enrollments.length})</h3><p class="muted">Student M:N Semester junction records.</p></div>
        <button id="add-enr-btn" class="btn btn-primary btn-sm">+ Enroll Student</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Student</th><th>Semester</th><th>Date</th><th>Status</th><th>Courses</th><th>Update / Delete</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;

    document.getElementById("add-enr-btn").onclick = openEnrollModal;
    body.querySelectorAll(".enr-status-select").forEach((sel) => {
      sel.onchange = async () => {
        try {
          const res = await UI.api(`/api/admin/enrollments/${sel.dataset.id}`, {
            method: "PUT",
            body: JSON.stringify({ status: sel.value }),
          });
          UI.toast(res.message, "success");
          await renderEnrollmentsTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
    body.querySelectorAll(".del-btn").forEach((b) => {
      b.onclick = async () => {
        if (!confirm("Delete this enrollment?")) return;
        try {
          const res = await UI.api(`/api/admin/enrollments/${b.dataset.id}`, { method: "DELETE" });
          UI.toast(res.message, "success");
          await renderEnrollmentsTab(body);
        } catch (err) {
          UI.toast(err.message, "error");
        }
      };
    });
  }

  // ---------------- Registrations Filter & Manage ----------------
  async function renderRegistrationsTab(body) {
    let filters = { semester_id: "", course_id: "", student_id: "", q: "" };
    const [semData, courseData, stData] = await Promise.all([
      UI.api("/api/admin/semesters"),
      UI.api("/api/admin/courses"),
      UI.api("/api/admin/students"),
    ]);

    async function loadRegs() {
      const p = new URLSearchParams();
      if (filters.semester_id) p.set("semester_id", filters.semester_id);
      if (filters.course_id) p.set("course_id", filters.course_id);
      if (filters.student_id) p.set("student_id", filters.student_id);
      if (filters.q) p.set("q", filters.q);

      const data = await UI.api(`/api/admin/registrations?${p.toString()}`);

      const rows = (data.registrations || [])
        .map(
          (r) => `
        <tr>
          <td>#${r.reg_id}</td>
          <td><strong>${UI.esc(r.student_name)}</strong> <small class="muted">(#${r.student_id})</small></td>
          <td><strong>${UI.esc(r.course_code)}</strong> &mdash; ${UI.esc(r.course_title)}</td>
          <td>${r.credit_hours}</td>
          <td>${UI.esc(r.semester_name)}</td>
          <td>${UI.esc(r.reg_date)}</td>
          <td>${r.marks !== null ? `${r.marks} (${UI.statusBadge(r.grade)})` : UI.statusBadge("In Progress")}</td>
          <td><button class="btn btn-danger btn-sm del-reg-btn" data-id="${r.reg_id}">Remove</button></td>
        </tr>`
        )
        .join("");

      body.innerHTML = `
        <div class="card-header">
          <div><h3>All Course Registrations (${data.registrations.length})</h3><p class="muted">Filter by semester, course, or student. Removing a registration cascades to its result.</p></div>
          <button id="admin-add-reg-btn" class="btn btn-primary btn-sm">+ Register Student</button>
        </div>

        <div class="filter-bar">
          <div class="form-group">
            <label>Semester</label>
            <select id="reg-f-sem">
              <option value="">All Semesters</option>
              ${(semData.semesters || []).map((s) => `<option value="${s.semester_id}" ${String(s.semester_id) === String(filters.semester_id) ? "selected" : ""}>${UI.esc(s.semester_name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group">
            <label>Course</label>
            <select id="reg-f-course">
              <option value="">All Courses</option>
              ${(courseData.courses || []).map((c) => `<option value="${c.course_id}" ${String(c.course_id) === String(filters.course_id) ? "selected" : ""}>${UI.esc(c.course_code)} - ${UI.esc(c.title)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group">
            <label>Student</label>
            <select id="reg-f-student">
              <option value="">All Students</option>
              ${(stData.students || []).map((s) => `<option value="${s.student_id}" ${String(s.student_id) === String(filters.student_id) ? "selected" : ""}>#${s.student_id} ${UI.esc(s.full_name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group">
            <label>Search</label>
            <input id="reg-f-q" type="text" value="${UI.esc(filters.q)}" placeholder="Name or course code...">
          </div>
          <div><button id="reg-f-apply" class="btn btn-secondary btn-block">Filter</button></div>
        </div>

        <div class="table-wrap">
          <table>
            <thead><tr><th>Reg ID</th><th>Student</th><th>Course</th><th>Cr</th><th>Semester</th><th>Date</th><th>Result</th><th>Action</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="8" class="muted">No registrations match your filters.</td></tr>`}</tbody>
          </table>
        </div>
      `;

      document.getElementById("reg-f-apply").onclick = () => {
        filters.semester_id = document.getElementById("reg-f-sem").value;
        filters.course_id = document.getElementById("reg-f-course").value;
        filters.student_id = document.getElementById("reg-f-student").value;
        filters.q = document.getElementById("reg-f-q").value.trim();
        loadRegs();
      };

      document.getElementById("admin-add-reg-btn").onclick = () => {
        UI.openModal(
          "Register Student for Course (Transactional)",
          `
            <div class="form-group"><label>Student</label>
              <select name="student_id" required>
                ${(stData.students || []).map((s) => `<option value="${s.student_id}">#${s.student_id} ${UI.esc(s.full_name)} (${UI.esc(s.status)})</option>`).join("")}
              </select>
            </div>
            <div class="form-group"><label>Course</label>
              <select name="course_id" required>
                ${(courseData.courses || []).map((c) => `<option value="${c.course_id}">${UI.esc(c.course_code)} - ${UI.esc(c.title)} (${c.credit_hours} cr)</option>`).join("")}
              </select>
            </div>
            <div class="form-group"><label>Semester</label>
              <select name="semester_id" required>
                ${(semData.semesters || []).map((s) => `<option value="${s.semester_id}">${UI.esc(s.semester_name)} (${UI.esc(s.start_date)} to ${UI.esc(s.end_date)})</option>`).join("")}
              </select>
            </div>
          `,
          async (fd, close) => {
            const payload = {
              student_id: Number(fd.get("student_id")),
              course_id: Number(fd.get("course_id")),
              semester_id: Number(fd.get("semester_id")),
            };
            const res = await UI.api("/api/admin/registrations", { method: "POST", body: JSON.stringify(payload) });
            UI.toast(res.message, "success");
            close();
            await loadRegs();
          }
        );
      };

      body.querySelectorAll(".del-reg-btn").forEach((b) => {
        b.onclick = async () => {
          if (!confirm(`Delete registration #${b.dataset.id}? Any linked result will cascade delete.`)) return;
          try {
            const res = await UI.api(`/api/admin/registrations/${b.dataset.id}`, { method: "DELETE" });
            UI.toast(res.message, "success");
            await loadRegs();
          } catch (err) {
            UI.toast(err.message, "error");
          }
        };
      });
    }

    await loadRegs();
  }

  // ---------------- Analytics & Reports ----------------
  async function renderReports(container) {
    destroyCharts();
    container.innerHTML = `<div class="card"><p class="muted">Running DBMS analytical queries &amp; views...</p></div>`;

    let semesterId = "";
    let minReg = 5;

    async function loadReports() {
      destroyCharts();
      const params = new URLSearchParams();
      if (semesterId) params.set("semester_id", semesterId);
      params.set("min_registrations", minReg);

      const [rep, semData] = await Promise.all([
        UI.api(`/api/admin/reports?${params.toString()}`),
        UI.api("/api/admin/semesters"),
      ]);

      const semOptions =
        `<option value="">All Semesters</option>` +
        (semData.semesters || [])
          .map((s) => `<option value="${s.semester_id}" ${String(s.semester_id) === String(semesterId) ? "selected" : ""}>${UI.esc(s.semester_name)}</option>`)
          .join("");

      container.innerHTML = `
        <div class="stack-lg">
          <div class="card">
            <div class="row-between">
              <div>
                <h3>DBMS Analytics &amp; Reports</h3>
                <p class="muted">Powered by SQL Views, <code>GROUP BY</code>, <code>HAVING</code>, <code>LEFT/RIGHT JOIN</code>, and subqueries.</p>
              </div>
              <div class="row-gap">
                <select id="rep-sem-filter" style="width:auto;min-width:180px">${semOptions}</select>
                <label class="muted">HAVING &ge;</label>
                <input id="rep-having-input" type="number" min="1" max="50" value="${minReg}" style="width:72px">
                <button id="rep-apply-btn" class="btn btn-secondary btn-sm">Refresh</button>
              </div>
            </div>
          </div>

          <div class="grid-2">
            <div class="card">
              <h3>Registrations per Course</h3>
              <p class="muted"><code>LEFT JOIN</code> + <code>GROUP BY course_id</code></p>
              <div class="chart-box"><canvas id="chart-courses"></canvas></div>
            </div>
            <div class="card">
              <h3>Department Overview (<code>v_department_overview</code>)</h3>
              <p class="muted">Correlated scalar subqueries per department</p>
              <div class="chart-box"><canvas id="chart-depts"></canvas></div>
            </div>
          </div>

          <div class="grid-2">
            <div class="card">
              <h3>Grade Distribution (<code>v_student_results</code>)</h3>
              <p class="muted">3NF derived grades aggregated via SQL View</p>
              <div class="chart-box"><canvas id="chart-grades"></canvas></div>
            </div>

            <div class="card">
              <h3>Popular Courses (<code>GROUP BY + HAVING &ge; ${rep.min_registrations}</code>)</h3>
              <div class="table-wrap">
                <table>
                  <thead><tr><th>Code</th><th>Title</th><th>Dept</th><th>Total</th></tr></thead>
                  <tbody>
                    ${(rep.popular_courses || []).map((c) => `<tr><td><strong>${UI.esc(c.course_code)}</strong></td><td>${UI.esc(c.title)}</td><td>${UI.esc(c.dept_name)}</td><td><span class="badge badge-green">${c.total_registrations}</span></td></tr>`).join("") || `<tr><td colspan="4" class="muted">No courses meet threshold.</td></tr>`}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="grid-2">
            <div class="card">
              <h3>Top 5 Students by Average Marks</h3>
              <div class="table-wrap">
                <table>
                  <thead><tr><th>Student</th><th>Dept</th><th>Results</th><th>Avg Marks</th><th>GPA</th></tr></thead>
                  <tbody>
                    ${(rep.top_students || []).map((s) => `<tr><td><strong>${UI.esc(s.full_name)}</strong></td><td>${UI.esc(s.dept_name)}</td><td>${s.results_count}</td><td>${s.avg_marks}</td><td>${s.gpa ?? "-"}</td></tr>`).join("")}
                  </tbody>
                </table>
              </div>
            </div>

            <div class="card">
              <h3>Pass / Fail Summary per Course (Pass = 40)</h3>
              <div class="table-wrap">
                <table>
                  <thead><tr><th>Code</th><th>Passed</th><th>Failed</th><th>Avg Marks</th></tr></thead>
                  <tbody>
                    ${(rep.pass_fail_by_course || []).map((r) => `<tr><td><strong>${UI.esc(r.course_code)}</strong></td><td><span class="badge badge-green">${r.passed}</span></td><td><span class="badge ${r.failed > 0 ? "badge-red" : "badge-gray"}">${r.failed}</span></td><td>${r.avg_marks}</td></tr>`).join("")}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="grid-3">
            <div class="card">
              <h3>Unregistered Courses</h3>
              <p class="muted"><code>RIGHT JOIN ... WHERE reg_id IS NULL</code></p>
              <ul class="stack-sm" style="padding-left:1.1rem;margin:0">
                ${(rep.unregistered_courses || []).map((c) => `<li><strong>${UI.esc(c.course_code)}</strong> &mdash; ${UI.esc(c.title)}</li>`).join("") || `<li class="muted">None</li>`}
              </ul>
            </div>

            <div class="card">
              <h3>Unassigned Instructors</h3>
              <p class="muted"><code>WHERE instructor_id NOT IN (...)</code></p>
              <ul class="stack-sm" style="padding-left:1.1rem;margin:0">
                ${(rep.unassigned_instructors || []).map((i) => `<li><strong>${UI.esc(i.full_name)}</strong> <small class="muted">(${UI.esc(i.dept_name)})</small></li>`).join("") || `<li class="muted">None</li>`}
              </ul>
            </div>

            <div class="card">
              <h3>Enrolled Without Courses</h3>
              <p class="muted"><code>WHERE NOT EXISTS (...)</code></p>
              <ul class="stack-sm" style="padding-left:1.1rem;margin:0">
                ${(rep.enrolled_without_courses || []).map((e) => `<li><strong>${UI.esc(e.full_name)}</strong> &bull; ${UI.esc(e.semester_name)} (${UI.statusBadge(e.status)})</li>`).join("") || `<li class="muted">None</li>`}
              </ul>
            </div>
          </div>

          <div class="card">
            <h3>Trigger Audit Log (<code>registration_audit</code>)</h3>
            <p class="muted">Populated automatically by MySQL <code>AFTER INSERT</code> and <code>AFTER DELETE</code> triggers on <code>registration</code>.</p>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Audit ID</th><th>Action</th><th>Student</th><th>Course</th><th>Semester</th><th>Timestamp</th></tr></thead>
                <tbody>
                  ${(rep.audit_log || []).map((a) => `<tr><td>#${a.audit_id}</td><td>${UI.statusBadge(a.action_type)}</td><td>${UI.esc(a.student_name || "-")}</td><td>${UI.esc(a.course_code || "-")}</td><td>${UI.esc(a.semester_name || "-")}</td><td>${UI.esc(a.action_time)}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">No trigger audit events recorded yet. Register or drop a course to see live trigger rows.</td></tr>`}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;

      document.getElementById("rep-apply-btn").onclick = () => {
        semesterId = document.getElementById("rep-sem-filter").value;
        minReg = Number(document.getElementById("rep-having-input").value) || 5;
        loadReports();
      };

      if (window.Chart) {
        charts.push(
          new Chart(document.getElementById("chart-courses"), {
            type: "bar",
            data: {
              labels: (rep.course_enrollments || []).map((c) => c.course_code),
              datasets: [
                {
                  label: "Registrations",
                  data: (rep.course_enrollments || []).map((c) => c.total_registrations),
                  backgroundColor: "#2563eb",
                  borderRadius: 6,
                },
              ],
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
          })
        );

        charts.push(
          new Chart(document.getElementById("chart-depts"), {
            type: "bar",
            data: {
              labels: (rep.department_overview || []).map((d) => d.dept_name),
              datasets: [
                { label: "Students", data: (rep.department_overview || []).map((d) => d.students), backgroundColor: "#0d9488" },
                { label: "Instructors", data: (rep.department_overview || []).map((d) => d.instructors), backgroundColor: "#3b82f6" },
                { label: "Courses", data: (rep.department_overview || []).map((d) => d.courses), backgroundColor: "#f59e0b" },
              ],
            },
            options: { responsive: true, maintainAspectRatio: false },
          })
        );

        charts.push(
          new Chart(document.getElementById("chart-grades"), {
            type: "doughnut",
            data: {
              labels: (rep.grade_distribution || []).map((g) => g.grade),
              datasets: [
                {
                  data: (rep.grade_distribution || []).map((g) => g.total),
                  backgroundColor: ["#16a34a", "#22c55e", "#3b82f6", "#f59e0b", "#fb923c", "#dc2626"],
                },
              ],
            },
            options: { responsive: true, maintainAspectRatio: false },
          })
        );
      }
    }

    await loadReports();
  }

  return { renderManage, renderReports, destroyCharts };
})();
