# ==============================================================================
# Build Script: Azure AI & Databricks Platform Interactive Course Portal
# Output: docs/platform-guide/ai-platform-course/portal.html (zero server!)
# Usage:  powershell -ExecutionPolicy Bypass -File build_portal.ps1
# ==============================================================================

$ErrorActionPreference = "Stop"
$courseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$guideDir  = Split-Path -Parent $courseDir
$outFile   = Join-Path $courseDir "portal.html"
$utf8NoBom = New-Object System.Text.UTF8Encoding $false

$modules = @(
  @{ id = "hub"; title = "Course Hub & Schedule";        short = "00"; badge = "Start"; time = "5m";  group = "AI Platform Course"; file = (Join-Path $courseDir "README.md");                                      imgPrefix = "" },
  @{ id = "m01"; title = "CAF AI Landing Zone & IaC";    short = "01"; badge = "15%";   time = "50m"; group = "AI Platform Course"; file = (Join-Path $courseDir "01-landing-zone-and-iac.md");                     imgPrefix = "" },
  @{ id = "m02"; title = "Identity, Zero-Trust & OWASP"; short = "02"; badge = "20%";   time = "55m"; group = "AI Platform Course"; file = (Join-Path $courseDir "02-identity-networking-and-ai-security.md");     imgPrefix = "" },
  @{ id = "m03"; title = "Foundry & AI Gateway";         short = "03"; badge = "15%";   time = "45m"; group = "AI Platform Course"; file = (Join-Path $courseDir "03-foundry-and-ai-gateway.md");                  imgPrefix = "" },
  @{ id = "m04"; title = "Compute & Agentic RAG";        short = "04"; badge = "15%";   time = "55m"; group = "AI Platform Course"; file = (Join-Path $courseDir "04-compute-and-agentic-rag.md");                 imgPrefix = "" },
  @{ id = "m05"; title = "Governance & Zero-Secret CI/CD"; short = "05"; badge = "10%"; time = "40m"; group = "AI Platform Course"; file = (Join-Path $courseDir "05-governance-and-cicd.md");                     imgPrefix = "" },
  @{ id = "m06"; title = "LLMOps, Evals & Observability"; short = "06"; badge = "15%";  time = "45m"; group = "AI Platform Course"; file = (Join-Path $courseDir "06-llmops-evals-and-observability.md");          imgPrefix = "" },
  @{ id = "m07"; title = "FinOps, Load Test & DR";       short = "07"; badge = "10%";   time = "40m"; group = "AI Platform Course"; file = (Join-Path $courseDir "07-finops-load-testing-and-reliability.md");     imgPrefix = "" },
  @{ id = "m08"; title = "Senior / Staff Interview";     short = "08"; badge = "Boss";  time = "60m"; group = "AI Platform Course"; file = (Join-Path $courseDir "08-senior-staff-interview-mastery.md");          imgPrefix = "" },
  @{ id = "res"; title = "Resume Skills & Docs Hub";     short = "R";  badge = "Index"; time = "15m"; group = "Bonus Guides";       file = (Join-Path $courseDir "09-resume-skills-master-index.md");             imgPrefix = "" },
  @{ id = "plt"; title = "TF, Bicep, Helm & AKS Ops";    short = "P";  badge = "Bonus"; time = "35m"; group = "Bonus Guides";       file = (Join-Path $courseDir "10-core-platform-interview-bonus.md");          imgPrefix = "" },
  @{ id = "c15"; title = "5-Min Quick Cheat Sheet";      short = "Q";  badge = "Bonus"; time = "10m"; group = "Bonus Guides";       file = (Join-Path $guideDir  "15-azure-ai-platform-engineering-visual-guide.md"); imgPrefix = "../" },
  @{ id = "dbx"; title = "Databricks Platform Architect"; short = "D"; badge = "Bonus"; time = "35m"; group = "Bonus Guides";       file = (Join-Path $guideDir  "14-azure-databricks-platform-architect-guide.md");   imgPrefix = "../" }
)

$payload = @()
foreach ($m in $modules) {
  if (-not (Test-Path $m.file)) {
    throw "Missing source markdown file: $($m.file)"
  }
  $md = [System.IO.File]::ReadAllText($m.file, [System.Text.Encoding]::UTF8)
  # Normalize image paths so everything resolves from docs/platform-guide/ai-platform-course/portal.html
  if ($m.imgPrefix -eq "../") {
    $md = $md -replace '\.\./images/', '../../images/'
  }
  $payload += [ordered]@{
    id       = $m.id
    short    = $m.short
    title    = $m.title
    badge    = $m.badge
    time     = $m.time
    group    = $m.group
    filename = [System.IO.Path]::GetFileName($m.file)
    markdown = $md
  }
}

$json = ($payload | ConvertTo-Json -Depth 5 -Compress) -replace '</script', '<\/script'

$html = @'
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Azure AI &amp; Databricks Platform Engineering — Interactive Course Portal</title>
  <style>
    :root {
      --bg: #f6f8fb;
      --surface: #ffffff;
      --surface-2: #f1f5f9;
      --sidebar-bg: #ffffff;
      --text: #0f172a;
      --text-muted: #475569;
      --text-soft: #64748b;
      --border: #e2e8f0;
      --primary: #0f6cbd;
      --primary-soft: #e8f3fc;
      --primary-hover: #0c5aa0;
      --accent: #0d9488;
      --accent-soft: #e6f7f5;
      --success: #059669;
      --success-soft: #ecfdf5;
      --warn: #d97706;
      --warn-soft: #fffbeb;
      --danger: #dc2626;
      --danger-soft: #fef2f2;
      --code-bg: #0f172a;
      --code-text: #e2e8f0;
      --shadow: 0 4px 20px rgba(15, 23, 42, 0.06);
      --radius: 12px;
      --content-size: 16px;
      --sidebar-w: 296px;
      --topbar-h: 58px;
    }

    html[data-theme="dark"] {
      --bg: #0b1120;
      --surface: #111827;
      --surface-2: #1e293b;
      --sidebar-bg: #0f172a;
      --text: #f1f5f9;
      --text-muted: #cbd5e1;
      --text-soft: #94a3b8;
      --border: #243044;
      --primary: #3b9df5;
      --primary-soft: rgba(59, 157, 245, 0.14);
      --primary-hover: #60b1f8;
      --accent: #2dd4bf;
      --accent-soft: rgba(45, 212, 191, 0.14);
      --success: #34d399;
      --success-soft: rgba(16, 185, 129, 0.14);
      --warn: #fbbf24;
      --warn-soft: rgba(245, 158, 11, 0.14);
      --danger: #f87171;
      --danger-soft: rgba(239, 68, 68, 0.14);
      --code-bg: #020617;
      --code-text: #e2e8f0;
      --shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
    }

    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; height: 100%; }
    body {
      font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Inter, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      font-size: var(--content-size);
      line-height: 1.68;
      -webkit-font-smoothing: antialiased;
    }

    /* Reading progress line */
    #read-progress {
      position: fixed; top: 0; left: 0; height: 3px; width: 0%;
      background: linear-gradient(90deg, var(--primary), var(--accent));
      z-index: 120; transition: width 0.1s linear;
    }

    /* Topbar */
    .topbar {
      position: fixed; top: 0; left: 0; right: 0; height: var(--topbar-h);
      background: var(--surface); border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between;
      padding: 0 16px; gap: 12px; z-index: 100;
    }
    .topbar-left, .topbar-right { display: flex; align-items: center; gap: 8px; }
    .brand {
      display: flex; align-items: center; gap: 10px; font-weight: 700;
      font-size: 14.5px; color: var(--text); white-space: nowrap;
    }
    .brand-icon {
      width: 30px; height: 30px; border-radius: 8px;
      background: linear-gradient(135deg, #0f6cbd, #0d9488);
      color: #fff; display: grid; place-items: center; font-weight: 800; font-size: 13px;
    }
    .btn {
      border: 1px solid var(--border); background: var(--surface);
      color: var(--text-muted); border-radius: 8px; padding: 6px 10px;
      font-size: 13px; font-weight: 600; cursor: pointer;
      display: inline-flex; align-items: center; gap: 6px;
      transition: all 0.15s ease; white-space: nowrap;
    }
    .btn:hover { background: var(--surface-2); color: var(--text); border-color: var(--text-soft); }
    .btn-primary {
      background: var(--primary); color: #fff; border-color: var(--primary);
    }
    .btn-primary:hover { background: var(--primary-hover); color: #fff; border-color: var(--primary-hover); }
    .btn-success {
      background: var(--success); color: #fff; border-color: var(--success);
    }
    .btn-success:hover { opacity: 0.92; color: #fff; }
    .btn-ghost { border-color: transparent; background: transparent; }
    .search-trigger {
      min-width: 210px; justify-content: space-between; color: var(--text-soft);
      background: var(--surface-2);
    }
    .kbd {
      font-size: 11px; padding: 1px 5px; border-radius: 4px;
      border: 1px solid var(--border); background: var(--surface); color: var(--text-soft);
    }

    /* Layout shell */
    .shell {
      display: flex; padding-top: var(--topbar-h); min-height: 100vh;
    }
    .sidebar {
      position: fixed; top: var(--topbar-h); left: 0; bottom: 0;
      width: var(--sidebar-w); background: var(--sidebar-bg);
      border-right: 1px solid var(--border); overflow-y: auto;
      padding: 16px 12px 32px; z-index: 90; transition: transform 0.22s ease;
    }
    body.focus-mode .sidebar { transform: translateX(-100%); }
    body.focus-mode .main { margin-left: 0; }

    .progress-card {
      background: var(--surface-2); border: 1px solid var(--border);
      border-radius: 10px; padding: 12px; margin-bottom: 16px;
    }
    .progress-meta {
      display: flex; justify-content: space-between; font-size: 12px;
      font-weight: 700; color: var(--text-muted); margin-bottom: 8px;
    }
    .progress-track {
      height: 8px; border-radius: 99px; background: var(--border); overflow: hidden;
    }
    .progress-fill {
      height: 100%; width: 0%;
      background: linear-gradient(90deg, var(--primary), var(--accent));
      transition: width 0.25s ease;
    }
    .nav-group-label {
      font-size: 11px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.06em; color: var(--text-soft);
      padding: 12px 8px 6px;
    }
    .nav-item {
      width: 100%; text-align: left; border: 1px solid transparent;
      background: transparent; color: var(--text-muted);
      border-radius: 9px; padding: 9px 10px; margin-bottom: 3px;
      cursor: pointer; display: flex; align-items: flex-start; gap: 10px;
      transition: all 0.14s ease; font-family: inherit;
    }
    .nav-item:hover { background: var(--surface-2); color: var(--text); }
    .nav-item.active {
      background: var(--primary-soft); color: var(--primary);
      border-color: rgba(15, 108, 189, 0.22); font-weight: 600;
    }
    .nav-num {
      flex-shrink: 0; width: 24px; height: 24px; border-radius: 6px;
      background: var(--surface-2); color: var(--text-soft);
      display: grid; place-items: center; font-size: 11px; font-weight: 800;
      margin-top: 1px;
    }
    .nav-item.active .nav-num { background: var(--primary); color: #fff; }
    .nav-item.done .nav-num { background: var(--success); color: #fff; }
    .nav-body { flex: 1; min-width: 0; }
    .nav-title { font-size: 13px; line-height: 1.3; margin-bottom: 3px; }
    .nav-sub {
      display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
      font-size: 11px; color: var(--text-soft);
    }
    .pill {
      display: inline-flex; align-items: center; padding: 1px 6px;
      border-radius: 99px; font-size: 10.5px; font-weight: 700;
      background: var(--surface-2); color: var(--text-muted);
    }
    .pill-weight { background: var(--primary-soft); color: var(--primary); }
    .pill-boss { background: var(--warn-soft); color: var(--warn); }
    .pill-score { background: var(--success-soft); color: var(--success); }

    /* Main content */
    .main {
      flex: 1; margin-left: var(--sidebar-w); display: flex;
      justify-content: center; padding: 28px 28px 72px; transition: margin-left 0.22s ease;
      gap: 28px; min-width: 0;
    }
    .article-wrap {
      width: 100%; max-width: 840px; min-width: 0;
    }
    .article-card {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 16px; padding: 36px 40px; box-shadow: var(--shadow);
    }

    /* Right TOC */
    .toc {
      width: 220px; flex-shrink: 0; position: sticky;
      top: calc(var(--topbar-h) + 28px); align-self: flex-start;
      max-height: calc(100vh - var(--topbar-h) - 56px); overflow-y: auto;
    }
    .toc-title {
      font-size: 11px; font-weight: 800; text-transform: uppercase;
      letter-spacing: 0.06em; color: var(--text-soft); margin-bottom: 10px;
    }
    .toc a {
      display: block; font-size: 12.5px; line-height: 1.4;
      color: var(--text-soft); text-decoration: none;
      padding: 4px 0 4px 10px; border-left: 2px solid var(--border);
      transition: all 0.12s ease;
    }
    .toc a:hover { color: var(--primary); border-left-color: var(--primary); }
    .toc a.toc-h3 { padding-left: 20px; font-size: 12px; }

    /* Module Header Banner */
    .mod-meta {
      display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .mod-chip {
      font-size: 11.5px; font-weight: 700; padding: 3px 10px; border-radius: 99px;
      background: var(--primary-soft); color: var(--primary);
    }
    .mod-chip.time { background: var(--accent-soft); color: var(--accent); }
    .mod-chip.done-chip { background: var(--success-soft); color: var(--success); }

    /* Typography */
    .md h1 {
      font-size: 1.9em; line-height: 1.25; margin: 0 0 14px;
      letter-spacing: -0.02em; color: var(--text);
    }
    .md h2 {
      font-size: 1.38em; margin: 34px 0 12px; padding-bottom: 8px;
      border-bottom: 1px solid var(--border); letter-spacing: -0.01em;
      scroll-margin-top: calc(var(--topbar-h) + 18px);
    }
    .md h3 {
      font-size: 1.1em; margin: 22px 0 8px; color: var(--primary);
      scroll-margin-top: calc(var(--topbar-h) + 18px);
    }
    .md h4 { font-size: 1em; margin: 16px 0 6px; }
    .md p { margin: 10px 0; color: var(--text-muted); }
    .md ul, .md ol { margin: 10px 0 14px; padding-left: 22px; color: var(--text-muted); }
    .md li { margin: 5px 0; }
    .md strong { color: var(--text); }
    .md a { color: var(--primary); text-decoration: none; font-weight: 500; }
    .md a:hover { text-decoration: underline; }
    .md hr { border: 0; border-top: 1px solid var(--border); margin: 28px 0; }
    .md code:not(.code-inner) {
      background: var(--surface-2); color: var(--primary);
      border: 1px solid var(--border); padding: 1px 6px;
      border-radius: 5px; font-size: 0.87em;
      font-family: "Cascadia Code", Consolas, "Courier New", monospace;
    }

    /* Callouts */
    .callout {
      border-radius: 10px; padding: 14px 18px; margin: 16px 0;
      border-left: 4px solid var(--primary); background: var(--primary-soft);
    }
    .callout-title {
      font-size: 12px; font-weight: 800; text-transform: uppercase;
      letter-spacing: 0.05em; margin-bottom: 6px; color: var(--primary);
    }
    .callout.tip { border-left-color: var(--accent); background: var(--accent-soft); }
    .callout.tip .callout-title { color: var(--accent); }
    .callout.warning { border-left-color: var(--warn); background: var(--warn-soft); }
    .callout.warning .callout-title { color: var(--warn); }
    .callout.important { border-left-color: #7c3aed; background: rgba(124, 58, 237, 0.09); }
    .callout.important .callout-title { color: #7c3aed; }
    html[data-theme="dark"] .callout.important .callout-title { color: #c4b5fd; }
    .callout.caution { border-left-color: var(--danger); background: var(--danger-soft); }
    .callout.caution .callout-title { color: var(--danger); }
    .callout p:last-child { margin-bottom: 0; }

    /* Images */
    .img-wrap {
      margin: 20px 0; border: 1px solid var(--border); border-radius: 12px;
      overflow: hidden; background: #fff; cursor: zoom-in;
      transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .img-wrap:hover { box-shadow: var(--shadow); transform: translateY(-1px); }
    .img-wrap img { display: block; width: 100%; height: auto; }
    .img-cap {
      padding: 8px 12px; font-size: 12px; color: var(--text-soft);
      background: var(--surface-2); border-top: 1px solid var(--border);
      display: flex; justify-content: space-between; align-items: center;
    }

    /* Tables */
    .table-wrap { overflow-x: auto; margin: 16px 0; border-radius: 10px; border: 1px solid var(--border); }
    .md table { width: 100%; border-collapse: collapse; font-size: 0.9em; }
    .md th {
      background: var(--surface-2); color: var(--text); font-weight: 700;
      text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border);
    }
    .md td {
      padding: 9px 12px; border-bottom: 1px solid var(--border);
      color: var(--text-muted); vertical-align: top;
    }
    .md tr:last-child td { border-bottom: 0; }
    .md tbody tr:nth-child(even) { background: rgba(148, 163, 184, 0.05); }

    /* Code blocks */
    .code-card {
      margin: 16px 0; border-radius: 10px; overflow: hidden;
      background: var(--code-bg); border: 1px solid #1e293b;
    }
    .code-head {
      display: flex; justify-content: space-between; align-items: center;
      padding: 7px 14px; background: rgba(255,255,255,0.05);
      border-bottom: 1px solid rgba(255,255,255,0.08);
      font-size: 11.5px; color: #94a3b8; font-weight: 700; text-transform: uppercase;
    }
    .copy-btn {
      background: rgba(255,255,255,0.1); color: #e2e8f0; border: 0;
      border-radius: 6px; padding: 3px 9px; font-size: 11.5px; cursor: pointer;
    }
    .copy-btn:hover { background: rgba(255,255,255,0.2); }
    .code-card pre {
      margin: 0; padding: 14px 16px; overflow-x: auto;
      color: var(--code-text); font-size: 13px; line-height: 1.55;
      font-family: "Cascadia Code", Consolas, "Courier New", monospace;
    }

    /* Math box */
    .math-box {
      margin: 16px 0; padding: 16px 20px; border-radius: 10px;
      background: var(--surface-2); border: 1px solid var(--border);
      text-align: center; font-family: "Cambria Math", Georgia, serif;
      font-size: 1.08em; color: var(--text);
    }

    /* Interactive Quiz Cards */
    .quiz-toolbar {
      display: flex; align-items: center; justify-content: space-between;
      flex-wrap: wrap; gap: 10px; padding: 12px 16px; margin: 16px 0 12px;
      border-radius: 10px; background: var(--surface-2); border: 1px solid var(--border);
    }
    .quiz-stats { font-size: 13px; font-weight: 700; color: var(--text); }
    .quiz-filters { display: flex; gap: 6px; flex-wrap: wrap; }
    .quiz-card {
      border: 1px solid var(--border); border-radius: 11px; margin: 10px 0;
      background: var(--surface); overflow: hidden; transition: border-color 0.15s ease;
    }
    .quiz-card.state-ok { border-color: var(--success); }
    .quiz-card.state-review { border-color: var(--warn); }
    .quiz-q {
      width: 100%; text-align: left; background: transparent; border: 0;
      padding: 13px 16px; cursor: pointer; display: flex;
      justify-content: space-between; align-items: flex-start; gap: 12px;
      color: var(--text); font-size: 0.95em; font-weight: 600; font-family: inherit;
    }
    .quiz-q:hover { background: var(--surface-2); }
    .quiz-badge {
      flex-shrink: 0; font-size: 11px; font-weight: 700; padding: 2px 8px;
      border-radius: 99px; background: var(--surface-2); color: var(--text-soft);
    }
    .quiz-card.state-ok .quiz-badge { background: var(--success-soft); color: var(--success); }
    .quiz-card.state-review .quiz-badge { background: var(--warn-soft); color: var(--warn); }
    .quiz-a {
      display: none; padding: 12px 16px 14px; border-top: 1px solid var(--border);
      background: var(--surface-2); color: var(--text-muted); font-size: 0.93em;
    }
    .quiz-card.open .quiz-a { display: block; }
    .quiz-a ul { margin: 6px 0 8px; }
    .quiz-actions {
      display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap;
    }
    .quiz-card.hidden-filter { display: none; }

    /* Interactive Checklist */
    .task-item {
      list-style: none; margin-left: -20px; display: flex;
      align-items: flex-start; gap: 10px; cursor: pointer;
    }
    .task-item input { margin-top: 5px; accent-color: var(--success); transform: scale(1.15); }
    .task-item.checked span { text-decoration: line-through; opacity: 0.65; }

    /* Interactive Scorecard (Module 08) */
    .score-btns { display: inline-flex; gap: 4px; }
    .score-btn {
      width: 28px; height: 28px; border-radius: 6px; border: 1px solid var(--border);
      background: var(--surface); color: var(--text-muted); font-weight: 700;
      font-size: 12px; cursor: pointer;
    }
    .score-btn:hover { border-color: var(--primary); color: var(--primary); }
    .score-btn.selected { background: var(--primary); color: #fff; border-color: var(--primary); }
    .readiness-banner {
      display: flex; justify-content: space-between; align-items: center;
      padding: 14px 18px; border-radius: 12px; margin: 14px 0;
      background: var(--primary-soft); border: 1px solid rgba(15,108,189,0.22);
      font-weight: 700;
    }
    .readiness-pct { font-size: 22px; color: var(--primary); }

    /* Bottom nav bar */
    .lesson-footer {
      display: flex; justify-content: space-between; align-items: center;
      gap: 12px; flex-wrap: wrap; margin-top: 22px;
      padding: 16px 20px; border-radius: 14px;
      background: var(--surface); border: 1px solid var(--border);
      box-shadow: var(--shadow);
    }

    /* Modals (Search, Lightbox, Flashcards) */
    .modal-backdrop {
      position: fixed; inset: 0; background: rgba(15, 23, 42, 0.72);
      display: none; place-items: center; z-index: 200; padding: 20px;
      backdrop-filter: blur(3px);
    }
    .modal-backdrop.open { display: grid; }
    .modal {
      width: 100%; max-width: 680px; max-height: 84vh;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 16px; overflow: hidden; display: flex; flex-direction: column;
      box-shadow: 0 24px 60px rgba(0,0,0,0.4);
    }
    .modal-head {
      display: flex; align-items: center; justify-content: space-between;
      padding: 14px 18px; border-bottom: 1px solid var(--border);
      font-weight: 700;
    }
    .modal-body { padding: 16px 18px; overflow-y: auto; }
    .search-input {
      width: 100%; padding: 11px 14px; border-radius: 9px;
      border: 1px solid var(--border); background: var(--surface-2);
      color: var(--text); font-size: 14.5px; outline: none; margin-bottom: 12px;
    }
    .search-input:focus { border-color: var(--primary); }
    .search-hit {
      display: block; width: 100%; text-align: left; padding: 10px 12px;
      border-radius: 9px; border: 1px solid transparent; background: transparent;
      cursor: pointer; margin-bottom: 4px; color: var(--text); font-family: inherit;
    }
    .search-hit:hover { background: var(--surface-2); border-color: var(--border); }
    .search-hit-mod { font-size: 11px; font-weight: 700; color: var(--primary); }
    .search-hit-txt { font-size: 13px; color: var(--text-muted); margin-top: 2px; }
    #lightbox-img { max-width: 94vw; max-height: 90vh; border-radius: 10px; background: #fff; }
    .flash-card {
      background: var(--surface-2); border: 1px solid var(--border);
      border-radius: 14px; padding: 24px; min-height: 210px;
    }
    .flash-q { font-size: 1.15em; font-weight: 700; color: var(--text); margin-bottom: 16px; }
    .flash-a {
      display: none; padding-top: 14px; border-top: 1px solid var(--border);
      color: var(--text-muted);
    }
    .flash-a.show { display: block; }

    /* Responsive */
    @media (max-width: 1180px) { .toc { display: none; } }
    @media (max-width: 860px) {
      .sidebar { transform: translateX(-100%); box-shadow: var(--shadow); }
      body.mobile-nav-open .sidebar { transform: translateX(0); }
      .main { margin-left: 0; padding: 16px 12px 60px; }
      .article-card { padding: 22px 18px; }
      .search-trigger { min-width: auto; }
      .search-label, .kbd, .brand-sub { display: none; }
    }
  </style>
</head>
<body>
  <div id="read-progress"></div>

  <header class="topbar">
    <div class="topbar-left">
      <button class="btn btn-ghost" id="btn-sidebar" title="Toggle Sidebar">☰</button>
      <div class="brand">
        <span class="brand-icon">AI</span>
        <span>Azure AI Platform Course <span class="brand-sub" style="color:var(--text-soft);font-weight:500;">· MS-Style Portal</span></span>
      </div>
    </div>
    <div class="topbar-right">
      <button class="btn search-trigger" id="btn-search" title="Search all modules (Ctrl+K)">
        <span>🔍 <span class="search-label">Search course…</span></span>
        <span class="kbd">Ctrl+K</span>
      </button>
      <button class="btn" id="btn-flash" title="Shuffle flashcards">🔀 Flashcards</button>
      <button class="btn btn-ghost" id="btn-font-dec" title="Smaller text">A-</button>
      <button class="btn btn-ghost" id="btn-font-inc" title="Larger text">A+</button>
      <button class="btn" id="btn-theme" title="Toggle Light/Dark mode">🌙</button>
    </div>
  </header>

  <div class="shell">
    <aside class="sidebar" id="sidebar">
      <div class="progress-card">
        <div class="progress-meta">
          <span>Course Progress</span>
          <span id="progress-label">0 / 11</span>
        </div>
        <div class="progress-track"><div class="progress-fill" id="progress-fill"></div></div>
        <div style="display:flex;justify-content:space-between;margin-top:8px;font-size:11px;color:var(--text-soft);">
          <span id="quiz-global-label">Quiz: 0 nailed</span>
          <button id="btn-reset" style="background:none;border:0;color:var(--danger);cursor:pointer;font-size:11px;padding:0;font-weight:600;">Reset</button>
        </div>
      </div>
      <div id="nav-list"></div>
    </aside>

    <main class="main">
      <div class="article-wrap">
        <article class="article-card">
          <div class="mod-meta" id="mod-meta"></div>
          <div class="md" id="content"></div>
        </article>
        <div class="lesson-footer" id="lesson-footer"></div>
      </div>
      <nav class="toc" id="toc"></nav>
    </main>
  </div>

  <!-- Search Modal -->
  <div class="modal-backdrop" id="search-modal">
    <div class="modal">
      <div class="modal-head">
        <span>🔍 Search Across All 11 Modules &amp; Q&amp;As</span>
        <button class="btn btn-ghost" onclick="closeModal('search-modal')">✕</button>
      </div>
      <div class="modal-body">
        <input class="search-input" id="search-input" placeholder="Try: Private DNS, PTU, OWASP, KQL, RRF, NAT Gateway, CMK…" />
        <div id="search-results"></div>
      </div>
    </div>
  </div>

  <!-- Lightbox Modal -->
  <div class="modal-backdrop" id="lightbox-modal" onclick="closeModal('lightbox-modal')">
    <img id="lightbox-img" alt="Zoomed infographic" />
  </div>

  <!-- Flashcards Modal -->
  <div class="modal-backdrop" id="flash-modal">
    <div class="modal">
      <div class="modal-head">
        <span id="flash-title">🔀 Flashcard Drill</span>
        <div style="display:flex;gap:6px;align-items:center;">
          <select id="flash-scope" class="btn" style="padding:4px 8px;">
            <option value="current">Current Module</option>
            <option value="all">All Modules (100+ Q&amp;As)</option>
            <option value="review">Needs Review Only</option>
          </select>
          <button class="btn btn-ghost" onclick="closeModal('flash-modal')">✕</button>
        </div>
      </div>
      <div class="modal-body">
        <div class="flash-card">
          <div style="font-size:11.5px;font-weight:700;color:var(--primary);margin-bottom:8px;" id="flash-meta"></div>
          <div class="flash-q" id="flash-q"></div>
          <div class="flash-a" id="flash-a"></div>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px;flex-wrap:wrap;gap:8px;">
          <button class="btn btn-primary" id="flash-reveal">Show Answer</button>
          <div style="display:flex;gap:6px;">
            <button class="btn" id="flash-mark-ok">✅ Nailed It</button>
            <button class="btn" id="flash-mark-rev">🔁 Review</button>
          </div>
          <div style="display:flex;gap:6px;">
            <button class="btn" id="flash-prev">← Prev</button>
            <button class="btn" id="flash-next">Next →</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script id="course-data" type="application/json">__COURSE_JSON__</script>
  <script>
    const MODULES = JSON.parse(document.getElementById('course-data').textContent);
    const STORAGE_KEY = 'azure_ai_platform_portal_v1';

    let state = loadState();
    let currentId = state.lastMod || 'm01';
    let quizFilter = 'all';
    let allQuestions = [];
    let flashDeck = [];
    let flashIdx = 0;

    function loadState() {
      try {
        const s = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
        return {
          theme: s.theme || 'light',
          fontSize: s.fontSize || 16,
          completed: s.completed || {},
          quiz: s.quiz || {},       // key: modId:qIdx -> 'ok' | 'review'
          tasks: s.tasks || {},     // key: modId:tIdx -> bool
          scores: s.scores || {},   // key: rowLabel -> 1..5
          lastMod: s.lastMod || 'hub'
        };
      } catch {
        return { theme: 'light', fontSize: 16, completed: {}, quiz: {}, tasks: {}, scores: {}, lastMod: 'hub' };
      }
    }
    function saveState() {
      try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch {}
    }

    function esc(s) {
      return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function slugify(s) {
      return s.replace(/<[^>]+>/g, '').replace(/[^\w\s-]/g, '').trim().toLowerCase().replace(/\s+/g, '-');
    }

    // Inline markdown (safe code spans first!)
    function parseInline(text) {
      const codes = [];
      let out = text.replace(/`([^`]+)`/g, (_, c) => {
        codes.push('<code>' + esc(c) + '</code>');
        return '\u0000C' + (codes.length - 1) + '\u0000';
      });
      // Images
      out = out.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (_, alt, src) => {
        return `<figure class="img-wrap" onclick="openLightbox('${src.replace(/'/g, "\\'")}','${esc(alt).replace(/'/g, "\\'")}')"><img src="${src}" alt="${esc(alt)}" loading="lazy" /><figcaption class="img-cap"><span>${esc(alt)}</span><span>🔍 Click to zoom</span></figcaption></figure>`;
      });
      // Links
      out = out.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, href) => {
        if (/^https?:\/\//i.test(href)) {
          return `<a href="${href}" target="_blank" rel="noopener">${label} ↗</a>`;
        }
        return `<a href="${href}" class="md-internal">${label}</a>`;
      });
      // Bold / Italic
      out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
      out = out.replace(/(^|[\s(])\*([^*]+)\*(?=[\s).,;:]|$)/g, '$1<em>$2</em>');
      // Restore code spans
      out = out.replace(/\u0000C(\d+)\u0000/g, (_, i) => codes[+i]);
      return out;
    }

    function formatMath(tex) {
      return esc(tex)
        .replace(/\\text\{([^}]+)\}/g, '$1')
        .replace(/\\sum_\{([^}]+)\}/g, '∑ ($1) ')
        .replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '($1) / ($2)')
        .replace(/\\in/g, '∈').replace(/\\\{/g, '{').replace(/\\\}/g, '}')
        .replace(/\\quad/g, '   ').replace(/\\_/g, '_');
    }

    function parseMarkdown(rawMd, modId) {
      const blocks = [];
      let md = rawMd.replace(/\r\n/g, '\n');

      // Extract fenced code blocks
      md = md.replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, (_, lang, code) => {
        const label = lang || 'code';
        blocks.push(
          `<div class="code-card"><div class="code-head"><span>${esc(label)}</span><button class="copy-btn" onclick="copyCode(this)">Copy</button></div><pre><code class="code-inner">${esc(code.replace(/\n$/, ''))}</code></pre></div>`
        );
        return `\n@@BLOCK_${blocks.length - 1}@@\n`;
      });

      // Extract display math blocks
      md = md.replace(/\$\$([\s\S]*?)\$\$/g, (_, tex) => {
        blocks.push(`<div class="math-box">${formatMath(tex.trim())}</div>`);
        return `\n@@BLOCK_${blocks.length - 1}@@\n`;
      });

      // Extract <details>...</details> quiz cards
      let qIdx = 0;
      md = md.replace(/<details>\s*<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/gi, (_, sum, ans) => {
        const idx = qIdx++;
        const key = `${modId}:${idx}`;
        const cleanSum = sum.replace(/^\s*<b>|\s*<\/b>\s*$/g, '').trim();
        const plainQ = cleanSum.replace(/<[^>]+>/g, '').trim();
        const status = state.quiz[key] || '';
        const statusLabel = status === 'ok' ? '✅ Nailed It' : (status === 'review' ? '🔁 Review' : 'Tap to reveal');
        blocks.push(
          `<div class="quiz-card ${status ? 'state-' + status : ''}" data-qkey="${key}" data-qidx="${idx}" data-mod="${modId}">` +
          `<button class="quiz-q" onclick="toggleQuiz(this)"><span>${parseInline(cleanSum)}</span><span class="quiz-badge">${statusLabel}</span></button>` +
          `<div class="quiz-a">${ans.trim().replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')}` +
          `<div class="quiz-actions">` +
          `<button class="btn" onclick="markQuiz('${key}','ok',this)">✅ Nailed It</button>` +
          `<button class="btn" onclick="markQuiz('${key}','review',this)">🔁 Needs Review</button>` +
          `</div></div></div>`
        );
        return `\n@@BLOCK_${blocks.length - 1}@@\n`;
      });

      const lines = md.split('\n');
      let out = [];
      let i = 0;
      let taskIdx = 0;
      let inQuizSection = false;
      let quizToolbarInserted = false;

      while (i < lines.length) {
        const line = lines[i];

        if (/^\s*$/.test(line)) { i++; continue; }

        // Placeholder block
        const bm = line.match(/^@@BLOCK_(\d+)@@$/);
        if (bm) {
          const bHtml = blocks[+bm[1]];
          if (bHtml.includes('class="quiz-card') && !quizToolbarInserted && inQuizSection) {
            out.push(`<div class="quiz-toolbar" id="quiz-toolbar-${modId}"><div class="quiz-stats" id="quiz-stats-${modId}"></div><div class="quiz-filters">` +
              `<button class="btn" onclick="setQuizFilter('all')">All</button>` +
              `<button class="btn" onclick="setQuizFilter('unanswered')">Unanswered</button>` +
              `<button class="btn" onclick="setQuizFilter('review')">Needs Review</button>` +
              `<button class="btn btn-primary" onclick="openFlashcards('current')">🔀 Drill Mode</button>` +
              `</div></div>`);
            quizToolbarInserted = true;
          }
          out.push(bHtml);
          i++;
          continue;
        }

        // Horizontal rule
        if (/^---+$/.test(line.trim())) { out.push('<hr>'); i++; continue; }

        // Headings
        const hm = line.match(/^(#{1,4})\s+(.+)$/);
        if (hm) {
          const lvl = hm[1].length;
          const txt = hm[2].trim();
          const slug = slugify(txt);
          if (/knowledge check|deep technical q&a|graded mock interview/i.test(txt)) {
            inQuizSection = true;
            quizToolbarInserted = false;
          }
          out.push(`<h${lvl} id="${slug}">${parseInline(txt)}</h${lvl}>`);
          i++;
          continue;
        }

        // Blockquotes & GitHub Callouts
        if (line.startsWith('>')) {
          const qLines = [];
          while (i < lines.length && lines[i].startsWith('>')) {
            qLines.push(lines[i].replace(/^>\s?/, ''));
            i++;
          }
          const first = qLines[0] || '';
          const cm = first.match(/^\[!(NOTE|TIP|WARNING|IMPORTANT|CAUTION)\]\s*$/i);
          if (cm) {
            const type = cm[1].toLowerCase();
            const icons = { note: 'ℹ️ Note', tip: '💡 Tip', warning: '⚠️ Warning', important: '📌 Important', caution: '🛑 Caution' };
            const inner = qLines.slice(1).join('\n');
            // Render inner nested blocks (like <details> inside warning boxes!)
            const innerHtml = inner.split('\n').map(l => {
              const ibm = l.trim().match(/^@@BLOCK_(\d+)@@$/);
              if (ibm) return blocks[+ibm[1]];
              if (l.trim() === '') return '';
              if (/^[-*]\s+/.test(l)) return `<p style="margin:4px 0;">• ${parseInline(l.replace(/^[-*]\s+/, ''))}</p>`;
              return `<p>${parseInline(l)}</p>`;
            }).join('');
            out.push(`<div class="callout ${type}"><div class="callout-title">${icons[type]}</div>${innerHtml}</div>`);
          } else {
            const innerHtml = qLines.filter(l => l.trim() !== '').map(l => `<p>${parseInline(l)}</p>`).join('');
            out.push(`<div class="callout">${innerHtml}</div>`);
          }
          continue;
        }

        // Tables
        if (line.includes('|') && i + 1 < lines.length && /^\|?[\s:|-]+\|/.test(lines[i + 1])) {
          const tLines = [];
          while (i < lines.length && lines[i].includes('|')) {
            tLines.push(lines[i]);
            i++;
          }
          const parseRow = r => r.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
          const headers = parseRow(tLines[0]);
          const isScorecard = modId === 'm08' && headers.some(h => /self-score/i.test(h));
          let tHtml = '';
          if (isScorecard) {
            tHtml += `<div class="readiness-banner"><span>🎯 Live Interview Readiness Score</span><span class="readiness-pct" id="readiness-pct">0%</span></div>`;
          }
          tHtml += '<div class="table-wrap"><table><thead><tr>' +
            headers.map(h => `<th>${parseInline(h)}</th>`).join('') + '</tr></thead><tbody>';
          for (let r = 2; r < tLines.length; r++) {
            const cells = parseRow(tLines[r]);
            tHtml += '<tr>' + cells.map((c, ci) => {
              if (isScorecard && ci === 1) {
                const key = cells[0].replace(/[^\w]+/g, '_');
                const val = state.scores[key] || 0;
                const btns = [1,2,3,4,5].map(n =>
                  `<button class="score-btn ${val === n ? 'selected' : ''}" onclick="setScore('${key}',${n},this)">${n}</button>`
                ).join('');
                return `<td><div class="score-btns" data-skey="${key}">${btns}</div></td>`;
              }
              return `<td>${parseInline(c)}</td>`;
            }).join('') + '</tr>';
          }
          tHtml += '</tbody></table></div>';
          out.push(tHtml);
          continue;
        }

        // Unordered / Task list
        if (/^[-*]\s+/.test(line)) {
          const items = [];
          while (i < lines.length && (/^[-*]\s+/.test(lines[i]) || /^\s{2,}[-*]\s+/.test(lines[i]))) {
            const rawItem = lines[i].replace(/^\s*[-*]\s+/, '');
            const tm = rawItem.match(/^\[([ xX])\]\s+(.+)$/);
            if (tm) {
              const tKey = `${modId}:${taskIdx++}`;
              const checked = state.tasks[tKey] === true;
              items.push(`<li class="task-item ${checked ? 'checked' : ''}"><input type="checkbox" ${checked ? 'checked' : ''} onchange="toggleTask('${tKey}',this)" /><span>${parseInline(tm[2])}</span></li>`);
            } else {
              items.push(`<li>${parseInline(rawItem)}</li>`);
            }
            i++;
          }
          out.push('<ul>' + items.join('') + '</ul>');
          continue;
        }

        // Ordered list
        if (/^\d+\.\s+/.test(line)) {
          const items = [];
          while (i < lines.length && /^\d+\.\s+/.test(lines[i])) {
            items.push(`<li>${parseInline(lines[i].replace(/^\d+\.\s+/, ''))}</li>`);
            i++;
          }
          out.push('<ol>' + items.join('') + '</ol>');
          continue;
        }

        // Standalone image paragraph
        if (/^!\[[^\]]*\]\([^)]+\)\s*$/.test(line.trim())) {
          out.push(parseInline(line.trim()));
          i++;
          continue;
        }

        // Paragraph
        const pLines = [line];
        i++;
        while (i < lines.length && lines[i].trim() !== '' && !/^(#{1,4}\s|>|[-*]\s|\d+\.\s|---+|@@BLOCK_|!\[)/.test(lines[i]) && !(lines[i].includes('|') && i + 1 < lines.length && /^\|?[\s:|-]+\|/.test(lines[i + 1]))) {
          pLines.push(lines[i]);
          i++;
        }
        out.push(`<p>${parseInline(pLines.join(' '))}</p>`);
      }

      return out.join('\n');
    }

    function indexAllQuestions() {
      allQuestions = [];
      for (const m of MODULES) {
        let idx = 0;
        m.markdown.replace(/<details>\s*<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/gi, (_, sum, ans) => {
          const qText = sum.replace(/^\s*<b>|\s*<\/b>\s*$/g, '').trim();
          allQuestions.push({ modId: m.id, modTitle: m.title, idx, key: `${m.id}:${idx}`, q: qText, a: ans.trim() });
          idx++;
          return '';
        });
      }
    }

    function getModQuizCounts(modId) {
      const qs = allQuestions.filter(q => q.modId === modId);
      const ok = qs.filter(q => state.quiz[q.key] === 'ok').length;
      const rev = qs.filter(q => state.quiz[q.key] === 'review').length;
      return { total: qs.length, ok, rev };
    }

    function renderSidebar() {
      const nav = document.getElementById('nav-list');
      const groups = [...new Set(MODULES.map(m => m.group))];
      let html = '';
      for (const g of groups) {
        html += `<div class="nav-group-label">${g}</div>`;
        for (const m of MODULES.filter(x => x.group === g)) {
          const active = m.id === currentId ? 'active' : '';
          const done = state.completed[m.id] ? 'done' : '';
          const q = getModQuizCounts(m.id);
          const badgeCls = m.badge === 'Boss' ? 'pill-boss' : 'pill-weight';
          html += `<button class="nav-item ${active} ${done}" onclick="openModule('${m.id}')">` +
            `<span class="nav-num">${done ? '✓' : m.short}</span>` +
            `<span class="nav-body"><div class="nav-title">${m.title}</div>` +
            `<div class="nav-sub"><span class="pill ${badgeCls}">${m.badge}</span><span>${m.time}</span>` +
            (q.total > 0 ? `<span class="pill ${q.ok > 0 ? 'pill-score' : ''}">${q.ok}/${q.total} Q</span>` : '') +
            `</div></span></button>`;
        }
      }
      nav.innerHTML = html;

      const doneCount = MODULES.filter(m => state.completed[m.id]).length;
      document.getElementById('progress-label').textContent = `${doneCount} / ${MODULES.length}`;
      document.getElementById('progress-fill').style.width = `${Math.round(100 * doneCount / MODULES.length)}%`;
      const globalOk = Object.values(state.quiz).filter(v => v === 'ok').length;
      document.getElementById('quiz-global-label').textContent = `Quiz: ${globalOk}/${allQuestions.length} nailed`;
    }

    function renderModule(id) {
      const idx = MODULES.findIndex(m => m.id === id);
      const m = MODULES[idx >= 0 ? idx : 0];
      currentId = m.id;
      state.lastMod = m.id;
      quizFilter = 'all';
      saveState();

      // Meta chips
      const isDone = !!state.completed[m.id];
      const q = getModQuizCounts(m.id);
      document.getElementById('mod-meta').innerHTML =
        `<span class="mod-chip">${m.group}</span>` +
        `<span class="mod-chip">${m.badge}</span>` +
        `<span class="mod-chip time">⏱ ${m.time} read</span>` +
        (q.total ? `<span class="mod-chip time">❓ ${q.total} interactive Q&amp;As</span>` : '') +
        (isDone ? `<span class="mod-chip done-chip">✓ Completed</span>` : '');

      // Body
      const contentEl = document.getElementById('content');
      contentEl.innerHTML = parseMarkdown(m.markdown, m.id);

      // Rewire internal .md links to switch inside portal!
      contentEl.querySelectorAll('a.md-internal').forEach(a => {
        const href = a.getAttribute('href').split('#')[0];
        const fname = href.split('/').pop();
        const target = MODULES.find(x => x.filename === fname);
        if (target) {
          a.addEventListener('click', e => { e.preventDefault(); openModule(target.id); });
        }
      });

      // Build Right TOC
      const tocEl = document.getElementById('toc');
      const heads = contentEl.querySelectorAll('h2, h3');
      let tocHtml = '<div class="toc-title">On This Page</div>';
      heads.forEach(h => {
        const cls = h.tagName === 'H3' ? 'toc-h3' : '';
        tocHtml += `<a href="#${h.id}" class="${cls}">${h.textContent.replace(/[^\w\s&—\-().\/+]/g, '').trim()}</a>`;
      });
      tocEl.innerHTML = heads.length ? tocHtml : '';

      // Quiz stats
      updateQuizStats(m.id);
      updateReadiness();

      // Footer nav
      const prev = MODULES[idx - 1];
      const next = MODULES[idx + 1];
      document.getElementById('lesson-footer').innerHTML =
        `<div>${prev ? `<button class="btn" onclick="openModule('${prev.id}')">← ${prev.title}</button>` : ''}</div>` +
        `<button class="btn ${isDone ? 'btn-success' : 'btn-primary'}" onclick="toggleComplete('${m.id}')">${isDone ? '✓ Completed (Undo)' : 'Mark Module Complete ✓'}</button>` +
        `<div>${next ? `<button class="btn" onclick="openModule('${next.id}')">${next.title} →</button>` : ''}</div>`;

      renderSidebar();
      window.scrollTo({ top: 0, behavior: 'instant' });
      document.body.classList.remove('mobile-nav-open');
    }

    function openModule(id) { renderModule(id); }

    function toggleComplete(id) {
      state.completed[id] = !state.completed[id];
      saveState();
      renderModule(id);
    }

    function toggleQuiz(btn) {
      btn.closest('.quiz-card').classList.toggle('open');
    }

    function markQuiz(key, status, btn) {
      state.quiz[key] = status;
      saveState();
      const card = btn.closest('.quiz-card');
      card.classList.remove('state-ok', 'state-review');
      card.classList.add('state-' + status);
      card.querySelector('.quiz-badge').textContent = status === 'ok' ? '✅ Nailed It' : '🔁 Review';
      updateQuizStats(card.dataset.mod);
      renderSidebar();
      applyQuizFilter();
    }

    function updateQuizStats(modId) {
      const el = document.getElementById('quiz-stats-' + modId);
      if (!el) return;
      const q = getModQuizCounts(modId);
      el.textContent = `Quiz Score: ${q.ok}/${q.total} nailed · ${q.rev} needs review`;
    }

    function setQuizFilter(f) { quizFilter = f; applyQuizFilter(); }
    function applyQuizFilter() {
      document.querySelectorAll('#content .quiz-card').forEach(card => {
        const st = state.quiz[card.dataset.qkey] || '';
        const hide = (quizFilter === 'unanswered' && st !== '') || (quizFilter === 'review' && st !== 'review');
        card.classList.toggle('hidden-filter', hide);
      });
    }

    function toggleTask(key, cb) {
      state.tasks[key] = cb.checked;
      cb.closest('.task-item').classList.toggle('checked', cb.checked);
      saveState();
    }

    function setScore(key, val, btn) {
      state.scores[key] = val;
      saveState();
      btn.parentElement.querySelectorAll('.score-btn').forEach((b, i) => b.classList.toggle('selected', i + 1 === val));
      updateReadiness();
    }

    function updateReadiness() {
      const el = document.getElementById('readiness-pct');
      if (!el) return;
      const keys = [...document.querySelectorAll('.score-btns')].map(d => d.dataset.skey);
      if (!keys.length) return;
      const sum = keys.reduce((acc, k) => acc + (state.scores[k] || 0), 0);
      el.textContent = `${Math.round(100 * sum / (keys.length * 5))}% Ready`;
    }

    function copyCode(btn) {
      const code = btn.closest('.code-card').querySelector('code').textContent;
      navigator.clipboard.writeText(code).then(() => {
        btn.textContent = 'Copied ✓';
        setTimeout(() => btn.textContent = 'Copy', 1400);
      }).catch(() => { btn.textContent = 'Select & Ctrl+C'; });
    }

    function openLightbox(src, alt) {
      const img = document.getElementById('lightbox-img');
      img.src = src; img.alt = alt || '';
      document.getElementById('lightbox-modal').classList.add('open');
    }

    function closeModal(id) { document.getElementById(id).classList.remove('open'); }

    // Search
    function openSearch() {
      document.getElementById('search-modal').classList.add('open');
      const inp = document.getElementById('search-input');
      inp.focus(); inp.select();
      runSearch(inp.value);
    }
    function runSearch(q) {
      const res = document.getElementById('search-results');
      q = (q || '').trim().toLowerCase();
      if (q.length < 2) {
        res.innerHTML = '<div style="color:var(--text-soft);font-size:13px;padding:8px;">Type at least 2 characters to search across all 11 modules &amp; 100+ Q&amp;As…</div>';
        return;
      }
      const hits = [];
      for (const m of MODULES) {
        const lines = m.markdown.split(/\r?\n/);
        for (const l of lines) {
          if (l.toLowerCase().includes(q) && !l.startsWith('```')) {
            const clean = l.replace(/[#*_`<>]/g, '').trim();
            if (clean.length > 4) hits.push({ modId: m.id, modTitle: m.title, text: clean.slice(0, 140) });
          }
          if (hits.filter(h => h.modId === m.id).length >= 3) break;
        }
      }
      if (!hits.length) {
        res.innerHTML = '<div style="color:var(--text-soft);font-size:13px;padding:8px;">No matches found.</div>';
        return;
      }
      res.innerHTML = hits.slice(0, 24).map(h =>
        `<button class="search-hit" onclick="closeModal('search-modal');openModule('${h.modId}')">` +
        `<div class="search-hit-mod">${esc(h.modTitle)}</div>` +
        `<div class="search-hit-txt">${esc(h.text)}</div></button>`
      ).join('');
    }

    // Flashcards
    function openFlashcards(scope) {
      const sel = document.getElementById('flash-scope');
      if (scope) sel.value = scope;
      const mode = sel.value;
      flashDeck = allQuestions.filter(q => {
        if (mode === 'current') return q.modId === currentId;
        if (mode === 'review') return state.quiz[q.key] === 'review';
        return true;
      });
      // Fisher-Yates shuffle
      for (let i = flashDeck.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [flashDeck[i], flashDeck[j]] = [flashDeck[j], flashDeck[i]];
      }
      flashIdx = 0;
      document.getElementById('flash-modal').classList.add('open');
      renderFlash();
    }
    function renderFlash() {
      const meta = document.getElementById('flash-meta');
      const fq = document.getElementById('flash-q');
      const fa = document.getElementById('flash-a');
      fa.classList.remove('show');
      if (!flashDeck.length) {
        meta.textContent = '0 cards';
        fq.textContent = 'No questions in this filter yet — try "All Modules"!';
        fa.innerHTML = '';
        return;
      }
      const card = flashDeck[flashIdx];
      meta.textContent = `Card ${flashIdx + 1} / ${flashDeck.length} · ${card.modTitle}`;
      fq.innerHTML = parseInline(card.q);
      fa.innerHTML = card.a.replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    }

    // Theme & Controls
    function applyTheme() {
      document.documentElement.setAttribute('data-theme', state.theme);
      document.documentElement.style.setProperty('--content-size', state.fontSize + 'px');
      document.getElementById('btn-theme').textContent = state.theme === 'dark' ? '☀️' : '🌙';
    }

    document.getElementById('btn-theme').onclick = () => {
      state.theme = state.theme === 'dark' ? 'light' : 'dark';
      saveState(); applyTheme();
    };
    document.getElementById('btn-font-dec').onclick = () => {
      state.fontSize = Math.max(13, state.fontSize - 1);
      saveState(); applyTheme();
    };
    document.getElementById('btn-font-inc').onclick = () => {
      state.fontSize = Math.min(20, state.fontSize + 1);
      saveState(); applyTheme();
    };
    document.getElementById('btn-sidebar').onclick = () => {
      if (window.innerWidth <= 860) document.body.classList.toggle('mobile-nav-open');
      else document.body.classList.toggle('focus-mode');
    };
    document.getElementById('btn-search').onclick = openSearch;
    document.getElementById('search-input').oninput = e => runSearch(e.target.value);
    document.getElementById('btn-flash').onclick = () => openFlashcards('current');
    document.getElementById('flash-scope').onchange = () => openFlashcards();
    document.getElementById('flash-reveal').onclick = () => document.getElementById('flash-a').classList.toggle('show');
    document.getElementById('flash-prev').onclick = () => { if (flashDeck.length) { flashIdx = (flashIdx - 1 + flashDeck.length) % flashDeck.length; renderFlash(); } };
    document.getElementById('flash-next').onclick = () => { if (flashDeck.length) { flashIdx = (flashIdx + 1) % flashDeck.length; renderFlash(); } };
    document.getElementById('flash-mark-ok').onclick = () => {
      if (!flashDeck.length) return;
      state.quiz[flashDeck[flashIdx].key] = 'ok'; saveState(); renderSidebar();
      flashIdx = (flashIdx + 1) % flashDeck.length; renderFlash();
    };
    document.getElementById('flash-mark-rev').onclick = () => {
      if (!flashDeck.length) return;
      state.quiz[flashDeck[flashIdx].key] = 'review'; saveState(); renderSidebar();
      flashIdx = (flashIdx + 1) % flashDeck.length; renderFlash();
    };
    document.getElementById('btn-reset').onclick = () => {
      if (!confirm('Reset all completed modules, quiz scores, checklists, and scorecard ratings?')) return;
      state.completed = {}; state.quiz = {}; state.tasks = {}; state.scores = {};
      saveState(); renderModule(currentId);
    };

    window.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openSearch(); }
      if (e.key === 'Escape') { ['search-modal','lightbox-modal','flash-modal'].forEach(closeModal); }
    });
    window.addEventListener('scroll', () => {
      const h = document.documentElement;
      const pct = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight) * 100;
      document.getElementById('read-progress').style.width = Math.min(100, pct) + '%';
    });

    // Boot
    applyTheme();
    indexAllQuestions();
    renderModule(currentId);
  </script>
</body>
</html>
'@

$finalHtml = $html.Replace('__COURSE_JSON__', $json)
[System.IO.File]::WriteAllText($outFile, $finalHtml, $utf8NoBom)
Write-Output ("BUILT OK: {0} ({1:N0} bytes, {2} modules)" -f $outFile, (Get-Item $outFile).Length, $payload.Count)
