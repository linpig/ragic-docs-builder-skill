# Knockers Design System for Starlight (品牌手冊視覺規範)

本規範基於 [Knockers Design (https://www.knockers.com.tw/)](https://www.knockers.com.tw/)，將標準 Astro + Starlight 文檔站打造成極具現代感與高級質感的企業級手冊。

---

## 1. 核心品牌色盤 (Palette)

```css
:root {
  --knockers-gold: #FFC326;           /* 品牌標誌金黃色 */
  --knockers-gold-hover: #E5A817;     /* 按鈕懸停深金黃 */
  --knockers-gold-glow: rgba(255, 195, 38, 0.25);
  --knockers-gold-bg: rgba(255, 195, 38, 0.08); /* 柔和金色標籤/背景 */
  --knockers-dark-bg: #121214;        /* 曜石黑沉浸底色 */
  --knockers-dark-surface: #1A1A1E;   /* 卡片/面板表面色 */
  --knockers-dark-card: #202025;      /* 浮動卡片 */
  --knockers-dark-border: #2C2C33;    /* 細緻冷灰邊界線 */
  --sl-color-white: #F8F8FA;          /* 高對比近白字體 */
  --sl-color-gray-2: #A1A1AA;         /* 輔助灰 */
}
```

---

## 2. 首頁 Hero 大標防折行規格（大標不要斷行）

Starlight 預設將 Hero 切割為 `grid-template-columns: 7fr 4fr`，且在標題預設限制 `max-width: 50ch`，容易導致中文大標題在 14~16 字時被強制折行。

### 必備 CSS 修正：
```css
.hero {
  grid-template-columns: 1fr !important; /* 當無右側圖片時全寬 */
  max-width: 100% !important;
}

.hero .stack,
.hero .copy,
.hero .copy > * {
  width: 100% !important;
  max-width: 100% !important;
}

.hero h1,
.hero [data-page-title] {
  white-space: nowrap !important;
  word-break: keep-all !important;
  overflow-wrap: normal !important;
  font-size: clamp(1.2rem, 4.2vw, 3.25rem) !important;
  line-height: 1.25 !important;
  font-weight: 700 !important;
  letter-spacing: -0.02em !important;
  color: var(--sl-color-white) !important;
  display: inline-block !important;
}

.hero .tagline {
  max-width: 65ch !important;
  line-height: 1.6 !important;
}
```

---

## 3. 全寬閱讀畫布優化 (Wide-Canvas Layout)

Starlight 預設在桌面寬螢幕左側與右側留有極大死白空白，使得表格與流程圖被擠在狹窄的中間區塊。

### 滿版最佳化規則：
```css
/* 1. 內容寬度設為 100% */
:root {
  --sl-content-width: 100%;
}

/* 2. 右側目錄固定於最右側邊緣，主閱讀區自動填滿剩餘空間 */
@media (min-width: 72rem) {
  .right-sidebar-container {
    width: var(--sl-sidebar-width, 18.75rem) !important;
    min-width: var(--sl-sidebar-width, 18.75rem) !important;
    max-width: var(--sl-sidebar-width, 18.75rem) !important;
    flex: 0 0 var(--sl-sidebar-width, 18.75rem) !important;
  }

  [data-has-sidebar][data-has-toc] .main-pane {
    width: calc(100% - var(--sl-sidebar-width, 18.75rem)) !important;
    max-width: none !important;
    flex: 1 1 auto !important;
    min-width: 0 !important;
    --sl-content-margin-inline: 0 !important;
  }
}

/* 3. 移除左側多餘內縮 padding */
[data-has-sidebar] .content-panel .sl-container {
  margin-inline: 0 !important;
  max-width: 100% !important;
  width: 100% !important;
}
```

---

## 4. 品牌膠囊按鈕 (Knockers Pill Buttons)

```css
.sl-link-button,
.hero .actions a {
  border-radius: 9999px !important; /* 經典膠囊圓角 */
  font-weight: 700 !important;
  padding: 0.85rem 1.8rem !important;
  font-size: 1.05rem !important;
  letter-spacing: 0.01em !important;
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 0.6rem !important;
  text-decoration: none !important;
  cursor: pointer !important;
}

.sl-link-button.primary,
.hero .actions a.primary {
  background: #FFC326 !important;
  color: #121214 !important;
  border: 1.5px solid #FFC326 !important;
  box-shadow: 0 4px 18px rgba(255, 195, 38, 0.38), 0 2px 6px rgba(0, 0, 0, 0.3) !important;
}

.sl-link-button.primary:hover,
.hero .actions a.primary:hover {
  background: #FFD566 !important;
  border-color: #FFD566 !important;
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 26px rgba(255, 195, 38, 0.5) !important;
}

.sl-link-button.secondary,
.sl-link-button.minimal,
.hero .actions a:nth-child(2),
.hero .actions a.secondary,
.hero .actions a.minimal {
  background: #202026 !important;
  color: #FFC326 !important;
  border: 1.5px solid #FFC326 !important;
  box-shadow: 0 4px 18px rgba(0, 0, 0, 0.45), 0 0 12px rgba(255, 195, 38, 0.12) !important;
}

.sl-link-button.secondary:hover,
.hero .actions a:nth-child(2):hover,
.hero .actions a.secondary:hover {
  background: #2D2D36 !important;
  border-color: #FFD566 !important;
  color: #FFD566 !important;
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 24px rgba(255, 195, 38, 0.28) !important;
}
```

---

## 5. Ragic 實體化動作按鈕 (Tactile Action Buttons)

在 Ragic 系統手冊中，動作按鈕（Action Buttons，如【成立專案】、【商品出庫】、【開立發票】）嚴禁以單純括號純文字呈現，必須採用實體化 3D 軟體按鈕樣式：

```css
.ragic-btn,
.ragic-action-btn,
.action-btn {
  display: inline-flex !important;
  align-items: center !important;
  gap: 0.35rem !important;
  background: linear-gradient(180deg, #2D2D35 0%, #1A1A20 100%) !important;
  color: #FFC326 !important;
  border: 1.5px solid #FFC326 !important;
  border-bottom: 2.5px solid #E5A817 !important;
  padding: 0.22rem 0.65rem !important;
  border-radius: 7px !important;
  font-size: 0.88em !important;
  font-weight: 700 !important;
  line-height: 1.3 !important;
  box-shadow: 0 3px 8px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
  margin: 0.1rem 0.25rem !important;
  cursor: pointer !important;
  transition: all 0.15s cubic-bezier(0.16, 1, 0.3, 1) !important;
}

.ragic-btn-gold {
  background: linear-gradient(180deg, #FFD566 0%, #FFC326 100%) !important;
  color: #121214 !important;
  border: 1.5px solid #FFC326 !important;
  border-bottom: 2.5px solid #D97706 !important;
  box-shadow: 0 3px 10px rgba(255, 195, 38, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.4) !important;
}

.ragic-btn-save {
  background: linear-gradient(180deg, #3B82F6 0%, #1D4ED8 100%) !important;
  color: #FFFFFF !important;
  border: 1.5px solid #60A5FA !important;
  border-bottom: 2.5px solid #1E40AF !important;
  box-shadow: 0 3px 10px rgba(37, 99, 235, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.3) !important;
}

.ragic-btn-danger {
  background: linear-gradient(180deg, #EF4444 0%, #B91C1C 100%) !important;
  color: #FFFFFF !important;
  border: 1.5px solid #F87171 !important;
  border-bottom: 2.5px solid #991B1B !important;
  box-shadow: 0 3px 10px rgba(239, 68, 68, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.3) !important;
}
```

---

## 6. 責任鏈流程圖容器 (Flowchart SVG Container)

```css
.mermaid-diagram-container {
  display: flex !important;
  justify-content: center !important;
  align-items: center !important;
  background: #141418 !important;
  border: 1.5px solid #2C2C33 !important;
  border-radius: 14px !important;
  padding: 1.5rem !important;
  margin: 1.75rem 0 !important;
  overflow-x: auto !important;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
}

.mermaid-diagram-container svg {
  max-width: 100% !important;
  height: auto !important;
  display: block !important;
  filter: drop-shadow(0 2px 8px rgba(0, 0, 0, 0.5));
}
```

