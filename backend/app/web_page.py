PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>yantra.ai</title>
<style>
body { font-family: Arial, sans-serif; max-width: 640px; margin: 40px auto; padding: 0 16px; color: #222; }
h1 { margin-bottom: 4px; }
button { padding: 8px 16px; margin-left: 8px; cursor: pointer; }
table { border-collapse: collapse; width: 100%; margin-top: 24px; }
td { border-bottom: 1px solid #ddd; padding: 10px 6px; }
td:last-child { text-align: right; font-weight: bold; }
.error { color: #b00020; margin-top: 16px; }
</style>
</head>
<body>
<h1>yantra.ai</h1>
<p>Upload your orders CSV to see your real profit and your wasted ad money.</p>
<input type="file" id="file" accept=".csv">
<button id="go">Calculate</button>
<p><a href="/sample-orders.csv">Download sample CSV</a></p>
<p id="error" class="error"></p>
<table id="result"></table>
<h3 id="loss-title"></h3>
<table id="loss"></table>
<h3 id="product-title"></h3>
<table id="product"></table>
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
    const tr = document.createElement("tr");
    const left = document.createElement("td");
    const right = document.createElement("td");
    left.textContent = item.order_id + " (" + item.fulfillment_status.toUpperCase() + ")";
    right.textContent = "-" + RUPEE + item.actual_profit.replace("-", "");
    tr.appendChild(left);
    tr.appendChild(right);
    lossTable.appendChild(tr);
  }
}
function showProducts(data) {
  const title = document.getElementById("product-title");
  const productTable = document.getElementById("product");
  title.textContent = "Profit by product";
  for (const item of data.product_report) {
    const tr = document.createElement("tr");
    const left = document.createElement("td");
    const right = document.createElement("td");
    left.textContent = item.product_name + " (" + item.orders + " orders, " + item.rto_orders + " RTO)";
    const sign = item.actual_profit.startsWith("-") ? "-" : "";
    right.textContent = sign + RUPEE + item.actual_profit.replace("-", "");
    tr.appendChild(left);
    tr.appendChild(right);
    productTable.appendChild(tr);
  }
}
document.getElementById("go").onclick = async () => {
  const err = document.getElementById("error");
  const table = document.getElementById("result");
  err.textContent = "";
  table.textContent = "";
  document.getElementById("loss").textContent = "";
  document.getElementById("loss-title").textContent = "";
  document.getElementById("product").textContent = "";
  document.getElementById("product-title").textContent = "";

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

  const data = await resp.json();
  if (!resp.ok) {
    err.textContent = typeof data.detail === "string" ? data.detail : "This file could not be read.";
    return;
  }

  showLosses(data);
  showProducts(data);
  for (const [label, getValue] of ROWS) {
    const tr = document.createElement("tr");
    const left = document.createElement("td");
    const right = document.createElement("td");
    left.textContent = label;
    right.textContent = getValue(data);
    tr.appendChild(left);
    tr.appendChild(right);
    table.appendChild(tr);
  }
};
</script>
</body>
</html>"""




