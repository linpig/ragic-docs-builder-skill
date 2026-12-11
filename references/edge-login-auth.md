# Vercel Edge Web Login 驗證架構 (Edge Login Auth)

本架構在 Astro 靜態輸出（`output: 'static'`）前端，透過 Vercel 邊緣網路（Edge Middleware）實現無資料庫、零套件依賴的高顏值 Web 登入介面與 30 天 Cookie 授權。

---

## 1. 架構特色與優勢

1. **純靜態 Astro 架構相容**：
   - 傳統 Astro SSR middleware 在 Starlight 下容易有 Prerender 與 Header 衝突。
   - 改由放置於專案根目錄的 `middleware.js` 在 Vercel Edge 節點接管，Astro 繼續保持 1.7 秒超高速純靜態編譯。
2. **現代 Web 登入介面（非原生 Basic Auth 彈窗）**：
   - 提供符合品牌美學的 HTML 登入表單卡片。
   - 支援密碼切換顯示、錯誤提示橫幅、防呆驗證。
3. **安全無感體驗**：
   - **30 天免登入**：登入成功後派發 `HttpOnly; SameSite=Lax; Secure; Max-Age=2592000` Cookie。
   - **原訪問頁面自動還原**：未授權點擊深層連結時，登入後自動重導向回原頁面（透過 `redirect` 參數）。
   - **安全登出端點**：造訪 `/logout` 自動清除 Cookie 並返回登入頁。

---

## 2. 邊緣放行與阻擋核心規則

在 Vercel Edge Middleware 中，放行靜態資源必須使用官方標準 Header：

```javascript
// 放行已通過驗證之請求至 Vercel 靜態產物
return new Response(null, {
  headers: {
    'x-middleware-next': '1',
  },
});
```

### 登入成功發送 30 天 Cookie 與跳轉：
```javascript
return new Response(null, {
  status: 302,
  headers: {
    'Location': destination,
    'Set-Cookie': `${AUTH_COOKIE}=${AUTH_TOKEN}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000; Secure`,
  },
});
```

### 登出清空 Cookie：
```javascript
return new Response(null, {
  status: 302,
  headers: {
    'Location': '/login',
    'Set-Cookie': `${AUTH_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0; Secure`,
  },
});
```

---

## 3. 靜態資源 Matcher 排除清單

避免靜態圖檔、字體或 CSS / JS 腳本被登入中間件阻擋：

```javascript
export const config = {
  matcher: ['/((?!_astro|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|css|js)).*)'],
};
```

---

## 4. 帳密設定（必要，範本不含預設帳密）

- `middleware.js` 只從 Vercel 環境變數 `DOCS_USER`、`DOCS_PASS` 讀取帳密，不內建任何預設值；任一未設定時，所有頁面回應 503「手冊登入尚未設定」，不放行也不接受登入。
- 每個手冊站各自設定一組帳密，部署前執行：

```bash
npx vercel env add DOCS_USER production
npx vercel env add DOCS_PASS production
npx vercel --scope <team-scope> --prod --yes
```

- 帳密不得寫進 `middleware.js`、repo 或手冊內容。更換密碼＝修改環境變數後重新部署；Cookie 由帳密推導，舊 Cookie 會自動失效。
- 帳密只能用英數與一般符號（Latin-1）：`btoa` 不接受中文，含中文時中介軟體無法啟動。
