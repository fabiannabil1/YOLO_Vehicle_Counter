const apiBase = `${location.origin}/api/v1`;
const apiHealth = `${location.origin}/health`;
const wsProto = location.protocol === "https:" ? "wss" : "ws";
const wsUrl = `${wsProto}://${location.hostname}:8001/ws/live`;

const apiDot = document.getElementById("api-dot");
const apiStatus = document.getElementById("api-status");
const wsDot = document.getElementById("ws-dot");
const wsStatus = document.getElementById("ws-status");
const sourcesTable = document.getElementById("sources-table");
const jobsTable = document.getElementById("jobs-table");
const countsTable = document.getElementById("counts-table");
const eventsEl = document.getElementById("events");

let socket;

async function checkHealth() {
  try {
    const res = await fetch(apiHealth);
    if (res.ok) {
      apiDot.classList.add("ok");
      apiStatus.textContent = "online";
    }
  } catch (err) {
    apiDot.classList.remove("ok");
    apiStatus.textContent = "offline";
  }
}

function connectWs() {
  socket = new WebSocket(wsUrl);
  wsStatus.textContent = "connecting";
  socket.onopen = () => {
    wsDot.classList.add("ok");
    wsStatus.textContent = "online";
  };
  socket.onclose = () => {
    wsDot.classList.remove("ok");
    wsStatus.textContent = "offline";
    setTimeout(connectWs, 3000);
  };
  socket.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data);
      addEvent(payload);
    } catch {
      addEvent({ raw: event.data });
    }
  };
}

function tableHeader(columns) {
  const row = document.createElement("div");
  row.className = "table-row header";
  columns.forEach((col) => {
    const cell = document.createElement("div");
    cell.textContent = col;
    row.appendChild(cell);
  });
  return row;
}

function addEvent(payload) {
  const item = document.createElement("div");
  item.className = "event";
  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent = `${new Date().toLocaleTimeString()}`;
  const body = document.createElement("pre");
  body.textContent = JSON.stringify(payload, null, 2);
  item.appendChild(meta);
  item.appendChild(body);
  eventsEl.prepend(item);
  if (eventsEl.children.length > 50) {
    eventsEl.removeChild(eventsEl.lastChild);
  }
}

async function fetchSources() {
  sourcesTable.innerHTML = "";
  sourcesTable.appendChild(tableHeader(["Source", "Type", "Target FPS", "Status", "Actions"]));
  const res = await fetch(`${apiBase}/sources`);
  const data = await res.json();
  data.forEach((source) => {
    const row = document.createElement("div");
    row.className = "table-row";
    row.innerHTML = `
      <div>${source.name} (${source.id})</div>
      <div>${source.type}</div>
      <div>${source.target_fps || "-"}</div>
      <div>${source.enabled ? "enabled" : "disabled"}</div>
      <div class="actions">
        <button class="btn primary" data-action="start" data-id="${source.id}">Start</button>
      </div>
    `;
    sourcesTable.appendChild(row);
  });
}

async function fetchJobs() {
  jobsTable.innerHTML = "";
  jobsTable.appendChild(tableHeader(["Job ID", "Source", "Status", "Updated", "Actions"]));
  const res = await fetch(`${apiBase}/jobs`);
  const data = await res.json();
  data.forEach((job) => {
    const updated = job.last_seen_at ? new Date(job.last_seen_at).toLocaleString() : "-";
    const row = document.createElement("div");
    row.className = "table-row";
    row.innerHTML = `
      <div>${job.id}</div>
      <div>${job.source_id}</div>
      <div>${job.status}</div>
      <div>${updated}</div>
      <div class="actions">
        <button class="btn" data-action="stop" data-id="${job.id}">Stop</button>
      </div>
    `;
    jobsTable.appendChild(row);
  });
}

async function fetchCounts() {
  countsTable.innerHTML = "";
  countsTable.appendChild(tableHeader(["Bucket", "Source", "Class", "Event", "Count"]));
  const sources = await fetch(`${apiBase}/sources`).then((r) => r.json());
  if (!sources.length) return;
  const sourceId = sources[0].id;
  const end = new Date();
  const start = new Date(end.getTime() - 15 * 60 * 1000);
  const res = await fetch(`${apiBase}/stats/counts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source_id: sourceId, start: start.toISOString(), end: end.toISOString() })
  });
  const data = await res.json();
  data.forEach((rowData) => {
    const row = document.createElement("div");
    row.className = "table-row";
    row.innerHTML = `
      <div>${new Date(rowData.bucket_ts).toLocaleTimeString()}</div>
      <div>${rowData.source_id}</div>
      <div>${rowData.class_name}</div>
      <div>${rowData.event_type}${rowData.direction ? " / " + rowData.direction : ""}</div>
      <div>${rowData.count}</div>
    `;
    countsTable.appendChild(row);
  });
}

async function startJob(sourceId) {
  await fetch(`${apiBase}/jobs/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source_id: sourceId })
  });
  await fetchJobs();
}

async function stopJob(jobId) {
  await fetch(`${apiBase}/jobs/${jobId}/stop`, { method: "POST" });
  await fetchJobs();
}

function bindActions() {
  document.getElementById("refresh-sources").addEventListener("click", fetchSources);
  document.getElementById("refresh-jobs").addEventListener("click", fetchJobs);
  document.getElementById("refresh-counts").addEventListener("click", fetchCounts);
  document.getElementById("clear-events").addEventListener("click", () => {
    eventsEl.innerHTML = "";
  });

  document.body.addEventListener("click", (event) => {
    const btn = event.target.closest("button");
    if (!btn) return;
    const action = btn.dataset.action;
    const id = btn.dataset.id;
    if (action === "start") startJob(id);
    if (action === "stop") stopJob(id);
  });
}

async function init() {
  await checkHealth();
  connectWs();
  bindActions();
  await fetchSources();
  await fetchJobs();
  await fetchCounts();
}

init();
