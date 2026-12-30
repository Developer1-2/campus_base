function initUiFeedback() {
  if (document.getElementById('toast-container')) return;

  const style = document.createElement('style');
  style.textContent = `
    #toast-container {
      position: fixed;
      bottom: 16px;
      right: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      z-index: 9999;
      pointer-events: none;
      max-width: min(320px, calc(100vw - 32px));
    }
    .toast {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 14px;
      border-radius: 14px;
      color: white;
      box-shadow: 0 18px 40px rgba(3, 15, 32, 0.12);
      pointer-events: auto;
      font-size: 0.95rem;
      animation: toastIn 0.18s ease;
    }
    .toast.success { background: #023047; }
    .toast.error { background: #C1443C; }
    .toast button { border: none; background: transparent; color: inherit; cursor: pointer; font-size: 1rem; }
    @keyframes toastIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
    .form-banner { border-radius: 14px; padding: 12px 14px; margin-bottom: 1rem; border: 1px solid transparent; font-size: 0.95rem; }
    .form-banner.error { background: #FCEBEA; color: #C1443C; border-color: #F2C1C0; }
    .form-banner.success { background: #E9F6EE; color: #2A9D5C; border-color: #B8E3C4; }
    .field-error { color: #C1443C; font-size: 0.82rem; margin-top: 0.35rem; }
  `;
  document.head.appendChild(style);

  const container = document.createElement('div');
  container.id = 'toast-container';
  document.body.appendChild(container);
}

function setButtonLoading(button, isLoading, loadingText = 'Loading...') {
  if (!button || !(button instanceof HTMLElement)) return;
  const originalText = button.dataset.originalText ?? button.textContent;
  button.dataset.originalText = originalText;
  if (isLoading) {
    button.disabled = true;
    button.setAttribute('aria-busy', 'true');
    button.textContent = loadingText;
  } else {
    button.disabled = false;
    button.removeAttribute('aria-busy');
    button.textContent = button.dataset.originalText || originalText || '';
  }
}

function showToast(message, type = 'success') {
  initUiFeedback();
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.setAttribute('role', 'status');
  toast.innerHTML = `
    <span>${message}</span>
    <button type="button" aria-label="Dismiss notification">×</button>
  `;
  container.appendChild(toast);

  const removeToast = () => {
    toast.remove();
  };

  toast.querySelector('button')?.addEventListener('click', removeToast);
  window.setTimeout(removeToast, 3000);
}

function showInlineBanner(container, message, type = 'error') {
  if (!container) return;
  let banner = container.querySelector('.form-banner');
  if (!banner) {
    banner = document.createElement('div');
    banner.className = 'form-banner';
    container.prepend(banner);
  }
  banner.className = `form-banner ${type}`;
  banner.textContent = message;
  banner.style.display = message ? 'block' : 'none';
}

function clearInlineBanner(container) {
  if (!container) return;
  const banner = container.querySelector('.form-banner');
  if (banner) banner.remove();
}

function showFieldError(input, message) {
  if (!input) return;
  const wrapper = input.closest('div') || input.parentElement;
  if (!wrapper) return;
  let error = wrapper.querySelector('.field-error');
  if (!error) {
    error = document.createElement('p');
    error.className = 'field-error';
    wrapper.appendChild(error);
  }
  error.textContent = message || '';
}

function clearFieldError(input) {
  if (!input) return;
  const wrapper = input.closest('div') || input.parentElement;
  if (!wrapper) return;
  const error = wrapper.querySelector('.field-error');
  if (error) error.remove();
}

function validateField(input, message) {
  if (!input || !input.value.trim()) {
    showFieldError(input, message);
    return false;
  }
  clearFieldError(input);
  return true;
}

function validateEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function clearFieldErrors(form) {
  if (!form) return;
  form.querySelectorAll('.field-error').forEach((error) => error.remove());
}

initUiFeedback();
