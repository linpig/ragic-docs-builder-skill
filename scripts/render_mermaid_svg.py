#!/usr/bin/env python3
import subprocess
import os
import time

html_content = """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <script type="module">
    import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
    mermaid.initialize({
      startOnLoad: false,
      theme: 'base',
      themeVariables: {
        darkMode: true,
        background: '#121214',
        mainBkg: '#1A1A1E',
        nodeBorder: '#FFC326',
        clusterBkg: '#161619',
        clusterBorder: '#2C2C33',
        defaultLinkColor: '#FFC326',
        titleColor: '#FFC326',
        edgeLabelBackground: '#1A1A1E',
        actorBorder: '#FFC326',
        actorBkg: '#1A1A1E',
        actorTextColor: '#F8F8FA',
        signalColor: '#FFC326',
        signalTextColor: '#F8F8FA',
        textColor: '#F8F8FA',
        lineColor: '#FFC326',
        fontFamily: 'Avenir, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
        fontSize: '14px'
      }
    });

    const chart = `flowchart TD
    subgraph P1["1. 商機與案場資料 (CRM)"]
        A1["客戶資料 (basic-info/4)"] --> A2["案場地址與聯絡窗口 (basic-info/5)"]
    end

    subgraph P2["2. 估算報價與成案 (Quotation)"]
        B1["工程工種庫 (ME/EQ/RP/DK/EV)"] --> B3["報價單 (project/2)"]
        B2["材料庫存價格 (storage/3)"] --> B3
        B3 --"點擊【成立專案】"--> C1["正式專案主檔 (project/3)<br/>(PN-yyMM000)"]
    end

    subgraph P3["3. 專案履約與派工 (Dispatch)"]
        C1 --> C2["師傅工作日誌 (project/5)<br/>(CIN-000000 / 現場回報)"]
        C1 --> D1["專案外包發包 (project/9)<br/>(SCON- / 專業工種)"]
    end

    subgraph P4["4. 倉儲供應鏈 (Material SCM)"]
        E1["採購單 (PO-)"] --> E2["進貨入庫單 (SI-)"]
        E2 --> E3["庫存儲位 (storage/4)"]
        E3 --> E4["出庫領料單 (SO-)<br/>(綁定專案與日誌)"]
        E4 --"工畢剩料"--> E5["【歸還入庫】/ 庫存調整"]
    end

    subgraph P5["5. 專案外包計價 (Subcontract)"]
        D1 --> F1["外包請款表 (X-)<br/>(完工比例檢核)"]
        F1 --> F2["財務出納匯款"]
    end

    subgraph P6["6. 請款結算與電子發票 (Billing)"]
        C1 --> G1["工程請款單 (RE-)<br/>(分期合約款)"]
        G1 --> G2["收款單 / 現金收入"]
        G2 --> G3["綠界 ECPay 電子發票<br/>(API 自動加密開立)"]
    end

    E4 -.->|物料消耗| C2
    C2 -.->|驗收結案| G1`;

    async function run() {
      const { svg } = await mermaid.render('mermaid-chart', chart);
      document.getElementById('output').innerHTML = svg;
      document.getElementById('status').innerText = 'READY';
    }
    run();
  </script>
</head>
<body style="background: #121214;">
  <div id="status">LOADING</div>
  <div id="output"></div>
</body>
</html>
"""

with open("manual-site/temp_mermaid.html", "w", encoding="utf-8") as f:
    f.write(html_content)

chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
cmd = [
    chrome,
    "--headless=new",
    "--disable-gpu",
    "--virtual-time-budget=5000",
    "--dump-dom",
    "file://" + os.path.abspath("manual-site/temp_mermaid.html")
]

res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
dom = res.stdout

if '<svg id="mermaid-chart"' in dom or '<svg' in dom:
    start_idx = dom.find('<svg')
    end_idx = dom.find('</svg>') + 6
    svg = dom[start_idx:end_idx]
    with open("manual-site/src/components/FlowchartOverview.astro", "w", encoding="utf-8") as f:
        f.write(f'''---
---
<div class="mermaid-diagram-container">
{svg}
</div>
''')
    print("SUCCESS: Flowchart SVG rendered! Length:", len(svg))
else:
    print("FAILED to find SVG in dom. Output was:")
    print(dom[:500])
