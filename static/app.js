"use strict";

const page = document.body.dataset.page;
const params = new URLSearchParams(location.search);
const days = Number(params.get("days") || "30");
const memberId = params.get("id");

const rangeLabel = document.querySelector("#range-label");
if (rangeLabel) {
  rangeLabel.textContent = String(days);
}

document.querySelectorAll("[data-days]").forEach((link) => {
  const value = Number(link.dataset.days);
  link.classList.toggle("active", value === days);
  const query = new URLSearchParams({ days: String(value) });
  if (memberId) {
    query.set("id", memberId);
  }
  link.href = `${location.pathname}?${query.toString()}`;
});

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

async function getJSON(path) {
  const response = await fetch(path);
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (body && body.detail && body.detail.error) {
        message = body.detail.error;
      }
    } catch (error) {
      // Keep the status message.
    }
    throw new Error(message);
  }
  return response.json();
}

function showError(error) {
  const box = document.querySelector("#page-error");
  if (!box) {
    return;
  }
  box.hidden = false;
  box.textContent = `Could not load data: ${error.message}`;
}

function number(value) {
  return Number(value).toLocaleString();
}

function fillTable(body, rows, columns = 2) {
  body.replaceChildren();
  if (rows.length === 0) {
    const tr = el("tr");
    const td = el("td", "muted", "No data for this range.");
    td.colSpan = columns;
    tr.append(td);
    body.append(tr);
    return;
  }
  for (const row of rows) {
    body.append(row);
  }
}

function renderDaily(canvasId, daily) {
  const canvas = document.querySelector(canvasId);
  if (!canvas) {
    return;
  }
  new Chart(canvas, {
    type: "line",
    data: {
      labels: daily.map((item) => item.date),
      datasets: [
        {
          data: daily.map((item) => item.count),
          borderColor: "#2563eb",
          backgroundColor: "rgba(37, 99, 235, 0.12)",
          fill: true,
          tension: 0.3,
          pointRadius: 2,
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { precision: 0 } },
        x: { ticks: { maxTicksLimit: 12 } },
      },
    },
  });
}

function renderHeatmap(hourly) {
  const grid = document.querySelector("#heatmap");
  if (!grid) {
    return;
  }
  const counts = new Map(hourly.map((cell) => [`${cell.weekday}-${cell.hour}`, cell.count]));
  const max = Math.max(1, ...hourly.map((cell) => cell.count));
  const names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  grid.replaceChildren();
  for (let weekday = 0; weekday < 7; weekday += 1) {
    grid.append(el("div", "heatmap-label", names[weekday]));
    for (let hour = 0; hour < 24; hour += 1) {
      const count = counts.get(`${weekday}-${hour}`) || 0;
      const cell = el("div", "heatmap-cell");
      cell.title = `${names[weekday]} ${String(hour).padStart(2, "0")}:00 UTC — ${count} messages`;
      if (count > 0) {
        cell.style.backgroundColor = `rgba(37, 99, 235, ${0.12 + 0.88 * (count / max)})`;
      }
      grid.append(cell);
    }
  }
}

function renderUsers(users) {
  const body = document.querySelector("#top-users-body");
  const rows = users.map((user) => {
    const tr = el("tr");
    const nameCell = el("td");
    const link = el("a", "", user.name);
    link.href = `/member?id=${encodeURIComponent(user.user_id)}&days=${days}`;
    nameCell.append(link);
    tr.append(nameCell);
    tr.append(el("td", "num", number(user.count)));
    return tr;
  });
  fillTable(body, rows);
}

function renderChannels(channels) {
  const body = document.querySelector("#top-channels-body");
  const rows = channels.map((channel) => {
    const tr = el("tr");
    tr.append(el("td", "", channel.name));
    tr.append(el("td", "num", number(channel.count)));
    return tr;
  });
  fillTable(body, rows);
}

async function initOverview() {
  const data = await getJSON(`/api/overview?days=${days}`);
  document.querySelector("#stat-messages").textContent = number(data.total_messages);
  document.querySelector("#stat-users").textContent = number(data.active_users);
  document.querySelector("#stat-channels").textContent = number(data.active_channels);
  document.querySelector("#stat-length").textContent = `${Math.round(data.avg_length)} chars`;
  renderDaily("#daily-chart", data.daily);
  renderUsers(data.top_users);
  renderChannels(data.top_channels);
  renderHeatmap(data.hourly);
}

function renderCollaboration(collaboration) {
  const container = document.querySelector("#collab");
  const items = [
    ["Replies received", collaboration.replies_received],
    ["Mentions sent", collaboration.mentions_sent],
    ["Mentions received", collaboration.mentions_received],
    ["Reciprocity", `${Math.round(collaboration.reciprocity * 100)}%`],
  ];
  container.replaceChildren();
  for (const [label, value] of items) {
    const block = el("div");
    block.append(el("div", "muted", label));
    block.append(el("div", "value", String(value)));
    container.append(block);
  }
}

function renderMemberChannels(channels) {
  const body = document.querySelector("#channels-body");
  const rows = channels.map((channel) => {
    const tr = el("tr");
    tr.append(el("td", "", channel.name));
    tr.append(el("td", "num", number(channel.count)));
    return tr;
  });
  fillTable(body, rows);
}

function renderScores(scores) {
  const container = document.querySelector("#scores");
  container.replaceChildren();
  if (scores.length === 0) {
    container.append(
      el("p", "empty", "No evaluation scores yet. Run `uv run discord-analytics-eval`.")
    );
    return;
  }
  for (const item of scores) {
    const card = el("article", "card");
    card.append(el("h3", "", item.variable));
    card.append(el("p", "score", `${item.score} / 5`));
    card.append(el("p", "badge", item.model));
    if (item.rationale) {
      card.append(el("p", "", item.rationale));
    }
    if (item.evidence.length > 0) {
      const list = el("ul", "evidence");
      for (const evidence of item.evidence) {
        const li = el("li");
        const when = new Date(evidence.created_at).toLocaleString();
        li.append(el("span", "muted", `${evidence.channel_name} · ${when} — `));
        li.append(document.createTextNode(evidence.snippet));
        list.append(li);
      }
      card.append(list);
    }
    container.append(card);
  }
}

async function initMember() {
  if (!memberId) {
    throw new Error("No member id in the URL.");
  }
  const data = await getJSON(`/api/member/${encodeURIComponent(memberId)}?days=${days}`);
  document.querySelector("#member-name").textContent = data.name;
  document.querySelector("#stat-messages").textContent = number(data.total_messages);
  document.querySelector("#stat-collaborators").textContent = number(
    data.collaboration.collaborators
  );
  document.querySelector("#stat-replies").textContent = number(data.collaboration.replies_sent);
  document.querySelector("#stat-betweenness").textContent =
    data.collaboration.betweenness.toFixed(2);
  renderDaily("#daily-chart", data.daily);
  renderCollaboration(data.collaboration);
  renderMemberChannels(data.channels);
  renderScores(data.scores);
}

function renderGraph(data) {
  const container = document.querySelector("#graph");
  if (data.nodes.length === 0) {
    container.append(el("p", "empty", "No collaboration data for this range."));
    return;
  }
  const elements = [
    ...data.nodes.map((node) => ({
      data: {
        id: node.id,
        label: node.name,
        size: 18 + Math.sqrt(node.messages) * 3,
      },
    })),
    ...data.edges.map((edge) => ({
      data: {
        id: `${edge.source}-${edge.target}`,
        source: edge.source,
        target: edge.target,
        weight: edge.weight,
      },
    })),
  ];
  cytoscape({
    container,
    elements,
    style: [
      {
        selector: "node",
        style: {
          label: "data(label)",
          "font-size": 10,
          "background-color": "#2563eb",
          width: "data(size)",
          height: "data(size)",
          color: "#1b2430",
          "text-valign": "bottom",
          "text-margin-y": 4,
        },
      },
      {
        selector: "edge",
        style: {
          width: "mapData(weight, 1, 20, 1, 6)",
          "line-color": "#cbd5e1",
          "curve-style": "bezier",
        },
      },
    ],
    layout: { name: "cose", animate: false, padding: 30 },
  }).on("tap", "node", (event) => {
    const id = event.target.id();
    location.href = `/member?id=${encodeURIComponent(id)}&days=${days}`;
  });
}

function renderConnectors(nodes) {
  const body = document.querySelector("#connectors-body");
  const sorted = [...nodes].sort((a, b) => b.betweenness - a.betweenness).slice(0, 10);
  const rows = sorted.map((node) => {
    const tr = el("tr");
    const nameCell = el("td");
    const link = el("a", "", node.name);
    link.href = `/member?id=${encodeURIComponent(node.id)}&days=${days}`;
    nameCell.append(link);
    tr.append(nameCell);
    tr.append(el("td", "num", number(node.messages)));
    tr.append(el("td", "num", number(node.collaborators)));
    tr.append(el("td", "num", node.betweenness.toFixed(2)));
    return tr;
  });
  fillTable(body, rows, 4);
}

async function initNetwork() {
  const data = await getJSON(`/api/network?days=${days}`);
  renderGraph(data);
  renderConnectors(data.nodes);
}

const initializers = {
  overview: initOverview,
  member: initMember,
  network: initNetwork,
};

const initialize = initializers[page];
if (initialize) {
  initialize().catch(showError);
}
