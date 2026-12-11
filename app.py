from flask import Flask, render_template_string, request
from crud_manager import get_targets, load_devices, run_crud

app = Flask(__name__)

PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Netmiko CRUD Console</title>
  <style>
    :root {
      --bg: #f4f6fb;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --accent: #2563eb;
      --accent-hover: #1d4ed8;
      --term-bg: #0f172a;
      --term-text: #e2e8f0;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .wrap {
      max-width: 880px;
      margin: 36px auto;
      padding: 0 18px 48px;
    }
    .header {
      margin-bottom: 20px;
    }
    .header h1 {
      margin: 0 0 4px;
      font-size: 1.65rem;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    .header p {
      margin: 0;
      color: var(--muted);
      font-size: 0.95rem;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 22px;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
    }
    .grid-3 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 14px;
      margin-top: 16px;
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    label {
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--text);
    }
    select, input {
      width: 100%;
      padding: 10px 12px;
      font-size: 0.95rem;
      border: 1px solid var(--border);
      border-radius: 9px;
      background: #fff;
      color: var(--text);
    }
    select:focus, input:focus {
      outline: none;
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
    }
    .actions {
      margin-top: 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .hint {
      font-size: 0.85rem;
      color: var(--muted);
    }
    button {
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 9px;
      padding: 11px 22px;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover {
      background: var(--accent-hover);
    }
    .results {
      margin-top: 24px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .result-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    }
    .result-head {
      padding: 12px 18px;
      background: #f8fafc;
      border-bottom: 1px solid var(--border);
      font-weight: 700;
      font-size: 0.95rem;
    }
    pre {
      margin: 0;
      padding: 16px 18px;
      background: var(--term-bg);
      color: var(--term-text);
      font-family: Consolas, Monaco, monospace;
      font-size: 0.86rem;
      overflow-x: auto;
      white-space: pre-wrap;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <h1>Netmiko CRUD Console</h1>
      <p>R — Read &nbsp;|&nbsp; C — Create &nbsp;|&nbsp; U — Update &nbsp;|&nbsp; D — Delete</p>
    </div>

    <form class="card" method="post">
      <div class="grid-2">
        <div class="field">
          <label for="target">Target Router</label>
          <select id="target" name="target">
            <option value="all">All Routers</option>
            {% for d in devices %}
              <option value="{{ d.name }}">{{ d.name }} ({{ d.host }})</option>
            {% endfor %}
          </select>
        </div>

        <div class="field">
          <label for="action">CRUD Action</label>
          <select id="action" name="action">
            <option value="read_ip">[R] Read: Interface Brief</option>
            <option value="read_route">[R] Read: Routing Table</option>
            <option value="backup">[R] Read: Backup Config</option>
            <option value="create_loopback">[C] Create: Loopback (ID, IP, Mask)</option>
            <option value="create_route">[C] Create: Static Route (Prefix, Mask, Next-Hop)</option>
            <option value="update_desc">[U] Update: Description (Interface, Text)</option>
            <option value="update_state">[U] Update: Interface State (Interface, shutdown / no shutdown)</option>
            <option value="delete_loopback">[D] Delete: Loopback (ID)</option>
            <option value="delete_route">[D] Delete: Static Route (Prefix, Mask, Next-Hop)</option>
          </select>
        </div>
      </div>

      <div class="grid-3">
        <div class="field">
          <label for="v1">Field 1</label>
          <input id="v1" name="v1" placeholder="e.g. 10 or Ethernet0/1">
        </div>
        <div class="field">
          <label for="v2">Field 2</label>
          <input id="v2" name="v2" placeholder="e.g. 10.10.10.1 or no shutdown">
        </div>
        <div class="field">
          <label for="v3">Field 3</label>
          <input id="v3" name="v3" placeholder="e.g. 255.255.255.255 or next-hop">
        </div>
      </div>

      <div class="actions">
        <span class="hint">Read actions ignore Field 1–3; Create, Update, and Delete auto-save and verify.</span>
        <button type="submit">Run Action</button>
      </div>
    </form>

    {% if outputs %}
      <div class="results">
        {% for item in outputs %}
          <div class="result-card">
            <div class="result-head">{{ item.name }}</div>
            <pre>{{ item.text }}</pre>
          </div>
        {% endfor %}
      </div>
    {% endif %}
  </div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def home():
    devices = load_devices()
    outputs = []
    if request.method == "POST":
        targets = get_targets(devices, request.form.get("target", "all"))
        action = request.form.get("action", "read_ip")
        v1 = request.form.get("v1", "").strip()
        v2 = request.form.get("v2", "").strip()
        v3 = request.form.get("v3", "").strip()
        for dev in targets:
            outputs.append({"name": dev["name"], "text": run_crud(dev, action, v1, v2, v3)})
    return render_template_string(PAGE, devices=devices, outputs=outputs)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)