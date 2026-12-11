# Ragic Docs Builder Skill

> 專為 Ragic ERP 與各類企業營運系統打造之**「現代化線上互動操作手冊與測試站」**生成、排版美化與邊緣發布技能。

適用於將 Ragic 系統（`.ragic` 套件檔、NUI 表單定義或 live 帳號）轉換為結構嚴謹、具備全業務責任鏈、高品質擬真按鈕，並搭載 Vercel Edge 30 天免密登入門禁的現代化文檔站（Astro v5 + Starlight + Knockers Design System）。

---

## 🌟 核心特點與設計理念

1. **拒絕空洞截圖，專注結構化業務邏輯**：
   * 手冊不依賴容易過時的靜態介面截圖，而是提供**標準作業流程步驟（Steps）**、**結構化欄位填寫對照表**、**可直接複製貼上的實戰範例值（Code Chips）**，以及**動作按鈕連動與重要防錯檢核說明**。
2. **全手冊客戶導向「去工程化」撰寫準則（Client-Centric Non-Technical Writing）**：
   * 操作手冊讀者為**客戶、業務、採購、倉管與財務同仁**，不是軟體工程師。
   * 徹底剔除工程底層代碼與技術名詞（如 `cs=5`、`Row 2`、`Ragic Field ID`、`主鍵`、`Link & Load`、`原子化`、`JS 引擎`、`拋轉`、`防呆`、`單頭單身`）。
   * 全面轉化為直觀親切的業務語言（如「全系統統一編號」、「選單選取 / 自動帶入」、「一鍵轉單」、「防錯保護機制」），給客戶最尊榮專業的閱讀體驗。
3. **全業務責任鏈流程圖（靜態向量預渲染）**：
   * 徹底廢棄傳統不穩定且體積龐大（5.5MB+）的 client-side Mermaid bundle。
   * 採用本機無頭 Chrome 於建置前將業務責任鏈預渲染為純向量 SVG 元件（`<FlowchartOverview />`），100% 零客戶端 JavaScript 依賴、首屏秒開，完美適配 Knockers 黑金沉浸主題。
4. **Action 動作按鈕全面實體化（Tactile 3D Buttons）**：
   * 內文所有流程推進動作（如 `【成立專案】`、`【商品出庫】`、`【全部收款】`、`【開發票】`、`【作廢發票】`、`【儲存】`）全面轉化為擬真立體 3D 軟體按鈕（`.ragic-btn` 家族），提供極致的辨識度與防錯導引。
5. **Knockers 品牌滿版畫布（Wide-Canvas Layout）**：
   * 突破 Starlight 預設雙側死白限制，寬度擴展為 100%，右側目錄固定於最邊緣，主內容區彈性伸展。
   * 首頁 Hero 大標防折行（Fluid Typography），大器優雅。
6. **邊緣免資料庫輕量登入門禁（Edge Login Gate）**：
   * 透過 Vercel Edge Middleware 接管流量，保持 Astro 純靜態高速建置（15 頁 6 秒完成）。
   * 登入後簽發 30 天安全 `HttpOnly; SameSite=Lax` Cookie，支援深層頁面自動重導向（Redirect Back）。

---

## 🛠️ 5 步標準作業流程 (The 5-Step Pipeline)

```text
1. Ragic Schema 智慧提取 ➔ 2. SOP 規格手冊生成 ➔ 3. 文檔站骨架與視覺注入 ➔ 4. Edge Web 登入門禁 ➔ 5. Vercel 自動化部署與驗證
```

1. **版本自動判定與 Schema 提取**：
   * 使用 `scripts/resolve_latest_ragic.py` 解析專案最新套件基準。
   * 使用 `scripts/extract_ragic_schema.py` 萃取模組、主表與明細清單、必填唯讀屬性、選單關聯與動作按鈕定義。
2. **生成標準化 MDX 手冊章節**：
   * 遵循 `references/manual-structure-template.md` 藍圖，嚴格落實「去工程化」用語規範，每章包含核心欄位表、商品明細清單與 Running Test Case 範例值。
   * 執行 `scripts/format_action_buttons.py` 確保全站動作按鈕實體化。
   * 執行 `scripts/ensure_draft_false.py` 確保 Astro 5 `draft: false` 防掉頁設定。
3. **視覺注入與靜態向量流程圖**：
   * 套用 `templates/custom.css`（Knockers 暗色與立體按鈕系統）。
   * 執行 `scripts/render_mermaid_svg.py` 將責任鏈編譯為純 SVG 元件。
4. **邊緣中介軟體門禁**：
   * 部署 `templates/middleware.js`，並在 Vercel 設定 `DOCS_USER`、`DOCS_PASS` 環境變數（範本不含預設帳密，未設定時全站回應 503）。
5. **Vercel 自動化生產部署**：
   * 執行 `npx vercel --prod --yes` 並設定自訂別名（Alias）。

---

## 📂 檔案目錄架構

```text
ragic-docs-builder-skill/
├── SKILL.md                          # 技能主指令、去工程化用語對照表與完整 SOP 操作規範
├── README.md                         # 技能說明與架構手冊
├── .gitignore
├── references/                       # 規範與架構指南
│   ├── edge-login-auth.md            # Edge 輕量登入驗證中介軟體規範
│   ├── knockers-design-starlight.md  # Knockers Design System 視覺與按鈕規範
│   └── manual-structure-template.md  # 標準章節結構藍圖與客戶導向去工程化撰寫指南
├── scripts/                          # 自動化腳本工具箱
│   ├── ensure_draft_false.py         # Astro 5 Draft 安全檢核防掉頁工具
│   ├── extract_ragic_schema.py       # Ragic .ragic 套件 Schema 智慧萃取器
│   ├── format_action_buttons.py      # Action 動作按鈕 3D 實體化批次轉換器
│   ├── render_mermaid_svg.py         # Mermaid 流程圖靜態 SVG 向量預渲染器
│   └── resolve_latest_ragic.py       # 最新單調遞增版本解析工具
└── templates/                        # 開箱即用模板庫
    ├── custom.css                    # 完整 Knockers 滿版與實體按鈕 CSS 主題
    └── middleware.js                 # 邊緣 30 天 Cookie 驗證中介軟體
```

---

## 💻 安裝與維護方式

### 1. 安裝至 Antigravity / Gemini CLI
```bash
# 複製至 Antigravity 個人設定目錄
rsync -av --delete --exclude=.git \
  /path/to/ragic-docs-builder-skill/ ~/.gemini/config/skills/ragic-docs-builder/
```

### 2. 安裝至 Codex
```bash
# 複製至 Codex skills 目錄
rsync -av --delete --exclude=.git \
  /path/to/ragic-docs-builder-skill/ ~/.codex/skills/ragic-docs-builder/
```

### 3. 維護原則
* **單一真相來源（Single Source of Truth）**：本 GitHub Repository 為唯一權威版本庫。
* 客戶專案專屬規則留在客戶專案內部；具備通用性、流程優化、去工程化文字標準或防錯機制的標準一律回寫本 Repository。

---

## 📄 授權條款

MIT License © 2026 [linpig](https://github.com/linpig)
