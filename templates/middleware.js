/**
 * Vercel Edge Middleware for Ragic Docs Authentication
 * Zero-dependency Web Login UI with 30-day Cookie & Automatic Redirect
 */

// 帳密只從 Vercel 環境變數 DOCS_USER、DOCS_PASS 讀取；範本不內建任何預設帳密。
// 任一未設定時，所有頁面一律回應 503（不放行，也不接受任何登入）。
const VALID_USER = ((typeof process !== 'undefined' && process.env?.DOCS_USER) || '').trim();
const VALID_PASS = ((typeof process !== 'undefined' && process.env?.DOCS_PASS) || '').trim();
const AUTH_CONFIGURED = VALID_USER.length > 0 && VALID_PASS.length > 0;
const AUTH_COOKIE = 'ragic_docs_token';
const AUTH_TOKEN = typeof btoa !== 'undefined'
  ? btoa(`${VALID_USER}:${VALID_PASS}`)
  : Buffer.from(`${VALID_USER}:${VALID_PASS}`).toString('base64');

export const config = {
  matcher: ['/((?!_astro|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|css|js)).*)'],
};

function renderLoginPage(errorMessage = '', redirectTo = '/') {
  const safeRedirect = encodeURIComponent(redirectTo || '/');
  return `<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>登入 | 系統操作手冊</title>
  <link rel="shortcut icon" href="/favicon.svg" type="image/svg+xml" />
  <style>
    :root {
      --knockers-gold: #FFC326;
      --knockers-gold-hover: #E5A817;
      --knockers-dark-bg: #121214;
      --knockers-dark-surface: #1A1A1E;
      --knockers-dark-border: #2C2C33;
      --text-white: #F8F8FA;
      --text-gray: #A1A1AA;
      --text-muted: #71717A;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background-color: var(--knockers-dark-bg);
      color: var(--text-white);
      font-family: Avenir, "SF Pro Display", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans TC", "PingFang TC", sans-serif;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 1.5rem;
      background-image: 
        radial-gradient(circle at 50% 0%, rgba(255, 195, 38, 0.08) 0%, transparent 60%),
        radial-gradient(circle at 100% 100%, rgba(255, 195, 38, 0.04) 0%, transparent 50%);
    }
    .login-container { width: 100%; max-width: 440px; }
    .brand-header { text-align: center; margin-bottom: 2rem; }
    .brand-badge {
      display: inline-block;
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--knockers-gold);
      background: rgba(255, 195, 38, 0.12);
      border: 1px solid rgba(255, 195, 38, 0.28);
      padding: 0.3rem 0.85rem;
      border-radius: 9999px;
      margin-bottom: 0.85rem;
    }
    .brand-title {
      font-size: clamp(1.2rem, 5vw, 1.5rem);
      white-space: nowrap;
      word-break: keep-all;
      font-weight: 700;
      color: var(--knockers-gold);
      letter-spacing: -0.02em;
      line-height: 1.25;
      margin-bottom: 0.5rem;
    }
    .brand-desc { font-size: 0.9rem; color: var(--text-gray); line-height: 1.5; }
    .login-card {
      background: var(--knockers-dark-surface);
      border: 1px solid var(--knockers-dark-border);
      border-radius: 20px;
      padding: 2.5rem 2.25rem;
      box-shadow: 0 16px 40px rgba(0,0,0,0.6), 0 0 30px rgba(255, 195, 38, 0.06);
      border-top: 3px solid var(--knockers-gold);
    }
    .card-title { font-size: 1.15rem; font-weight: 600; color: var(--text-white); margin-bottom: 0.35rem; }
    .card-prompt { font-size: 0.82rem; color: var(--text-muted); margin-bottom: 1.75rem; }
    .form-group { margin-bottom: 1.35rem; }
    label { display: block; font-size: 0.85rem; font-weight: 600; color: var(--text-gray); margin-bottom: 0.45rem; }
    .input-wrapper { position: relative; }
    input[type="text"], input[type="password"] {
      width: 100%;
      padding: 0.85rem 1.1rem;
      background: #141417;
      border: 1px solid var(--knockers-dark-border);
      border-radius: 12px;
      color: var(--text-white);
      font-size: 0.95rem;
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
      outline: none;
    }
    input[type="text"]:focus, input[type="password"]:focus {
      border-color: var(--knockers-gold);
      background: #18181D;
      box-shadow: 0 0 0 3px rgba(255, 195, 38, 0.22);
    }
    .toggle-pass {
      position: absolute; right: 0.9rem; top: 50%;
      transform: translateY(-50%); background: none; border: none;
      color: var(--text-muted); cursor: pointer; font-size: 0.8rem;
      padding: 0.25rem 0.5rem; border-radius: 6px;
    }
    .toggle-pass:hover { color: var(--knockers-gold); }
    .btn-submit {
      width: 100%; padding: 0.9rem; background: var(--knockers-gold);
      color: #121214; font-weight: 700; font-size: 1rem; border: none;
      border-radius: 9999px; cursor: pointer; margin-top: 1.25rem;
      transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
      box-shadow: 0 4px 16px rgba(255, 195, 38, 0.32);
      letter-spacing: 0.02em;
    }
    .btn-submit:hover {
      background: var(--knockers-gold-hover);
      transform: translateY(-2px);
      box-shadow: 0 8px 24px rgba(255, 195, 38, 0.46);
    }
    .btn-submit:active { transform: translateY(0); }
    .error-banner {
      display: flex; align-items: center; gap: 0.6rem;
      background: rgba(239, 68, 68, 0.12);
      border: 1px solid rgba(239, 68, 68, 0.32);
      color: #F87171; padding: 0.75rem 1rem; border-radius: 10px;
      font-size: 0.85rem; margin-bottom: 1.5rem; line-height: 1.4;
    }
    .session-tip { margin-top: 1.25rem; text-align: center; font-size: 0.8rem; color: var(--text-muted); }
    .footer-brand { margin-top: 2rem; text-align: center; font-size: 0.78rem; color: var(--text-muted); }
  </style>
</head>
<body>
  <div class="login-container">
    <div class="brand-header">
      <div class="brand-badge">Official Manual</div>
      <h1 class="brand-title">系統操作手冊</h1>
      <p class="brand-desc">內部 Ragic 營運全流程表單與操作 SOP</p>
    </div>

    <div class="login-card">
      <div class="card-title">系統登入</div>
      <div class="card-prompt">本手冊僅供授權同仁查閱，請輸入帳密登入</div>

      ${errorMessage ? `
      <div class="error-banner">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
        <span>${errorMessage}</span>
      </div>` : ''}

      <form method="POST" action="/login">
        <input type="hidden" name="redirect" value="${safeRedirect}" />
        
        <div class="form-group">
          <label for="username">帳號</label>
          <div class="input-wrapper">
            <input type="text" id="username" name="username" required autofocus placeholder="請輸入帳號" autocomplete="username" />
          </div>
        </div>

        <div class="form-group">
          <label for="password">密碼</label>
          <div class="input-wrapper">
            <input type="password" id="password" name="password" required placeholder="請輸入密碼" autocomplete="current-password" />
            <button type="button" class="toggle-pass" id="btnTogglePass">顯示</button>
          </div>
        </div>

        <button type="submit" class="btn-submit">立即登入</button>
      </form>

      <div class="session-tip">登入成功後將保持授權狀態 30 天</div>
    </div>

    <div class="footer-brand">Knockers Design 營運系統手冊</div>
  </div>

  <script>
    const btnToggle = document.getElementById('btnTogglePass');
    const inputPass = document.getElementById('password');
    if (btnToggle && inputPass) {
      btnToggle.addEventListener('click', () => {
        if (inputPass.type === 'password') {
          inputPass.type = 'text';
          btnToggle.textContent = '隱藏';
        } else {
          inputPass.type = 'password';
          btnToggle.textContent = '顯示';
        }
      });
    }
  </script>
</body>
</html>`;
}

export default async function middleware(request) {
  try {
    if (!AUTH_CONFIGURED) {
      return new Response('手冊登入尚未設定：請在 Vercel 專案設定 DOCS_USER 與 DOCS_PASS 環境變數後重新部署。', {
        status: 503,
        headers: { 'Content-Type': 'text/plain; charset=utf-8' },
      });
    }
    const url = new URL(request.url);
    const pathname = url.pathname;

    // 1. 登出端點 /logout
    if (pathname === '/logout') {
      return new Response(null, {
        status: 302,
        headers: {
          'Location': '/login',
          'Set-Cookie': `${AUTH_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0; Secure`,
        },
      });
    }

    // 2. 檢查 Cookie 與 Basic Auth
    const cookieHeader = request.headers.get('cookie') || '';
    const hasCookie = cookieHeader.split(';').some(c => c.trim() === `${AUTH_COOKIE}=${AUTH_TOKEN}`);
    const authHeader = request.headers.get('authorization');
    const hasBasic = authHeader && authHeader.startsWith('Basic ') && authHeader.slice(6).trim() === AUTH_TOKEN;
    const isAuthed = hasCookie || hasBasic;

    // 3. 處理表單 POST 提交 (支援 /login 與 /api/login)
    if ((pathname === '/login' || pathname === '/api/login') && request.method === 'POST') {
      let user = '';
      let pass = '';
      let redirectTarget = '/';

      try {
        const formData = await request.formData();
        user = formData.get('username')?.toString() || '';
        pass = formData.get('password')?.toString() || '';
        const rawRedirect = formData.get('redirect')?.toString();
        if (rawRedirect) redirectTarget = decodeURIComponent(rawRedirect);
      } catch (_e1) {
        try {
          const bodyText = await request.text();
          const params = new URLSearchParams(bodyText);
          user = params.get('username') || '';
          pass = params.get('password') || '';
          const rawRedirect = params.get('redirect');
          if (rawRedirect) redirectTarget = decodeURIComponent(rawRedirect);
        } catch (_e2) {}
      }

      user = user.trim();
      pass = pass.trim();

      if (user === VALID_USER && pass === VALID_PASS) {
        const destination = (redirectTarget && redirectTarget.startsWith('/') && redirectTarget !== '/login')
          ? redirectTarget
          : '/';
        return new Response(null, {
          status: 302,
          headers: {
            'Location': destination,
            'Set-Cookie': `${AUTH_COOKIE}=${AUTH_TOKEN}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000; Secure`,
          },
        });
      } else {
        return new Response(renderLoginPage('帳號或密碼錯誤，請重新輸入', redirectTarget), {
          status: 401,
          headers: { 'Content-Type': 'text/html; charset=utf-8' },
        });
      }
    }

    // 4. 若已登入且訪問 /login，自動重導向回首頁
    if (pathname === '/login') {
      if (isAuthed) {
        return new Response(null, {
          status: 302,
          headers: { 'Location': '/' },
        });
      }
      const redirectQuery = url.searchParams.get('redirect') || '/';
      return new Response(renderLoginPage('', redirectQuery), {
        status: 200,
        headers: { 'Content-Type': 'text/html; charset=utf-8' },
      });
    }

    // 5. 若已驗證通過，放行至靜態文件
    if (isAuthed) {
      return new Response(null, {
        headers: {
          'x-middleware-next': '1',
        },
      });
    }

    // 6. 未驗證：呈現登入介面
    const currentPath = pathname + url.search;
    return new Response(renderLoginPage('', currentPath), {
      status: 401,
      headers: { 'Content-Type': 'text/html; charset=utf-8' },
    });
  } catch (err) {
    return new Response(`Middleware Error: ${err.message}\n${err.stack}`, {
      status: 500,
      headers: { 'Content-Type': 'text/plain; charset=utf-8' },
    });
  }
}
