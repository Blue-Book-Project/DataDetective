"""
reporter.py — HTML Report Generator
Builds a fully self-contained, styled HTML report from all analysis results.
Charts are embedded as base64 PNGs — no external files required.
"""

from jinja2 import Template

REPORT_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>DataDetective Report — {{ filename }}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
  :root {
    --bg: #0f1117; --surface: #161b27; --surface2: #1e2533;
    --accent: #6366f1; --accent2: #818cf8;
    --text: #e2e8f0; --muted: #94a3b8; --border: #2d3748;
    --red: #ef4444; --yellow: #f59e0b; --green: #22c55e; --blue: #3b82f6;
  }
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); padding:2rem; line-height:1.6; }
  h1 { font-size:2rem; font-weight:700; background:linear-gradient(135deg,#6366f1,#a78bfa,#60a5fa); -webkit-background-clip:text; -webkit-text-fill-color:transparent; margin-bottom:.25rem; }
  h2 { font-size:1.25rem; font-weight:600; color:var(--accent2); margin:2rem 0 1rem; border-left:3px solid var(--accent); padding-left:.75rem; }
  h3 { font-size:1rem; font-weight:600; color:var(--text); margin-bottom:.5rem; }
  .subtitle { color:var(--muted); font-size:.9rem; margin-bottom:2rem; }
  .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:1rem; margin-bottom:2rem; }
  .card { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:1.25rem; text-align:center; }
  .card .value { font-size:1.75rem; font-weight:700; color:var(--accent2); }
  .card .label { font-size:.8rem; color:var(--muted); margin-top:.25rem; }
  .anomaly { display:flex; align-items:flex-start; gap:.75rem; background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:1rem; margin-bottom:.75rem; }
  .badge { font-size:.7rem; font-weight:600; padding:.2rem .6rem; border-radius:999px; white-space:nowrap; }
  .badge.high { background:#7f1d1d; color:#fca5a5; }
  .badge.medium { background:#78350f; color:#fcd34d; }
  .badge.low { background:#1e3a5f; color:#93c5fd; }
  .anomaly-text { font-size:.875rem; color:var(--text); }
  .anomaly-col { font-size:.75rem; color:var(--muted); margin-top:.25rem; }
  .chart-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(480px,1fr)); gap:1.5rem; margin:1rem 0; }
  .chart-card { background:var(--surface); border:1px solid var(--border); border-radius:12px; overflow:hidden; }
  .chart-card img { width:100%; display:block; }
  .chart-title { padding:.75rem 1rem; font-size:.85rem; font-weight:600; color:var(--muted); background:var(--surface2); }
  .summary { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:1.5rem; white-space:pre-line; font-size:.9rem; line-height:1.9; }
  .col-table { width:100%; border-collapse:collapse; font-size:.85rem; }
  .col-table th { background:var(--surface2); color:var(--muted); padding:.6rem 1rem; text-align:left; font-weight:500; }
  .col-table td { padding:.6rem 1rem; border-top:1px solid var(--border); }
  .col-table tr:hover td { background:var(--surface2); }
  .missing-high { color:var(--red); font-weight:600; }
  .missing-med { color:var(--yellow); }
  footer { margin-top:3rem; text-align:center; color:var(--muted); font-size:.8rem; }
</style>
</head>
<body>
<h1>🔍 DataDetective Report</h1>
<p class="subtitle">File: <strong>{{ filename }}</strong> · Generated: {{ generated_at }}</p>

<h2>📊 Dataset Overview</h2>
<div class="cards">
  <div class="card"><div class="value">{{ format_num(profile.shape.rows) }}</div><div class="label">Rows</div></div>
  <div class="card"><div class="value">{{ profile.shape.cols }}</div><div class="label">Columns</div></div>
  <div class="card"><div class="value">{{ profile.numeric_cols | length }}</div><div class="label">Numeric</div></div>
  <div class="card"><div class="value">{{ profile.categorical_cols | length }}</div><div class="label">Categorical</div></div>
  <div class="card"><div class="value {{ 'missing-high' if profile.missing_summary.missing_pct > 20 else 'missing-med' if profile.missing_summary.missing_pct > 5 else '' }}">{{ profile.missing_summary.missing_pct }}%</div><div class="label">Missing Values</div></div>
  <div class="card"><div class="value {{ 'missing-high' if profile.duplicate_rows > 0 else '' }}">{{ profile.duplicate_rows }}</div><div class="label">Duplicate Rows</div></div>
  <div class="card"><div class="value">{{ profile.memory_usage_mb }} MB</div><div class="label">Memory Usage</div></div>
</div>

<h2>📋 Column Details</h2>
<table class="col-table">
  <thead><tr><th>Column</th><th>Type</th><th>Missing %</th><th>Unique</th><th>Min / Mean / Max</th></tr></thead>
  <tbody>
  {% for col in profile.columns %}
  <tr>
    <td><strong>{{ col.name }}</strong></td>
    <td>{{ col.dtype }}</td>
    <td class="{{ 'missing-high' if col.missing_pct > 20 else 'missing-med' if col.missing_pct > 5 else '' }}">{{ col.missing_pct }}%</td>
    <td>{{ col.unique_count }} ({{ col.unique_pct }}%)</td>
    <td>{% if col.min is defined %}{{ col.min }} / {{ col.mean }} / {{ col.max }}{% else %}—{% endif %}</td>
  </tr>
  {% endfor %}
  </tbody>
</table>

<h2>⚠️ Anomalies Detected</h2>
{% if anomalies %}
{% for a in anomalies %}
<div class="anomaly">
  <span class="badge {{ a.severity }}">{{ a.severity | upper }}</span>
  <div>
    <div class="anomaly-text">{{ a.message }}</div>
    {% if a.column %}<div class="anomaly-col">Column: {{ a.column }}</div>{% endif %}
  </div>
</div>
{% endfor %}
{% else %}
<p style="color:var(--green)">✅ No significant anomalies detected.</p>
{% endif %}

<h2>💬 AI Summary</h2>
<div class="summary">{{ summary }}</div>

<h2>📈 Charts</h2>
<div class="chart-grid">
{% for name, b64 in charts.items() %}
<div class="chart-card">
  <div class="chart-title">{{ name | replace('_',' ') | title }}</div>
  <img src="data:image/png;base64,{{ b64 }}" alt="{{ name }}"/>
</div>
{% endfor %}
</div>

<footer>Generated by DataDetective · {{ generated_at }}</footer>
</body>
</html>"""


def build_report(
    filename: str,
    profile: dict,
    anomalies: list[dict],
    charts: dict[str, str],
    summary: str,
    generated_at: str,
) -> str:
    """
    Render the complete HTML report.

    Returns a fully self-contained HTML string with embedded charts.
    """
    def format_num(value):
        return f"{value:,}"

    template = Template(REPORT_TEMPLATE)

    return template.render(
        filename=filename,
        profile=profile,
        anomalies=anomalies,
        charts=charts,
        summary=summary,
        generated_at=generated_at,
        format_num=format_num,
    )
