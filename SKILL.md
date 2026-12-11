---
name: ragic-docs-builder
description: Use when analyzing, generating, formatting, styling, and deploying modern interactive documentation and testing operation manuals for Ragic ERP/business applications. Includes Ragic schema extraction, Starlight wide-canvas setup, Knockers brand design, Vercel Edge Web login UI (30-day cookie auth), zero-hallucination doc linter, and production deployment.
---

# Ragic Docs Builder (Ragic 操作手冊生成與發布技能)

`ragic-docs-builder` 專門用於將 Ragic 系統（`.ragic` 套件檔、NUI 表單定義或 live 帳號）轉換為符合現代視覺設計、結構嚴謹且具備輕量登入驗證的**「線上互動式測試與營運操作手冊站」**。

---

## 核心設計理念與職責邊界

- **與 `ragic-app-builder` 的分工**：
  - `ragic-app-builder`：負責 Ragic 系統內部的 Schema 建立、NUI 修改、Workflow JavaScript、Action Buttons 配置與套件打包（**打造系統**）。
  - `ragic-docs-builder`：負責從 Ragic 系統萃取業務責任鏈、生成高密度結構化 SOP 手冊、注入 Knockers 現代暗色設計、執行零腦補嚴格校驗、配置邊緣 Web 登入門禁並部署上線（**交付手冊**）。
- **零腦補原則 (Zero-Hallucination Policy)**：
  手冊嚴禁憑通用 ERP 經驗憑空捏造或「腦補」出系統不存在的欄位（如規格容量、計量單位、採購箱數等）。所有表單欄位、下拉選單選項、業務常數門檻（如即期品天數）必須 100% 精確對齊 Ragic NUI 定義與 `f=` 公式。
- **拒絕空洞截圖，專注結構化業務邏輯**：
  手冊不依賴容易過時的靜態介面截圖，而是提供**端到端操作步驟（Steps）**、**結構化欄位填寫對照表**、**真實業務種子範例值**，以及**動作按鈕連動與防錯檢核說明**。

---

## 6 步端到端作業流程 (The 6-Step Pipeline)

```text
1. 版本解析與深度 Schema 提取 ➔ 2. 真實種子資料萃取 ➔ 3. 零腦補 SOP 手冊生成 ➔ 4. Zero-Hallucination 閘門校驗 ➔ 5. 文檔站骨架與視覺注入 ➔ 6. Edge 登入門禁與 Vercel 發布
```

### 第一步：Ragic 版本自動判定與 Schema 深度提取 (Resolve & Extract)

在產生手冊前，系統必須能精確判斷哪一份 `.ragic` 是當前最新版本，並進行無失真的深度解析。

#### 1. 版本判定邏輯（依據專案 `AGENTS.md` 規範）
在專業 Ragic 專案中，**絕對不能**直接依賴目錄修改時間（mtime）或字串字母排序（例如字母排序會誤判 `v210_9` > `v210_68`）：
- **線上已驗收正式基準 (Canonical Baseline)**：
  - 固定為 `packages/current.ragic`，代表目前已於生產環境匯入、通過 API/UI 驗收並執行的穩定基準。
- **最新開發末端版 (Active Release Tip)**：
  - 位於 `releases/<version>/`，代表最新建置出的 monotonic release 套件。
  - **唯一權威判定規則**：掃描所有 `releases/*/manifest*.json`，排除 `status == "SUPERSEDED"` 或 `superseded_by != null` 的舊版，並透過整數數值陣列比對（`version_key("v210.68") -> (210, 68)`）求出唯一的最高末端節點。

#### 2. 一鍵自動解析與深度提取
執行內建工具鏈：
```bash
# 1. 檢視最新 Active Release Tip 與線上 Canonical 之對照
python3 scripts/resolve_latest_ragic.py --mode both

# 2. 深度提取 Schema 並輸出 Prompt 專用 Markdown 規範手冊
python3 scripts/extract_ragic_schema.py $(python3 scripts/resolve_latest_ragic.py --path-only) --format markdown -o ragic_schema_ref.md
```

深度提取核心亮點：
1. **主表欄位與商品明細子表格（Subtables）嚴格隔離**：精確解析 `ST,` 行，將母表表頭欄位與明細列欄位清晰分組，杜絕欄位混淆。
2. **`f=` 計算公式與常數完整捕捉**：安全解析包含逗號與巢狀邏輯的計算公式（如 `f=IF(E3<0,'已過期',IF(E3<=90,'即期預警','正常'))`），完整保留業務門檻常數。
3. **`S,` 下拉選單選項清單提取**：自動擷取所有選單欄位的精確選項清單。
4. **Link & Load 關聯追蹤**：標記各欄位的選單來源表（Link），以及從哪一個欄位連動帶入（Load from）。
5. **Action Buttons 與轉單流程**：解析所有動作按鈕與 `copyAsUnsavedData` 轉單目標表單。

---

### 第二步：真實業務種子資料萃取 (Grounding & Scenario Data)

為了杜絕手冊出現「晨光文具、A4影印紙、75ml、瓶」等與客戶實際行業脫節的假資料，手冊撰寫前必須先建立真實場景資料庫：

1. **從商品主檔 (`master/4`)、廠商主檔 (`master/3`)、客戶主檔 (`master/2`) 提取真實種子資料**。
2. **產製 `docs-site/src/content/docs/guide/00b-scenario-data.mdx`**：
   - 記錄真實產品名稱、標準訂購編號、真實規格包裝（如「一箱 12 盒、一盒 30 包」）、品牌名稱、常用交易幣別與稅別。
3. **全書所有章節表格中的「實戰範例值」必須 100% 引用本場景資料庫**。

---

### 第三步：生成標準化 MDX 手冊章節 (Generate SOP Manuals)

嚴格依循 [`references/manual-structure-template.md`](references/manual-structure-template.md) 藍圖撰寫各章節：

1. **零腦補五大核心鐵律**：
   - 🚫 **絕對嚴禁發明不存在的欄位**。
   - 🚫 **子表格與母表欄位嚴格隔離**。
   - 🚫 **業務常數門檻以 NUI 公式為準**（如即期品 <= 90 天，絕不憑印象寫 180 天）。
   - 🚫 **嚴格禁止脫離真實種子資料隨意造假**。
   - 👤 **作業角色視角**：明確指明作業角色（採購專員/倉管人員/業務專員/財務會計）與操作動線。
2. **標準作業流程步驟（`<Steps>`）與一鍵點擊複製（Click-to-Copy Chips）**：
   - 清楚標記欄位填寫順序，並將欄位細分至該表單之**「視覺分段區塊」（如【分段一：商品基本規格】）**，精準引導用戶「點進哪個分段、填寫哪些欄位」。
   - 標明按鈕方位：**「儲存」一律在左上方**；**「動作 & 報表」懸浮面板一律在右下角**。
   - **客製化報表按鈕一鍵直出規範**：Ragic 客製列印樣板（DOCX 顯盤、點陣三聯單、揀貨單）均直接掛載於右下角「動作 & 報表」面板中的【報表】區塊，指引必須明確寫為「直接點擊表單頁面右下角『動作 & 報表』面板中的【報表名稱】按鈕」，嚴禁誤導用戶進入上方工具選單。
   - **互動式點擊複製標籤**：SOP 步驟與對照表中所有範例代碼標籤（`` `範例值` ``）均整合 `copy-chip-enhancer.js`，滑鼠單擊即可自動將純文字寫入剪貼簿並彈出浮動膠囊提示，極致提升用戶邊看手冊邊在 Ragic 貼上登打的體驗。
   - **Action 動作按鈕一律實體化**：所有涉及推進系統流程之動作按鈕，必須採用實體化 3D 按鈕樣式（`<span class="ragic-btn ragic-btn-gold">⚡ 成立專案</span>`、`<span class="ragic-btn ragic-btn-save">💾 儲存 (Save)</span>`、`<span class="ragic-btn">⚡ 動作名稱</span>`）。
3. **欄位規格大表格「方案 B：預設折疊收合」（Collapsible Field Spec Block）**：
   - 為杜絕資訊過載與長度失控，長篇欄位對照大表格（40~60 欄位字典）**一律預設以 `<details class="field-spec-details">` 包覆收合**：
     ```html
     <details class="field-spec-details">
     <summary>📋 點擊展開完整欄位字典與規格對照表（供進階查閱）</summary>
     
     ### 【分段一：...】
     ...
     </details>
     ```
   - 日常端點用戶（業務、倉管）專注閱讀清爽的 SOP 與複製標籤；管理員與稽核人員需要查閱資料字典時，點擊即可一鍵展開。手冊主視覺長度大幅縮短 70% 以上。
4. **側邊欄選單去雜訊純化規範（Clean Sidebar Navigation Invariant）**：
   - `astro.config.mjs` 中的側邊欄標籤**一律 1:1 精確對齊 Ragic 系統原始頁籤與工作表名稱，嚴格禁止帶有括號 `(...)`、長句補充或冗餘副標題**。
   - 側邊欄頂層分組對齊 Ragic 頁籤（如 `基礎資料`、`採購與進貨`、`庫存與批號`、`銷售與出貨`）。
   - 單項名稱對齊 Ragic 工作表（如 `客戶主檔`、`採購在途單`、`銷貨出貨單`）。
   - 確保所有項目在窄邊欄皆維持單行呈現、不再換行折疊，與真實 ERP 系統形成直覺一致的心智模型。
5. **營運注意事項（Asides）**：
   - 使用 `:::caution` 標記常見防錯檢核要點。
   - 使用 `:::danger` 標記致命流程中斷點。
6. **Astro 5 Draft 防掉頁規範**：每篇 MDX frontmatter 必須明確獨立成行指定 `draft: false`。可執行 `scripts/ensure_draft_false.py` 一鍵巡檢。
7. **客戶導向「去工程化」用語規範**：
   - 嚴禁出現 `cs=5`、`Row 2`、`1004002` Field ID、`主鍵`、`Link & Load`、`後端 JS`、`原子化`、`端到端` 等工程用語。改用業務親切用語（如「全系統統一編號」、「選單選取」、「自動帶出相關資訊」、「標準作業流程」）。
---

### 第四步：Zero-Hallucination 閘門自動校驗 (Audit & Gate)

在發布手冊或交付使用者前，**必須執行自動化零腦補校驗器**：
```bash
python3 scripts/audit_docs_against_ragic.py --strict
```
- **檢核項目**：
  - 掃描所有 MDX 表格中列出的欄位名稱，與 Ragic 權威定義比對。
  - 若偵測到虛構欄位（如規格容量、計量單位等不存在欄位），直接標註紅字報警並中斷發布（Exit Code 1）。
  - 自動比對子表格欄位與主表欄位是否歸屬錯誤。
  - 自動比對關鍵業務常數是否與公式對齊。

---

### 第五步：文檔站骨架與 Knockers 視覺注入 (Style & Polish)

手冊基於 **Astro + Starlight** 建立，套用 [`references/knockers-design-starlight.md`](references/knockers-design-starlight.md) 設計規範：

1. **Knockers 品牌色盤**：曜石黑（`#121214`）、金黃品牌色（`#FFC326`）、深灰懸浮卡片（`#1A1A1E`）、冷灰細邊界（`#2C2C33`）。
2. **全寬舒適閱讀排版（Wide-Canvas Layout）**：內容寬度 100%，右側目錄欄固定 18.75rem（300px），主內容區自動填滿剩餘視窗寬度。
3. **首頁 Hero 大標防折行規格（大標不要斷行）與按鈕美化**：
   - 首頁大標設定 `white-space: nowrap !important` 與 `word-break: keep-all !important`。
   - 採用自適應流體字級 `font-size: clamp(1.2rem, 4.2vw, 3.25rem) !important`。
   - Hero Action 按鈕實體化：主按鈕（金黃底配立體投影）、次按鈕（深黑底配金框）。
4. **流程圖靜態向量預渲染（Pre-rendered SVG Component）**：
   - 透過 `scripts/render_mermaid_svg.py` 在本機利用無頭 Chrome 將 Mermaid 語法預先編譯為純 SVG 向量元件（如 `src/components/FlowchartOverview.astro`）。
   - 100% 零 client JS 依賴、零延遲、首屏秒開。

---

### 第六步：邊緣輕量 Web 登入門禁與 Vercel 部署 (Deploy & Verify)

1. **Edge Login Gate 部署**：
   - 依循 [`references/edge-login-auth.md`](references/edge-login-auth.md) 在專案根目錄部署 `middleware.js`。
   - 免資料庫、純靜態相容，未授權時呈現 Knockers 美觀登入介面，成功後簽發 30 天 Cookie。
   - **先設定帳密**：在 Vercel 設定 `DOCS_USER`、`DOCS_PASS` 環境變數（`npx vercel env add …`，見 `references/edge-login-auth.md` §4）。範本不含預設帳密，未設定時全站回應 503。
2. **部署至 Vercel Production**：
   ```bash
   npx vercel --scope <team-scope> --prod --yes
   ```
3. **五大完整驗收測試**：
   - [ ] **零腦補通過**：`python3 scripts/audit_docs_against_ragic.py` 100% 通過。
   - [ ] **未授權存取**：`curl -i https://<domain>/` 確認回傳 401 且 Body 呈現 HTML 登入介面。
   - [ ] **登入跳轉**：驗證帶有 `redirect` 參數時登入後精確重導向。
   - [ ] **大標不折行檢視**：驗證首頁 Hero 大標在不同裝置下皆完整單行呈現。
   - [ ] **安全登出**：造訪 `/logout` 確認 Cookie 清除並導回 `/login`。

---

## 內建參考與資源速查

- **標準章節模板**：[`references/manual-structure-template.md`](references/manual-structure-template.md)
- **視覺規範與 CSS**：[`references/knockers-design-starlight.md`](references/knockers-design-starlight.md)
- **登入驗證中介軟體**：[`references/edge-login-auth.md`](references/edge-login-auth.md)
- **版本解析工具**：`scripts/resolve_latest_ragic.py`
- **深度 Schema 提取工具**：`scripts/extract_ragic_schema.py`
- **零腦補校驗 Linter**：`scripts/audit_docs_against_ragic.py`
- **流程圖靜態 SVG 預渲染工具**：`scripts/render_mermaid_svg.py`
- **Action 動作按鈕實體化格式化工具**：`scripts/format_action_buttons.py`
- **Astro 5 Draft 安全檢核工具**：`scripts/ensure_draft_false.py`
- **開箱即用模板庫**：
  - `templates/middleware.js`（Edge 登入介面）
  - `templates/custom.css`（Knockers 滿版主題，內建實體化按鈕與流程圖容器樣式）
