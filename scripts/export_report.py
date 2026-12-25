"""HTML and Canvas visual report generator for Chesticles.

Generates a standalone, beautiful HTML coaching report with an interactive
HiDPI HTML5 canvas chessboard, vector pieces, move stepper, and quiz mode.
"""

import json
from pathlib import Path


def generate_html_report(coach_data, output_path):
    """Generates a self-contained HTML file containing the interactive coaching report."""
    data_json = json.dumps(coach_data)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Chesticles Coaching Report - {coach_data.get('username')}</title>
  <style>
    :root {{
      --bg: #0f1115;
      --card-bg: #181b22;
      --card-border: #282d37;
      --text-main: #f0f3f6;
      --text-muted: #8b949e;
      --primary: #388bfd;
      --green: #2ea043;
      --red: #f85149;
      --yellow: #e3b341;
      --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text-main);
      font-family: var(--font);
      line-height: 1.5;
      padding: 24px 16px;
    }}
    .container {{
      max-width: 1040px;
      margin: 0 auto;
    }}
    header {{
      margin-bottom: 24px;
      border-bottom: 1px solid var(--card-border);
      padding-bottom: 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }}
    h1 {{ font-size: 1.8rem; font-weight: 700; display: flex; align-items: center; gap: 8px; }}
    .badge {{
      background: #1f6feb26;
      color: #58a6ff;
      border: 1px solid #1f6feb;
      padding: 2px 10px;
      border-radius: 12px;
      font-size: 0.85rem;
    }}
    .grid-summary {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 16px;
    }}
    .card h3 {{
      font-size: 0.9rem;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: var(--text-muted);
      margin-bottom: 8px;
    }}
    .card .value {{
      font-size: 1.8rem;
      font-weight: 700;
      color: var(--text-main);
    }}
    .card .subtitle {{
      font-size: 0.85rem;
      color: var(--text-muted);
      margin-top: 4px;
    }}
    .tabs {{
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
      border-bottom: 1px solid var(--card-border);
      padding-bottom: 8px;
    }}
    .tab-btn {{
      background: transparent;
      border: none;
      color: var(--text-muted);
      font-size: 1rem;
      font-weight: 600;
      padding: 8px 16px;
      cursor: pointer;
      border-radius: 6px;
      transition: all 0.2s;
    }}
    .tab-btn.active {{
      background: #21262d;
      color: #fff;
    }}
    .tab-content {{ display: none; }}
    .tab-content.active {{ display: block; }}
    
    /* Interactive Chessboard Stepper */
    .stepper-layout {{
      display: grid;
      grid-template-columns: 440px 1fr;
      gap: 24px;
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 24px;
    }}
    @media (max-width: 860px) {{
      .stepper-layout {{ grid-template-columns: 1fr; }}
    }}
    .board-container {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12px;
    }}
    canvas#board {{
      width: 400px;
      height: 400px;
      border-radius: 6px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.4);
    }}
    .stepper-controls {{
      display: flex;
      gap: 8px;
      width: 100%;
      max-width: 400px;
    }}
    .btn {{
      flex: 1;
      background: #21262d;
      color: var(--text-main);
      border: 1px solid #30363d;
      padding: 8px 12px;
      border-radius: 6px;
      font-size: 0.9rem;
      cursor: pointer;
      font-weight: 500;
      text-align: center;
    }}
    .btn:hover {{ background: #30363d; }}
    .btn-primary {{
      background: #238636;
      border-color: #2ea043;
      color: #fff;
    }}
    .btn-primary:hover {{ background: #2ea043; }}
    .filter-pills {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 16px;
    }}
    .pill {{
      background: #161b22;
      border: 1px solid #30363d;
      color: var(--text-muted);
      padding: 4px 12px;
      border-radius: 16px;
      font-size: 0.85rem;
      cursor: pointer;
    }}
    .pill.active {{
      background: #1f6feb;
      border-color: #388bfd;
      color: #fff;
    }}
    .blunder-list {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      max-height: 280px;
      overflow-y: auto;
      margin-bottom: 16px;
      padding-right: 4px;
    }}
    .blunder-item {{
      background: #161b22;
      border: 1px solid #30363d;
      padding: 10px 12px;
      border-radius: 6px;
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      transition: border-color 0.2s;
    }}
    .blunder-item:hover, .blunder-item.active {{
      border-color: var(--primary);
      background: #1c2128;
    }}
    .explanation-box {{
      background: #161b22;
      border-left: 4px solid var(--red);
      padding: 12px 16px;
      border-radius: 0 6px 6px 0;
      margin-top: 12px;
    }}
    .explanation-box.best-mode {{
      border-left-color: var(--green);
    }}
    .table-container {{
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      text-align: left;
    }}
    th, td {{
      padding: 12px 14px;
      border-bottom: 1px solid var(--card-border);
    }}
    th {{
      color: var(--text-muted);
      font-size: 0.85rem;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }}
    tr:hover td {{
      background: #1c2128;
    }}
    .advice-card {{
      background: #161b22;
      border-left: 4px solid var(--primary);
      padding: 16px;
      border-radius: 0 6px 6px 0;
      margin-bottom: 12px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>♟️ Chesticles Coaching Report</h1>
        <div style="color: var(--text-muted); font-size: 0.9rem; margin-top: 4px;">
          Player: <strong>{coach_data.get('username')}</strong> {f"| Rival: <strong>{coach_data.get('rival_username')}</strong>" if coach_data.get('rival_username') else ""}
        </div>
      </div>
      <span class="badge">{coach_data.get('total_games', 0)} Games Analyzed</span>
    </header>

    <div class="grid-summary">
      <div class="card">
        <h3>Win Rate</h3>
        <div class="value">{coach_data.get('win_rate', 0)}%</div>
        <div class="subtitle">{coach_data.get('wins', 0)}W - {coach_data.get('losses', 0)}L - {coach_data.get('draws', 0)}D</div>
      </div>
      <div class="card">
        <h3>Blunder Rate</h3>
        <div class="value" style="color: var(--red);">{coach_data.get('blunders_per_game', 0)}</div>
        <div class="subtitle">major blunders per game</div>
      </div>
      <div class="card">
        <h3>#1 Leak</h3>
        <div class="value" style="font-size: 1.4rem;">{coach_data.get('top_leak_name', 'Hanging Pieces')}</div>
        <div class="subtitle">{coach_data.get('top_leak_pct', 0)}% of all lost material</div>
      </div>
      <div class="card">
        <h3>Move 10 Standing</h3>
        <div class="value" style="color: {'var(--green)' if str(coach_data.get('avg_m10_eval', '')).startswith('+') else 'var(--yellow)'};">{coach_data.get('avg_m10_eval', '0.0')}</div>
        <div class="subtitle">average opening score</div>
      </div>
    </div>

    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('blunders')">Interactive Blunder Replay</button>
      <button class="tab-btn" onclick="switchTab('openings')">Opening Scorecard</button>
      <button class="tab-btn" onclick="switchTab('habits')">Actionable Coaching Habits</button>
    </div>

    <!-- Blunder Replay Tab -->
    <div id="tab-blunders" class="tab-content active">
      <div class="filter-pills" id="filters">
        <button class="pill active" onclick="setFilter('all')">All Blunders</button>
        <button class="pill" onclick="setFilter('hung')">Hung Pieces</button>
        <button class="pill" onclick="setFilter('opening')">Opening Slips</button>
        <button class="pill" onclick="setFilter('mate')">Mate in 1</button>
        {f'<button class="pill" onclick="setFilter(\'rival\')">vs {coach_data.get("rival_username")}</button>' if coach_data.get('rival_username') else ''}
      </div>

      <div class="stepper-layout">
        <div class="board-container">
          <canvas id="board" width="800" height="800"></canvas>
          <div class="stepper-controls">
            <button class="btn" onclick="stepMove('first')">⏮ First</button>
            <button class="btn" onclick="stepMove('prev')">◀ Prev</button>
            <button class="btn btn-primary" onclick="goToKeyMove()">⚡ Key Move</button>
            <button class="btn" onclick="stepMove('next')">Next ▶</button>
            <button class="btn" onclick="stepMove('last')">Last ⏭</button>
          </div>
          <div style="display: flex; gap: 8px; width: 100%; max-width: 400px; margin-top: 4px;">
            <button class="btn" id="toggle-arrow" onclick="togglePlayedVsBest()">Show: Played (Red)</button>
            <button class="btn" id="toggle-quiz" onclick="toggleQuizMode()">Quiz Mode: Off</button>
          </div>
        </div>

        <div>
          <h3 style="margin-bottom: 8px;">Select Blunder Position:</h3>
          <div class="blunder-list" id="blunder-list"></div>

          <div id="blunder-detail" class="card" style="margin-top: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span id="detail-move-title" style="font-weight: 700; font-size: 1.1rem;">-</span>
              <a id="detail-game-link" href="#" target="_blank" style="color: var(--primary); font-size: 0.85rem; text-decoration: none;">View on Chess.com ↗</a>
            </div>
            <div id="detail-explanation" class="explanation-box" style="margin-top: 12px;">
              -
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Opening Scorecard Tab -->
    <div id="tab-openings" class="tab-content">
      <div class="card table-container">
        <table>
          <thead>
            <tr>
              <th>Opening</th>
              <th>Color</th>
              <th>Games</th>
              <th>Record (W-L-D)</th>
              <th>Win %</th>
              <th>Move 10 Eval</th>
              <th>Castled</th>
              <th>Common Slip</th>
            </tr>
          </thead>
          <tbody id="openings-tbody"></tbody>
        </table>
      </div>
    </div>

    <!-- Coaching Habits Tab -->
    <div id="tab-habits" class="tab-content">
      <div id="habits-container"></div>
    </div>
  </div>

  <script>
    const COACH_DATA = {data_json};
    let currentFilter = 'all';
    let currentIndex = 0;
    let currentStep = 0;
    let showBest = false;
    let quizMode = false;

    const boardCanvas = document.getElementById('board');
    const ctx = boardCanvas.getContext('2d');

    // Vector Piece Drawing
    function drawPiece(ctx, piece, x, y, size) {{
      const color = piece === piece.toUpperCase() ? '#FFFFFF' : '#1A1A1A';
      const outline = piece === piece.toUpperCase() ? '#1A1A1A' : '#F2F2F2';
      const type = piece.toLowerCase();

      ctx.save();
      ctx.translate(x + size/2, y + size/2);
      ctx.scale(size/80, size/80);

      ctx.fillStyle = color;
      ctx.strokeStyle = outline;
      ctx.lineWidth = 4;
      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';

      ctx.beginPath();
      if (type === 'p') {{
        ctx.arc(0, -14, 11, 0, Math.PI * 2);
        ctx.moveTo(-12, 18);
        ctx.lineTo(-7, -4);
        ctx.lineTo(7, -4);
        ctx.lineTo(12, 18);
        ctx.closePath();
      }} else if (type === 'n') {{
        ctx.moveTo(-18, 22);
        ctx.lineTo(-14, 0);
        ctx.lineTo(-20, -10);
        ctx.lineTo(-10, -22);
        ctx.lineTo(12, -22);
        ctx.lineTo(16, -10);
        ctx.lineTo(12, 6);
        ctx.lineTo(18, 22);
        ctx.closePath();
      }} else if (type === 'b') {{
        ctx.arc(0, -24, 4, 0, Math.PI * 2);
        ctx.moveTo(-14, 22);
        ctx.lineTo(-12, 2);
        ctx.quadraticCurveTo(-14, -18, 0, -20);
        ctx.quadraticCurveTo(14, -18, 12, 2);
        ctx.lineTo(14, 22);
        ctx.closePath();
      }} else if (type === 'r') {{
        ctx.rect(-16, -18, 32, 10);
        ctx.moveTo(-14, -8);
        ctx.lineTo(-12, 18);
        ctx.lineTo(12, 18);
        ctx.lineTo(14, -8);
        ctx.closePath();
      }} else if (type === 'q') {{
        ctx.arc(0, -24, 4, 0, Math.PI * 2);
        ctx.arc(-16, -18, 3, 0, Math.PI * 2);
        ctx.arc(16, -18, 3, 0, Math.PI * 2);
        ctx.moveTo(-16, 22);
        ctx.lineTo(-18, -10);
        ctx.lineTo(-8, 6);
        ctx.lineTo(0, -16);
        ctx.lineTo(8, 6);
        ctx.lineTo(18, -10);
        ctx.lineTo(16, 22);
        ctx.closePath();
      }} else if (type === 'k') {{
        // Cross
        ctx.moveTo(0, -26); ctx.lineTo(0, -18);
        ctx.moveTo(-4, -22); ctx.lineTo(4, -22);
        ctx.moveTo(-16, 22);
        ctx.lineTo(-14, -6);
        ctx.quadraticCurveTo(-16, -14, 0, -14);
        ctx.quadraticCurveTo(16, -14, 14, -6);
        ctx.lineTo(16, 22);
        ctx.closePath();
      }}
      // Base
      ctx.rect(-20, 20, 40, 6);
      ctx.stroke();
      ctx.fill();
      ctx.restore();
    }}

    function renderBoard(fen, flipped, lastMove, arrow) {{
      const size = boardCanvas.width;
      const sq = size / 8;
      ctx.clearRect(0, 0, size, size);

      // Squares
      for (let r = 0; r < 8; r++) {{
        for (let f = 0; f < 8; f++) {{
          const isLight = (r + f) % 2 === 0;
          ctx.fillStyle = isLight ? '#EEE6D8' : '#9C8B78';
          ctx.fillRect(f * sq, r * sq, sq, sq);
        }}
      }}

      // Last move highlight
      if (lastMove) {{
        const [fSq, tSq] = lastMove;
        [fSq, tSq].forEach(s => {{
          if (!s) return;
          const col = s.charCodeAt(0) - 97;
          const row = 8 - parseInt(s[1]);
          const x = (flipped ? 7 - col : col) * sq;
          const y = (flipped ? 7 - row : row) * sq;
          ctx.fillStyle = 'rgba(232, 197, 71, 0.55)';
          ctx.fillRect(x, y, sq, sq);
        }});
      }}

      // Pieces from FEN
      const rows = fen.split(' ')[0].split('/');
      for (let r = 0; r < 8; r++) {{
        let f = 0;
        for (const ch of rows[r]) {{
          if (ch >= '1' && ch <= '8') {{
            f += parseInt(ch);
          }} else {{
            const x = (flipped ? 7 - f : f) * sq;
            const y = (flipped ? 7 - r : r) * sq;
            drawPiece(ctx, ch, x, y, sq);
            f++;
          }}
        }}
      }}

      // Arrows
      if (arrow && !quizMode) {{
        const [fSq, tSq, color] = arrow;
        if (fSq && tSq) {{
          const c1 = fSq.charCodeAt(0) - 97;
          const r1 = 8 - parseInt(fSq[1]);
          const c2 = tSq.charCodeAt(0) - 97;
          const r2 = 8 - parseInt(tSq[1]);

          const x1 = (flipped ? 7 - c1 : c1) * sq + sq/2;
          const y1 = (flipped ? 7 - r1 : r1) * sq + sq/2;
          const x2 = (flipped ? 7 - c2 : c2) * sq + sq/2;
          const y2 = (flipped ? 7 - r2 : r2) * sq + sq/2;

          ctx.save();
          ctx.strokeStyle = color;
          ctx.fillStyle = color;
          ctx.lineWidth = 8;
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.stroke();

          // Arrowhead
          const angle = Math.atan2(y2 - y1, x2 - x1);
          ctx.beginPath();
          ctx.moveTo(x2, y2);
          ctx.lineTo(x2 - 20 * Math.cos(angle - Math.PI / 6), y2 - 20 * Math.sin(angle - Math.PI / 6));
          ctx.lineTo(x2 - 20 * Math.cos(angle + Math.PI / 6), y2 - 20 * Math.sin(angle + Math.PI / 6));
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }}
      }}
    }}

    function getFilteredBlunders() {{
      const all = COACH_DATA.key_blunders || [];
      if (currentFilter === 'all') return all;
      if (currentFilter === 'hung') return all.filter(b => b.primary_tag && b.primary_tag.includes('hung'));
      if (currentFilter === 'opening') return all.filter(b => b.phase === 'opening');
      if (currentFilter === 'mate') return all.filter(b => b.primary_tag && b.primary_tag.includes('mate'));
      if (currentFilter === 'rival') return all.filter(b => b.opp && b.opp.toLowerCase() === (COACH_DATA.rival_username || '').toLowerCase());
      return all;
    }}

    function renderBlunderList() {{
      const container = document.getElementById('blunder-list');
      container.innerHTML = '';
      const blunders = getFilteredBlunders();

      blunders.forEach((b, idx) => {{
        const item = document.createElement('div');
        item.className = 'blunder-item' + (idx === currentIndex ? ' active' : '');
        item.onclick = () => selectBlunder(idx);
        item.innerHTML = `
          <div>
            <strong>${{b.moveno}}. ${{b.played_san}}</strong> (${{b.phase}})
            <div style="font-size:0.8rem; color:var(--text-muted);">${{b.date}} vs ${{b.opp}}</div>
          </div>
          <span style="color:var(--red); font-weight:700;">-${{(b.loss/100).toFixed(1)}}</span>
        `;
        container.appendChild(item);
      }});

      if (blunders.length > 0) {{
        updateBlunderView();
      }}
    }}

    function selectBlunder(idx) {{
      currentIndex = idx;
      const blunders = getFilteredBlunders();
      if (blunders[currentIndex]) {{
        currentStep = blunders[currentIndex].key_step || 0;
      }}
      renderBlunderList();
    }}

    function updateBlunderView() {{
      const blunders = getFilteredBlunders();
      const b = blunders[currentIndex];
      if (!b) return;

      const isFlipped = b.color === 'Black';
      const steps = b.steps || [];
      const step = steps[currentStep] || {{ fen: b.fen_before, last: null }};

      let arrow = null;
      if (currentStep === b.key_step) {{
        if (showBest) {{
          arrow = [b.best_from, b.best_to, 'rgba(46, 160, 67, 0.9)'];
        }} else {{
          arrow = [b.played_from, b.played_to, 'rgba(248, 81, 73, 0.9)'];
        }}
      }}

      renderBoard(step.fen, isFlipped, step.last, arrow);

      // Detail card
      document.getElementById('detail-move-title').innerText = `${{b.moveno}}. ${{showBest ? b.best_san + ' (Better)' : b.played_san + ' (Blunder)'}} [Eval: ${{b.before_fmt}} → ${{b.after_fmt}}]`;
      document.getElementById('detail-game-link').href = b.analysis_url || b.url;
      document.getElementById('detail-game-link').innerText = 'Analyze Move on Chess.com ↗';

      const exp = document.getElementById('detail-explanation');
      if (quizMode) {{
        exp.className = 'explanation-box';
        exp.innerHTML = '<strong>Quiz Mode:</strong> Can you spot the best move in this position? Turn off Quiz Mode to check the engine solution!';
      }} else if (showBest) {{
        exp.className = 'explanation-box best-mode';
        exp.innerHTML = `<strong>Play this instead:</strong> ${{b.best_san}} is much stronger.<br>${{b.explanation}}`;
      }} else {{
        exp.className = 'explanation-box';
        exp.innerHTML = `<strong>What you played:</strong> ${{b.played_san}}<br>${{b.explanation}}`;
      }}
    }}

    function stepMove(action) {{
      const blunders = getFilteredBlunders();
      const b = blunders[currentIndex];
      if (!b || !b.steps) return;

      if (action === 'first') currentStep = 0;
      else if (action === 'prev') currentStep = Math.max(0, currentStep - 1);
      else if (action === 'next') currentStep = Math.min(b.steps.length - 1, currentStep + 1);
      else if (action === 'last') currentStep = b.steps.length - 1;

      updateBlunderView();
    }}

    function goToKeyMove() {{
      const blunders = getFilteredBlunders();
      const b = blunders[currentIndex];
      if (b) {{
        currentStep = b.key_step || 0;
        updateBlunderView();
      }}
    }}

    function togglePlayedVsBest() {{
      showBest = !showBest;
      document.getElementById('toggle-arrow').innerText = showBest ? 'Show: Better (Green)' : 'Show: Played (Red)';
      updateBlunderView();
    }}

    function toggleQuizMode() {{
      quizMode = !quizMode;
      document.getElementById('toggle-quiz').innerText = quizMode ? 'Quiz Mode: ON' : 'Quiz Mode: Off';
      updateBlunderView();
    }}

    function setFilter(filter) {{
      currentFilter = filter;
      currentIndex = 0;
      document.querySelectorAll('#filters .pill').forEach(p => p.classList.remove('active'));
      event.target.classList.add('active');
      renderBlunderList();
    }}

    function switchTab(tabId) {{
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      event.target.classList.add('active');
      document.getElementById('tab-' + tabId).classList.add('active');
    }}

    // Populate Openings
    function populateOpenings() {{
      const tbody = document.getElementById('openings-tbody');
      tbody.innerHTML = '';
      (COACH_DATA.openings || []).forEach(o => {{
        const tr = document.createElement('tr');
        const slipText = o.top_slips && o.top_slips[0] ? `Move ${{o.top_slips[0].moveno}}: ${{o.top_slips[0].played}} (better ${{o.top_slips[0].best}})` : '-';
        tr.innerHTML = `
          <td><strong>${{o.name}}</strong></td>
          <td>${{o.color}}</td>
          <td>${{o.games_count}}</td>
          <td>${{o.wins}}W - ${{o.losses}}L - ${{o.draws}}D</td>
          <td><strong style="color:${{o.win_pct >= 50 ? 'var(--green)' : 'var(--yellow)'}}">${{o.win_pct}}%</strong></td>
          <td>${{o.avg_move_10_eval ? (o.avg_move_10_eval/100).toFixed(1) : '-'}}</td>
          <td>${{o.castled_pct}}%</td>
          <td style="font-size:0.85rem; color:var(--text-muted);">${{slipText}}</td>
        `;
        tbody.appendChild(tr);
      }});
    }}

    // Populate Habits
    function populateHabits() {{
      const container = document.getElementById('habits-container');
      container.innerHTML = '';
      (COACH_DATA.actionable_habits || []).forEach((h, i) => {{
        const div = document.createElement('div');
        div.className = 'advice-card';
        div.innerHTML = `
          <h3 style="color:var(--text-main); margin-bottom:4px;">Rule #${{i+1}}: ${{h.title}}</h3>
          <p style="color:var(--text-muted);">${{h.description}}</p>
        `;
        container.appendChild(div);
      }});
    }}

    // Init
    window.onload = () => {{
      renderBlunderList();
      populateOpenings();
      populateHabits();
    }};
  </script>
</body>
</html>
"""

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(html_content, encoding="utf-8")
    print(f"[report] Standalone interactive report generated at: {out_file.resolve()}")
    return str(out_file.resolve())
