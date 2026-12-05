/* Shared Fetch API wrapper, DOM utilities, Toast, and Modal helpers */

const UI = (() => {
  const esc = (val) => {
    if (val === null || val === undefined) return "";
    return String(val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  };

  async function api(url, options = {}) {
    const cfg = {
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    };
    const res = await fetch(url, cfg);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.error || `Request failed (${res.status})`);
      err.status = res.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  function toast(message, type = "info") {
    const box = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = `toast toast-${type}`;
    el.textContent = message;
    box.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function statusBadge(status) {
    const s = String(status || "").toLowerCase();
    if (["active", "enrolled", "completed", "a+", "a", "register"].includes(s)) {
      return `<span class="badge badge-green">${esc(status)}</span>`;
    }
    if (["b", "c"].includes(s)) {
      return `<span class="badge badge-blue">${esc(status)}</span>`;
    }
    if (["d", "in progress", "not graded"].includes(s)) {
      return `<span class="badge badge-amber">${esc(status)}</span>`;
    }
    if (["suspended", "dropped", "f", "drop"].includes(s)) {
      return `<span class="badge badge-red">${esc(status)}</span>`;
    }
    return `<span class="badge badge-gray">${esc(status)}</span>`;
  }

  function openModal(title, fieldsHtml, onSubmit) {
    const backdrop = document.getElementById("modal-backdrop");
    const titleEl = document.getElementById("modal-title");
    const formEl = document.getElementById("modal-form");

    titleEl.textContent = title;
    formEl.innerHTML = `
      ${fieldsHtml}
      <div class="row-between" style="margin-top:0.5rem">
        <button type="button" class="btn btn-outline" id="modal-cancel-btn">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Changes</button>
      </div>
    `;
    backdrop.classList.remove("hidden");

    const close = () => backdrop.classList.add("hidden");
    document.getElementById("modal-cancel-btn").onclick = close;
    document.getElementById("modal-close").onclick = close;

    formEl.onsubmit = async (e) => {
      e.preventDefault();
      try {
        await onSubmit(new FormData(formEl), close);
      } catch (err) {
        toast(err.message, "error");
      }
    };
  }

  function closeModal() {
    document.getElementById("modal-backdrop").classList.add("hidden");
  }

  return { esc, api, toast, statusBadge, openModal, closeModal };
})();
