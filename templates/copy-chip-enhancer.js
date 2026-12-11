(function () {
  let toastElement = null;
  let toastTimer = null;

  function showCopyToast(text) {
    if (!toastElement) {
      toastElement = document.createElement('div');
      toastElement.className = 'copy-chip-toast';
      document.body.appendChild(toastElement);
    }
    const displayText = text.length > 28 ? text.slice(0, 25) + '...' : text;
    toastElement.innerHTML = `
      <span class="copy-toast-icon">📋</span>
      <span class="copy-toast-msg">已複製範例值：<code>${displayText.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</code></span>
    `;
    toastElement.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastElement.classList.remove('show');
    }, 1600);
  }

  // 1. Tooltip hint on hover via event delegation
  document.addEventListener('mouseover', function (e) {
    const code = e.target.closest('code');
    if (!code || code.closest('pre') || code.closest('.copy-chip-toast')) return;
    if (!code.hasAttribute('title')) {
      code.setAttribute('title', '點擊一鍵複製範例值（方便貼入 Ragic）');
    }
  });

  // 2. Click-to-copy via event delegation on document
  document.addEventListener('click', async function (e) {
    const code = e.target.closest('code');
    if (!code || code.closest('pre') || code.closest('.copy-chip-toast')) return;

    // Do not copy if user was intentionally highlighting/selecting text inside code
    const selection = window.getSelection();
    if (selection && selection.toString().length > 0 && selection.toString() !== code.innerText.trim()) {
      return;
    }

    const textToCopy = code.innerText.trim();
    if (!textToCopy) return;

    let copied = false;

    // Modern Clipboard API
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(textToCopy);
        copied = true;
      } catch (err) {}
    }

    // Fallback: document.execCommand
    if (!copied) {
      try {
        const textarea = document.createElement('textarea');
        textarea.value = textToCopy;
        textarea.style.position = 'fixed';
        textarea.style.left = '-9999px';
        textarea.style.top = '-9999px';
        textarea.setAttribute('readonly', '');
        document.body.appendChild(textarea);
        textarea.select();
        copied = document.execCommand('copy');
        document.body.removeChild(textarea);
      } catch (err) {}
    }

    // Visual feedback
    code.classList.add('copied');
    showCopyToast(textToCopy);
    setTimeout(() => {
      code.classList.remove('copied');
    }, 1200);
  });
})();
