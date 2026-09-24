---
name: ragic-docs-builder
description: Use when analyzing, generating, formatting, styling, and deploying modern interactive documentation and testing operation manuals for Ragic ERP/business applications. Includes Ragic schema extraction, Starlight wide-canvas setup, Knockers brand design, Vercel Edge Web login UI (30-day cookie auth), and production deployment.
---

# Ragic Docs Builder (Ragic 操作手冊生成與發布技能)

`ragic-docs-builder` 專門用於將 Ragic 系統（`.ragic` 套件檔、NUI 表單定義或 live 帳號）轉換為符合現代視覺設計、結構嚴謹且具備輕量登入驗證的**「線上互動式測試與營運操作手冊站」**。

---

## 核心設計理念與職責邊界

- **與 `ragic-app-builder` 的分工**：
  - `ragic-app-builder`：負責 Ragic 系統內部的 Schema 建立、NUI 修改、Workflow JavaScript、Action Buttons 配置與套件打包（**打造系統**）。
  - `ragic-docs-builder`：負責從 Ragic 系統萃取業務責任鏈、生成高密度結構化 SOP 手冊、注入 Knockers 現代暗色設計、配置邊緣 Web 登入門禁並部署上線（**交付手冊**）。
- **拒絕空洞截圖，專注結構化業務邏輯**：
  手冊不依賴容易過時的靜態介面截圖，而是提供**端到端操作步驟（Steps）**、**結構化欄位填寫對照表**、**可直接複製貼上的實戰範例值**，以及**動作按鈕連動與防呆檢核說明**。

---

## 5 步端到端作業流程 (The 5-Step Pipeline)

```text
1. Ragic Schema 提取 ➔ 2. SOP 規格手冊生成 ➔ 3. 文檔站骨架與視覺注入 ➔ 4. Edge Web 登入門禁 ➔ 5. Vercel 自動化部署與驗證
```

### 第一步：Ragic 版本自動判定與 Schema 智慧提取 (Resolve & Extract)

在產生手冊前，系統必須能精確判斷哪一份 `.ragic` 是當前最新版本。

#### 1. 版本判定邏輯（依據專案 `AGENTS.md` 規範）
在專業 Ragic 專案中，**絕對不能**直接依賴目錄修改時間（mtime）或字串字母排序（例如字母排序會誤判 `v210_9` > `v210_68`）：
- **線上已驗收正式基準 (Canonical Baseline)**：
  - 固定為 `packages/current.ragic`，代表目前已於生產環境匯入、通過 API/UI 驗收並執行的穩定基準。
- **最新開發末端版 (Active Release Tip)**：
  - 位於 `releases/<version>/`，代表最新建置出的 monotonic release 套件。
  - **唯一權威判定規則**：掃描所有 `releases/*/manifest*.json`，排除 `status == "SUPERSEDED"` 或 `superseded_by != null` 的舊版，並透過整數數值陣列比對（`version_key("v210.68") -> (210, 68)`）求出唯一的最高末端節點。

#### 2. 一鍵自動解析最新版本
執行內建版本解析工具：
```bash
# 1. 檢視最新 Active Release Tip 與線上 Canonical 之對照
python3 scripts/resolve_latest_ragic.py --mode both

# 2. 自動傳遞最新套件路徑給 Schema 提取器（一鍵流水線）
python3 scripts/extract_ragic_schema.py $(python3 scripts/resolve_latest_ragic.py --path-only)
```

提取重點：
1. **模組與表單目錄**：取得各表單代號、名稱、母表與子表關係。
2. **Action Buttons 動作按鈕**：抓取所有 `K,{...}` 動作按鈕之名稱、觸發動作與適用權限。
3. **欄位屬性與資料類型**：分析必填（`must=1`）、唯讀（`ro=1`）、自動編號（`ag=`）、選項（Selection）與 Link & Load 關聯。

---

### 第二步：生成標準化 MDX 手冊章節 (Generate SOP Manuals)

嚴格依循 [`references/manual-structure-template.md`](references/manual-structure-template.md) 藍圖撰寫各章節：

1. **貫穿實戰範例**：全書必須設定一組連貫的測試實例（如「高山茶禮盒（山嵐食品 x 晨光團購）」），提供具體真實感，讓使用者能邊看邊登打。
2. **表單定位與功能說明**：明確點出表單路徑、編號前綴（如 `PRD-`、`ACT-`）與在全業務責任鏈中的位置。
3. **端到端操作步驟（`<Steps>`）**：
   - 清楚標記欄位填寫順序。
   - 標明按鈕方位：**「儲存」一律在左上方**；**「業務動作按鈕」一律在右下角**。
   - 針對大量提品或報價審核，務必補充**列表頁右上角「工具 ➔ 批次執行 ➔ 執行動作按鈕」**操作。
   - **Action 動作按鈕一律實體化**：嚴禁以單純中括號文字（如【成立專案】、【商品出庫】）帶過，所有涉及推進系統流程之動作按鈕，必須採用實體化 3D 按鈕樣式（`<span class="ragic-btn ragic-btn-gold">⚡ 成立專案</span>`、`<span class="ragic-btn ragic-btn-save">💾 儲存 (Save)</span>`、`<span class="ragic-btn">⚡ 動作名稱</span>`），提升視覺真實度與防呆指引。可執行 `scripts/format_action_buttons.py` 批次轉換。
4. **結構化欄位填寫規格指南**：
   - 分為「核心必填欄位」、「子表格欄位」與「系統自動產生／唯讀欄位」。
   - 每張表格最後一欄必須提供可直接複製貼上的實戰範例值（`code` 格式）。
5. **營運注意事項（Asides）**：
   - 使用 `:::caution` 標記常見防呆錯誤。
   - 使用 `:::danger` 標記致命流程中斷點（如未配置庫存導致訂單匯入被擋、售後案件未結案/作廢導致活動無法結團）。
6. **Astro 5 Draft 防掉頁規範**：每篇 MDX frontmatter 必須明確指定 `draft: false`，且分隔線 `---` 必須獨立成行（嚴禁 `---title:` 連在一起），避免生產編譯時靜態頁面被 docsLoader 自動剔除。可執行 `scripts/ensure_draft_false.py` 一鍵巡檢。

---

### 第三步：文檔站骨架與 Knockers 視覺注入 (Style & Polish)

手冊基於 **Astro + Starlight** 建立，套用 [`references/knockers-design-starlight.md`](references/knockers-design-starlight.md) 設計規範：

1. **Knockers 品牌色盤**：曜石黑（`#121214`）、金黃品牌色（`#FFC326`）、深灰懸浮卡片（`#1A1A1E`）、冷灰細邊界（`#2C2C33`）。
2. **全寬舒適閱讀排版（Wide-Canvas Layout）**：
   - 將內容寬度擴展為 100%，移除預設左側多餘留白。
   - 右側目錄欄固定為 18.75rem（300px），主內容區自動填滿剩餘視窗寬度，避免表格與流程圖擁擠。
3. **首頁 Hero 大標防折行規格（大標不要斷行）與按鈕美化**：
   - 針對首頁大標（`.hero h1`, `[data-page-title]`）設定 `white-space: nowrap !important` 與 `word-break: keep-all !important`。
   - 解除 7fr/4fr 雙欄限制，改為 `grid-template-columns: 1fr`。
   - 採用自適應流體字級 `font-size: clamp(1.2rem, 4.2vw, 3.25rem) !important`，確保在桌機、平板與手機均在一行內優雅呈現。
   - **Hero Action 按鈕實體化**：主按鈕（Primary）採用金黃底色、深黑字體與發光立體投影（Glow Effect）；次按鈕（Secondary）採用深黑底色配金色邊框。
4. **金色膠囊按鈕與實體化動作標籤**：按鈕圓角設為 `9999px`，內文動作標籤採用 3D 浮雕按鈕樣式。
5. **流程圖靜態向量預渲染（Pre-rendered SVG Component，拒絕 Client-side Mermaid Bundle）**：
   - **為何嚴禁使用傳統 client-side mermaid.js**：Starlight 的 Expressive Code 會將 ````mermaid```` 代碼塊封裝為 `<figure class="frame not-content"><pre data-language="mermaid">...`，導致瀏覽器端無法直接攔截；且 5.5MB+ 的 client bundle 經常因模組封裝、CDN 延遲或 hydration 衝突導致渲染失敗而掉成代碼純文字。
   - **標準建置方案**：透過 `scripts/render_mermaid_svg.py` 在本機利用無頭 Chrome 將 Mermaid 語法預先編譯為純 SVG 向量元件（如 `src/components/FlowchartOverview.astro`），並外包裝 `.mermaid-diagram-container` 容器。
   - **優勢**：在伺服端編譯時直接內嵌為乾淨 SVG，100% 零 client JS 依賴、零延遲、首屏秒開且深色 Knockers 主題完美適配。

---

### 第四步：邊緣輕量 Web 登入門禁 (Edge Login Gate)

依循 [`references/edge-login-auth.md`](references/edge-login-auth.md) 在專案根目錄部署 `middleware.js`：

1. **免資料庫、純靜態相容**：
   - 在 Vercel Edge 節點接管流量，不依賴 Astro SSR，保持 Astro 1.7 秒超高速純靜態編譯。
2. **Knockers 設計風格登入介面**：
   - 未授權時呈現美觀的 HTML 登入表單，包含帳號、密碼（附顯示/隱藏切換）、錯誤提示橫幅與安全說明。
3. **授權與體驗優化**：
   - 驗證成功後簽發 30 天安全 `HttpOnly; SameSite=Lax; Secure` Cookie。
   - 支援原網址自動跳轉（透過 hidden input 帶 `redirect` 參數，登入後自動導回想看的頁面）。
   - 支援 `/logout` 端點一鍵清空 Cookie 並回跳登入頁。

---

### 第五步：Vercel 自動化部署與線上驗收 (Deploy & Verify)

1. **部署至 Vercel Production**：
   ```bash
   npx vercel --scope <team-scope> --prod --yes
   ```
2. **綁定專案自訂別名（Alias）**：
   ```bash
   npx vercel alias set <deployment-url> <project-alias>.vercel.app --scope <team-scope>
   ```
3. **五大端到端驗收測試**：
   - [ ] **未授權存取**：`curl -i https://<domain>/` 確認回傳 401 且 Body 呈現 HTML 登入介面。
   - [ ] **錯誤密碼**：POST 錯誤密碼確認顯示「帳號或密碼錯誤」提示橫幅。
   - [ ] **正確登入**：POST 正確帳密確認回傳 302 Found，並寫入 30 天 Cookie。
   - [ ] **深層網址跳轉**：驗證帶有 `redirect=/internal/01-...` 時登入後精確重導向。
   - [ ] **大標不折行檢視**：驗證首頁 Hero 大標在不同裝置下皆完整單行呈現。
   - [ ] **安全登出**：造訪 `/logout` 確認 Cookie 清除並導回 `/login`。

---

## 內建參考與資源速查

- **標準章節模板**：[`references/manual-structure-template.md`](references/manual-structure-template.md)
- **視覺規範與 CSS**：[`references/knockers-design-starlight.md`](references/knockers-design-starlight.md)
- **登入驗證中介軟體**：[`references/edge-login-auth.md`](references/edge-login-auth.md)
- **版本解析工具**：`scripts/resolve_latest_ragic.py`
- **Schema 提取工具**：`scripts/extract_ragic_schema.py`
- **流程圖靜態 SVG 預渲染工具**：`scripts/render_mermaid_svg.py`
- **Action 動作按鈕實體化格式化工具**：`scripts/format_action_buttons.py`
- **Astro 5 Draft 安全檢核工具**：`scripts/ensure_draft_false.py`
- **開箱即用模板庫**：
  - `templates/middleware.js`（Edge 登入介面）
  - `templates/custom.css`（Knockers 滿版主題，內建實體化按鈕與流程圖容器樣式）

