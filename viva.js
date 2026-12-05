/* SQL Queries Used & Live Schema Inspector (for DBMS Viva Presentation) */

const VivaModule = (() => {
  async function render(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading DBMS viva catalog...</p></div>`;
    const data = await UI.api("/api/docs/queries");

    const queryCards = (data.queries || [])
      .map(
        (q) => `
      <div class="card">
        <div class="row-between">
          <div>
            <span class="badge badge-blue">${UI.esc(q.id)}</span>
            <h3 style="margin-top:0.4rem">${UI.esc(q.title)}</h3>
            <p class="muted"><strong>DBMS Concept:</strong> ${UI.esc(q.concept)} &bull; <strong>Endpoint:</strong> <code>${UI.esc(q.used_in)}</code></p>
          </div>
          <button type="button" class="btn btn-outline btn-sm copy-sql-btn" data-sql="${UI.esc(q.sql)}">Copy SQL</button>
        </div>
        <p>${UI.esc(q.explanation)}</p>
        <pre class="sql-block">${UI.esc(q.sql)}</pre>
      </div>`
      )
      .join("");

    const schemaRows = (data.schema_objects || [])
      .map(
        (t) => `
      <tr>
        <td><strong>${UI.esc(t.TABLE_NAME)}</strong></td>
        <td>${UI.statusBadge(t.TABLE_TYPE)}</td>
        <td>${UI.esc(t.ENGINE || "-")}</td>
        <td>${t.TABLE_ROWS !== null ? t.TABLE_ROWS : "-"}</td>
      </tr>`
      )
      .join("");

    const indexRows = (data.indexes || [])
      .map(
        (ix) => `
      <tr>
        <td>${UI.esc(ix.TABLE_NAME)}</td>
        <td><code>${UI.esc(ix.INDEX_NAME)}</code></td>
        <td>${UI.esc(ix.COLUMN_NAME)}</td>
        <td>${ix.NON_UNIQUE === 0 ? "Unique" : "Non-Unique"}</td>
      </tr>`
      )
      .join("");

    container.innerHTML = `
      <div class="stack-lg">
        <div class="card">
          <h3>SQL Queries Used in This Application (Viva Guide)</h3>
          <p class="muted">Live reference of parameterized queries, ACID transactions, row locks, triggers, stored procedures, and views powering the portal.</p>
        </div>

        ${queryCards}

        <div class="grid-2">
          <div class="card">
            <h3>Live Schema Objects (<code>information_schema.TABLES</code>)</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Name</th><th>Type</th><th>Engine</th><th>Est. Rows</th></tr></thead>
                <tbody>${schemaRows}</tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <h3>Database Indexes (<code>information_schema.STATISTICS</code>)</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Table</th><th>Index Name</th><th>Column</th><th>Uniqueness</th></tr></thead>
                <tbody>${indexRows}</tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    `;

    container.querySelectorAll(".copy-sql-btn").forEach((btn) => {
      btn.onclick = async () => {
        try {
          await navigator.clipboard.writeText(btn.dataset.sql);
          UI.toast("SQL copied to clipboard.", "success");
        } catch {
          UI.toast("Could not copy automatically.", "info");
        }
      };
    });
  }

  return { render };
})();
