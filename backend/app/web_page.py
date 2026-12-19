PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>yantra.ai</title>
<style>
body { font-family: Arial, sans-serif; max-width: 640px; margin: 40px auto; padding: 0 16px; color: #222; }
[hidden] { display: none !important; }
h1 { margin-bottom: 4px; }
button { padding: 8px 16px; margin-left: 8px; cursor: pointer; }
input[type=email], input[type=password] { padding: 8px; width: 280px; max-width: 100%; }
table { border-collapse: collapse; width: 100%; margin-top: 12px; }
td { border-bottom: 1px solid #ddd; padding: 10px 6px; }
td:last-child { text-align: right; font-weight: bold; }
.error { color: #b00020; margin-top: 16px; }
.view { padding: 4px 10px; margin: 0; }
</style>
</head>
<body>
<h1>yantra.ai</h1>

<div id="auth-panel" hidden>
<p>Log in or create an account to see your real profit and your wasted ad money.</p>
<p><input type="email" id="email" placeholder="Email" autocomplete="username"></p>
<p><input type="password" id="password" placeholder="Password (at least 8 characters)" autocomplete="current-password"></p>
<p><button id="login-btn" style="margin-left:0">Log in</button><button id="signup-btn">Sign up</button></p>
<p id="auth-error" class="error"></p>
</div>

<div id="app-panel" hidden>
<p><span id="who"></span><button id="logout-btn">Log out</button></p>
<p>Upload your orders CSV to see your real profit and your wasted ad money.</p>
<input type="file" id="file" accept=".csv">
<button id="go">Calculate</button>
<p><a href="/sample-orders.csv">Download sample CSV</a></p>
<p id="error" class="error"></p>
<h3 id="result-title"></h3>
<table id="result"></table>
<h3 id="loss-title"></h3>
<table id="loss"></table>
<h3 id="product-title"></h3>
<table id="product"></table>
<h3>My uploads</h3>
<p id="uploads-empty"></p>
<table id="uploads"></table>
</div>

<script>
const RUPEE = "\u20B9";
const ROWS = [
  ["Total orders", d => d.summary.order_count],
  ["Delivered orders", d => d.summary.delivered_count],
  ["RTO orders", d => d.summary.rto_count],
  ["Revenue", d => RUPEE + d.summary.total_revenue],
  ["Total cost", d => RUPEE + d.summary.total_cost],
  ["Actual profit", d => RUPEE + d.summary.total_profit],
  ["Total ad spend", d => RUPEE + d.ad_waste.total_ad_spend],
  ["Ad spend wasted on RTO", d => RUPEE + d.ad_waste.ad_spend_on_rto_orders],
  ["Ad waste", d => d.ad_waste.ad_waste_percent + "%"],
  ["Reported ROAS (before RTO and refunds)", d => d.efficiency.reported_roas],
  ["Real ROAS (after RTO and refunds)", d => d.efficiency.real_roas],
  ["Profit margin", d => d.efficiency.profit_margin_percent + "%"]
];

function show(id, visible) {
  document.getElementById(id).hidden = !visible;
}

function addRow(table, leftText, rightText) {
  const tr = document.createElement("tr");
  const left = document.createElement("td");
  const right = document.createElement("td");
  left.textContent = leftText;
  right.textContent = rightText;
  tr.appendChild(left);
  tr.appendChild(right);
  table.appendChild(tr);
}

function money(text) {
  const sign = text.startsWith("-") ? "-" : "";
  return sign + RUPEE + text.replace("-", "");
}

function clearResults() {
  document.getElementById("error").textContent = "";
  document.getElementById("result-title").textContent = "";
  document.getElementById("result").textContent = "";
  document.getElementById("loss-title").textContent = "";
  document.getElementById("loss").textContent = "";
  document.getElementById("product-title").textContent = "";
  document.getElementById("product").textContent = "";
}

function showAuth(message) {
  clearResults();
  document.getElementById("uploads").textContent = "";
  document.getElementById("uploads-empty").textContent = "";
  document.getElementById("who").textContent = "";
  show("auth-panel", true);
  show("app-panel", false);
  document.getElementById("auth-error").textContent = message;
}

function showApp(email) {
  document.getElementById("who").textContent = "Logged in as " + email;
  document.getElementById("auth-error").textContent = "";
  document.getElementById("password").value = "";
  show("auth-panel", false);
  show("app-panel", true);
  loadUploads();
}

async function checkLogin() {
  let resp;
  try {
    resp = await fetch("/me");
  } catch (e) {
    showAuth("Could not reach the server.");
    return;
  }
  if (resp.ok) {
    const me = await resp.json();
    showApp(me.email);
  } else {
    showAuth("");
  }
}

async function sendCredentials(path) {
  const authError = document.getElementById("auth-error");
  authError.textContent = "";
  const payload = {
    email: document.getElementById("email").value,
    password: document.getElementById("password").value
  };
  let resp;
  try {
    resp = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  } catch (e) {
    authError.textContent = "Could not reach the server.";
    return;
  }
  const data = await resp.json();
  if (!resp.ok) {
    authError.textContent = typeof data.detail === "string" ? data.detail : "Please check your email and password.";
    return;
  }
  showApp(data.email);
}

async function logOut() {
  try {
    await fetch("/logout", { method: "POST" });
  } catch (e) {
  }
  showAuth("");
}

function showLosses(data) {
  const title = document.getElementById("loss-title");
  const lossTable = document.getElementById("loss");
  const losses = data.loss_making_orders;
  if (losses.length === 0) {
    title.textContent = "No loss-making orders";
    return;
  }
  title.textContent = "Loss-making orders (" + losses.length + ")";
  for (const item of losses) {
    addRow(lossTable, item.order_id + " (" + item.fulfillment_status.toUpperCase() + ")", money(item.actual_profit));
  }
}

function showProducts(data) {
  const title = document.getElementById("product-title");
  const productTable = document.getElementById("product");
  title.textContent = "Profit by product";
  for (const item of data.product_report) {
    addRow(productTable, item.product_name + " (" + item.orders + " orders, " + item.rto_orders + " RTO)", money(item.actual_profit));
  }
}

function showResult(data) {
  clearResults();
  if (data.filename) {
    document.getElementById("result-title").textContent = "Results for " + data.filename;
  }
  const table = document.getElementById("result");
  for (const [label, getValue] of ROWS) {
    addRow(table, label, getValue(data));
  }
  showLosses(data);
  showProducts(data);
}

async function loadUploads() {
  const table = document.getElementById("uploads");
  const empty = document.getElementById("uploads-empty");
  table.textContent = "";
  empty.textContent = "";
  let resp;
  try {
    resp = await fetch("/uploads");
  } catch (e) {
    empty.textContent = "Could not load your uploads.";
    return;
  }
  if (resp.status === 401) {
    showAuth("Please log in again.");
    return;
  }
  if (!resp.ok) {
    empty.textContent = "Could not load your uploads.";
    return;
  }
  const items = await resp.json();
  if (items.length === 0) {
    empty.textContent = "No uploads yet.";
    return;
  }
  for (const item of items) {
    const tr = document.createElement("tr");
    const left = document.createElement("td");
    const right = document.createElement("td");
    left.textContent = item.filename + " (" + item.order_count + " orders) - " + new Date(item.created_at + "Z").toLocaleString();
    const button = document.createElement("button");
    button.className = "view";
    button.textContent = "View";
    button.onclick = () => openUpload(item.id);
    right.appendChild(button);
    tr.appendChild(left);
    tr.appendChild(right);
    table.appendChild(tr);
  }
}

async function openUpload(id) {
  clearResults();
  const err = document.getElementById("error");
  let resp;
  try {
    resp = await fetch("/uploads/" + id);
  } catch (e) {
    err.textContent = "Could not reach the server.";
    return;
  }
  if (resp.status === 401) {
    showAuth("Please log in again.");
    return;
  }
  const data = await resp.json();
  if (!resp.ok) {
    err.textContent = typeof data.detail === "string" ? data.detail : "This upload could not be opened.";
    return;
  }
  showResult(data);
  window.scrollTo(0, 0);
}

document.getElementById("login-btn").onclick = () => sendCredentials("/login");
document.getElementById("signup-btn").onclick = () => sendCredentials("/signup");
document.getElementById("logout-btn").onclick = () => logOut();
document.getElementById("password").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    sendCredentials("/login");
  }
});

document.getElementById("go").onclick = async () => {
  clearResults();
  const err = document.getElementById("error");

  const file = document.getElementById("file").files[0];
  if (!file) {
    err.textContent = "Please choose a CSV file first.";
    return;
  }

  const body = new FormData();
  body.append("file", file);

  let resp;
  try {
    resp = await fetch("/upload-orders-csv", { method: "POST", body: body });
  } catch (e) {
    err.textContent = "Could not reach the server.";
    return;
  }
  if (resp.status === 401) {
    showAuth("Please log in again.");
    return;
  }

  const data = await resp.json();
  if (!resp.ok) {
    err.textContent = typeof data.detail === "string" ? data.detail : "This file could not be read.";
    return;
  }

  data.filename = file.name;
  showResult(data);
  loadUploads();
};

checkLogin();
</script>
</body>
</html>"""
