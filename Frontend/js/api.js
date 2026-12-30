const API_BASE = "";

const CART_KEY = "campusly_cart";

async function api(path, { method = "GET", body, isForm = false, redirectOn401 = true, responseType = "json" } = {}) {
  const headers = {
    "X-Requested-With": "fetch",
    "ngrok-skip-browser-warning": "true",
    ...(isForm ? {} : { "Content-Type": "application/json" }),
  };

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: "include",
      headers,
      body: isForm ? body : body ? JSON.stringify(body) : undefined,
    });
  } catch (err) {
    const error = new Error("You're offline — check your connection.");
    error.code = 'network';
    throw error;
  }

  if (res.status === 401 && redirectOn401) {
    const redirect = encodeURIComponent(window.location.pathname + window.location.search);
    window.location.href = `auth.html?redirect=${redirect}`;
    return;
  }

  const data = responseType === "blob" ? await res.blob() : await res.json().catch(() => ({}));
  if (!res.ok) {
    const error = new Error(data.error || data.detail || "Request failed");
    error.status = res.status;
    throw error;
  }
  return data;
}

// Variant of api that does NOT auto-redirect on 401. Useful for admin-panel checks.
async function apiNoRedirect(path, { method = "GET", body, isForm = false } = {}) {
  const headers = {
    "X-Requested-With": "fetch",
    ...(isForm ? {} : { "Content-Type": "application/json" }),
  };

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: "include",
      headers,
      body: isForm ? body : body ? JSON.stringify(body) : undefined,
    });
  } catch (err) {
    const error = new Error("You're offline — check your connection.");
    error.code = 'network';
    throw error;
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const error = new Error(data.error || data.detail || "Request failed");
    error.status = res.status;
    error.payload = data;
    throw error;
  }
  return data;
}

function getCart() {
  try {
    return JSON.parse(sessionStorage.getItem(CART_KEY) || "[]");
  } catch {
    return [];
  }
}

function saveCart(cart) {
  sessionStorage.setItem(CART_KEY, JSON.stringify(cart));
  renderCartBadge();
}

function cartCount() {
  return getCart().reduce((sum, item) => sum + (Number(item.quantity) || 0), 0);
}

function cartTotal() {
  return getCart().reduce((sum, item) => sum + Number(item.price || 0) * Number(item.quantity || 0), 0);
}

  function addToCart(item) {
    const cart = getCart();
    const normalizedItem = {
      ...item,
      image_url: item.image_url || item.image || item.thumbnail || null,
      quantity: Number(item.quantity || 1),
    };

    const existing = cart.find((entry) => entry.id === item.id);
    if (existing) {
      existing.quantity = Math.max(1, Math.min(99, Number(existing.quantity || 1) + Number(item.quantity || 1)));
      existing.image_url = existing.image_url || normalizedItem.image_url;
    } else {
      cart.push(normalizedItem);
    }
    saveCart(cart);
  }

function updateCartItem(id, quantity) {
  const cart = getCart();
  const nextQuantity = Math.max(1, Number(quantity));
  const nextCart = cart.map((item) => (item.id === id ? { ...item, quantity: nextQuantity } : item));
  saveCart(nextCart);
}

function removeCartItem(id) {
  const cart = getCart().filter((item) => item.id !== id);
  saveCart(cart);
}

function clearCart() {
  sessionStorage.removeItem(CART_KEY);
  renderCartBadge();
}

function logout() {
  fetch(`${API_BASE}/api/auth/logout`, {
    method: "POST",
    credentials: "include",
    headers: { "X-Requested-With": "fetch", "ngrok-skip-browser-warning": "true" },
  }).catch(() => {
    // logout route is best-effort on the server
  }).finally(() => {
    window.location.href = "landing-page.html";
  });
}

// small helpers used by admin panel and auth pages
function setButtonLoading(button, isLoading, text) {
  if (!button) return;
  if (isLoading) {
    button.disabled = true;
    button._oldText = button.textContent;
    if (text) button.textContent = text;
  } else {
    button.disabled = false;
    if (button._oldText) button.textContent = button._oldText;
  }
}

function showToast(message, type = 'info') {
  try {
    const el = document.createElement('div');
    el.textContent = message;
    el.style.position = 'fixed';
    el.style.right = '16px';
    el.style.bottom = '16px';
    el.style.background = type === 'error' ? '#FECDD3' : '#D1FAE5';
    el.style.color = '#062C26';
    el.style.padding = '10px 14px';
    el.style.borderRadius = '8px';
    el.style.boxShadow = '0 8px 20px rgba(3,15,32,0.12)';
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 3500);
  } catch {}
}

function showInlineBanner(container, message, type = 'info') {
  if (!container) return;
  let banner = container.querySelector('.inline-banner');
  if (!banner) {
    banner = document.createElement('div');
    banner.className = 'inline-banner';
    banner.style.marginBottom = '8px';
    container.prepend(banner);
  }
  banner.textContent = message;
  banner.style.padding = '10px';
  banner.style.borderRadius = '8px';
  banner.style.background = type === 'error' ? '#FECDD3' : '#E6FFFA';
}

function clearInlineBanner(container) {
  if (!container) return;
  const banner = container.querySelector('.inline-banner');
  if (banner) banner.remove();
}

function showFieldError(input, message) {
  if (!input) return;
  input.style.borderColor = '#FCA5A5';
  let el = input.nextElementSibling;
  if (!el || !el.classList || !el.classList.contains('field-error')) {
    el = document.createElement('div');
    el.className = 'field-error';
    el.style.fontSize = '12px';
    el.style.color = '#B91C1C';
    input.parentNode.appendChild(el);
  }
  el.textContent = message;
}

function clearFieldError(input) {
  if (!input) return;
  input.style.borderColor = '';
  const el = input.parentNode.querySelector('.field-error');
  if (el) el.remove();
}

function clearFieldErrors(container) {
  if (!container) return;
  container.querySelectorAll('.field-error').forEach(e => e.remove());
  container.querySelectorAll('input').forEach(i => i.style.borderColor = '');
}

function buildAccountMenuItems(user) {
  const items = [];
  if (user) {
    items.push({ label: user.name || "My account", type: "label" });
    if (user.role === "admin") {
      items.push({ label: "Admin panel", href: "admin-panel.html" });
    }
    if (user.role === "seller") {
      items.push({ label: "Seller dashboard", href: "seller-dashboard.html" });
    }
    if (user.role === "buyer") {
      items.push({ label: "My orders", href: "marketplace.html" });
    }
    items.push({ label: "Wallet", href: "wallet.html" });
    items.push({ label: "Log out", action: logout, separator: true });
  } else {
    items.push({ label: "Log in", href: `auth.html?redirect=${encodeURIComponent(window.location.pathname + window.location.search)}` });
    items.push({ label: "Register", href: "auth.html?tab=register" });
    items.push({ label: "Seller registration", href: "seller-registration.html" });
    items.push({ label: "Wallet", href: "wallet.html" });
  }
  return items;
}

function createAccountMenuElement(items) {
  let menu = document.querySelector('.account-menu');
  if (menu) menu.remove();
  menu = document.createElement('div');
  menu.className = 'account-menu';
  menu.style.position = 'absolute';
  menu.style.minWidth = '220px';
  menu.style.zIndex = '9999';
  menu.style.display = 'none';
  menu.style.background = 'white';
  menu.style.borderRadius = '16px';
  menu.style.boxShadow = '0 18px 40px rgba(3,15,32,0.12)';
  menu.style.padding = '8px 0';
  menu.style.fontSize = '0.95rem';
  menu.style.color = '#0B2635';

  items.forEach((item) => {
    if (item.separator) {
      const divider = document.createElement('div');
      divider.style.height = '1px';
      divider.style.background = '#E5E7EB';
      divider.style.margin = '8px 0';
      menu.appendChild(divider);
    }

    const row = document.createElement('button');
    row.type = 'button';
    row.style.width = '100%';
    row.style.border = 'none';
    row.style.background = 'transparent';
    row.style.padding = '10px 16px';
    row.style.textAlign = 'left';
    row.style.cursor = item.type === 'label' ? 'default' : 'pointer';
    row.style.color = item.type === 'label' ? '#0B2635' : '#1F2937';
    row.style.fontWeight = item.type === 'label' ? '700' : '500';
    row.style.fontSize = '0.95rem';
    row.textContent = item.label;
    if (item.type !== 'label') {
      row.addEventListener('click', (event) => {
        event.stopPropagation();
        if (item.href) {
          window.location.href = item.href;
        } else if (item.action) {
          item.action();
        }
      });
    }
    menu.appendChild(row);
  });

  document.body.appendChild(menu);
  return menu;
}

function renderAccountMenu() {
  const buttons = Array.from(document.querySelectorAll("button[aria-label='Account menu']"));
  if (!buttons.length) return;

  let user = null;
  api('/api/auth/me', { redirectOn401: false }).then((resp) => {
    user = resp.user || resp;
    const menu = createAccountMenuElement(buildAccountMenuItems(user));
    attachAccountMenu(buttons, menu);
  }).catch(() => {
    const menu = createAccountMenuElement(buildAccountMenuItems(null));
    attachAccountMenu(buttons, menu);
  });
}


function attachAccountMenu(buttons, menu) {
  buttons.forEach((button) => {
    button.addEventListener('click', (event) => {
      event.stopPropagation();
      const rect = button.getBoundingClientRect();
      menu.style.left = `${Math.min(rect.left, window.innerWidth - menu.offsetWidth - 16)}px`;
      menu.style.top = `${rect.bottom + window.scrollY + 8}px`;
      menu.style.display = menu.style.display === 'block' ? 'none' : 'block';
    });
  });

  document.addEventListener('click', () => {
    const openMenu = document.querySelector('.account-menu');
    if (openMenu) {
      openMenu.style.display = 'none';
    }
  });
}

function initAccountMenu() {
  renderAccountMenu();
}

window.addEventListener('DOMContentLoaded', initAccountMenu);

function renderCartBadge() {
  const count = cartCount();
  document.querySelectorAll(".cart-badge").forEach((badge) => {
    badge.textContent = count;
    badge.style.display = count > 0 ? "flex" : "none";
  });
}

function getRedirectTarget(defaultTarget = "marketplace.html") {
  const params = new URLSearchParams(window.location.search);
  return params.get("redirect") || defaultTarget;
}

function pageRequiresPhoneCompletion() {
  const page = window.location.pathname.split('/').pop() || '';
  return [
    'wallet.html',
    'checkout.html',
    'seller-registration.html',
    'hostel-detail.html'
  ].includes(page);
}

async function requireAuth() {
  try {
    const user = await api("/api/auth/me");
    if (user && user.phone_pending && pageRequiresPhoneCompletion()) {
      const redirect = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.href = `complete-profile.html?redirect=${redirect}`;
      throw new Error("Phone completion required");
    }
    return user;
  } catch (error) {
    if (error && error.message === 'Phone completion required') {
      throw error;
    }
    const redirect = encodeURIComponent(window.location.pathname + window.location.search);
    window.location.href = `auth.html?redirect=${redirect}`;
    throw new Error("Authentication required");
  }
}

async function enforcePhoneCompletionIfNeeded() {
  const page = window.location.pathname.split('/').pop() || '';
  if (!pageRequiresPhoneCompletion() || page === 'complete-profile.html') {
    return;
  }

  try {
    const user = await api('/api/auth/me', { redirectOn401: false });
    if (user && user.phone_pending) {
      const redirect = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.href = `complete-profile.html?redirect=${redirect}`;
    }
  } catch {
    // Ignore unauthenticated state; the page-level auth flow handles redirect.
  }
}

/**
 * Formats a numeric value into a string with UGX (Ugandan Shillings) currency notation
 * @param {number|string} value - The numeric value to be formatted
 * @returns {string} Formatted currency string with UGX suffix
 */
function formatMoney(value) {
  // Convert the input value to a number, defaulting to 0 if the value is falsy
  // Format the number using US locale format (thousands separators with commas)
  // Append " UGX" to indicate the currency
  return Number(value || 0).toLocaleString("en-US") + " UGX";
}

function buildProductCard(product) {
  const sellerName = product.seller?.shop_name || product.seller?.name || "Campus seller";
  const title = product.title || product.name || "Untitled item";
  const category = product.category || "Category";
  const description = product.description || "No description";
  const price = formatMoney(product.price);
  const id = encodeURIComponent(product.id);
  const imageUrl = product.image_url || product.image || product.thumbnail || null;
  const imageHtml = imageUrl
    ? `<div class="h-28 flex items-center justify-center card-image-slot" data-image-url="${encodeURIComponent(imageUrl)}" style="background: #E6F1FB;"><i class="ti ti-box text-3xl" style="color: var(--navy);" aria-hidden="true"></i></div>`
    : `<div class="h-28 flex items-center justify-center" style="background: #E6F1FB;"><i class="ti ti-box text-3xl" style="color: var(--navy);" aria-hidden="true"></i></div>`;

  return `
    <div class="card focus-ring">
      <a href="product-detail.html?id=${id}" class="block no-underline text-current">
        ${imageHtml}
        <div class="p-3">
          <p class="text-sm mb-1 truncate" style="color: var(--ink);">${title}</p>
          <p class="text-[11px] uppercase tracking-wide mb-1" style="color: var(--navy-soft);">${category}</p>
          <p class="text-xs mb-2 line-clamp-2" style="color: var(--navy-soft);">${description}</p>
          <p class="text-xs mb-2 flex items-center gap-1" style="color: var(--blue-deep);">
            <i class="ti ti-shield-check" aria-hidden="true"></i> ${sellerName}
          </p>
          <div class="flex items-center justify-between gap-2">
            <p class="font-mono text-sm font-medium" style="color: var(--navy);">${price}</p>
          </div>
        </div>
      </a>
      <div class="p-3 pt-0">
        <button class="focus-ring w-full h-10 rounded-md flex items-center justify-center bg-[var(--navy)] add-to-cart-button" data-product-id="${product.id}" type="button" style="background: var(--navy); color: white;">
          <i class="ti ti-plus text-sm"></i> Add to cart
        </button>
      </div>
    </div>`;
}

function bindProductCardActions(container, products) {
  container.querySelectorAll('.add-to-cart-button').forEach((button) => {
    const productId = button.dataset.productId;
    const product = products.find((item) => String(item.id) === String(productId));
    if (!product) return;
    button.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      addToCart({
        id: product.id,
        title: product.title || product.name || 'Product',
        price: product.price,
        quantity: 1,
        image: product.image_url || product.image || product.thumbnail,
        seller_name: product.seller?.shop_name || product.seller?.name || 'Campus seller',
      });
      showToast('Added to cart');
    });
  });
}

async function loadCardImages(container) {
  const imageslots = container.querySelectorAll('[data-image-url]');
  imageslots.forEach((slot) => {
    const url = decodeURIComponent(slot.dataset.imageUrl);
    const imageElement = document.createElement('img');
    imageElement.src = url;
    imageElement.alt = slot.dataset.imageAlt || '';
    imageElement.style.maxWidth = '100%';
    imageElement.style.maxHeight = '100%';
    imageElement.style.objectFit = 'cover';
    imageElement.style.display = 'block';
    slot.replaceWith(imageElement);
  });

}
  

function renderHostelCard(hostel, variant = 'full') {
  const imageUrls = Array.isArray(hostel.image_urls) ? hostel.image_urls.filter(Boolean) : [];
  const imageUrl = imageUrls[0] || null;
  const isFullyBooked = Number(hostel.available_rooms ?? 0) <= 0;
  const imageHtml = imageUrl
    ? `<div class="${variant === 'preview' ? 'h-28' : 'h-40'} flex items-center justify-center card-image-slot" data-image-url="${encodeURIComponent(imageUrl)}" data-image-alt="${hostel.name || ''}" style="background: #E6F1FB;"><i class="ti ti-building ${variant === 'preview' ? 'text-3xl' : 'text-4xl'}" style="color: var(--navy);" aria-hidden="true"></i></div>`
    : `<div class="${variant === 'preview' ? 'h-28' : 'h-40'} flex items-center justify-center" style="background: #E6F1FB;"><i class="ti ti-building ${variant === 'preview' ? 'text-3xl' : 'text-4xl'}" style="color: var(--navy);" aria-hidden="true"></i></div>`;
  const amenities = (hostel.amenities || []).slice(0, variant === 'preview' ? 2 : 3).map((amenity) =>
    `<span class="amenity-tag"><i class="ti ti-check" aria-hidden="true"></i> ${amenity}</span>`
  ).join('');
  const distance = hostel.distance_km == null ? 'Distance not provided' : `${hostel.distance_km} km from campus`;

  if (variant === 'preview') {
    return `
      <a href="hostel-detail.html?id=${encodeURIComponent(hostel.id)}" class="card focus-ring">
        ${imageHtml}
        <div class="p-3">
          <p class="text-sm mb-1 truncate" style="color: var(--ink);">${hostel.name || 'Untitled hostel'}</p>
          <p class="text-xs mb-2" style="color: var(--navy-soft);">${distance}</p>
          <div class="mb-2">
            ${isFullyBooked ? '<span class="inline-flex items-center gap-1 rounded-full px-2 py-1 text-[10px] font-medium" style="background: #FDECEC; color: #B42318;"><i class="ti ti-circle-x text-[10px]" aria-hidden="true"></i> Fully booked</span>' : '<span class="inline-flex items-center gap-1 rounded-full px-2 py-1 text-[10px] font-medium" style="background: #E9F6EE; color: var(--green);"><i class="ti ti-check text-[10px]" aria-hidden="true"></i> Available</span>'}
          </div>
          <p class="font-mono text-sm font-medium" style="color: var(--navy);">${formatMoney(hostel.rent_per_semester)} <span class="text-xs font-normal" style="color: var(--navy-soft);">/ semester</span></p>
        </div>
      </a>`;
  }

  const escapedName = String(hostel.name || 'Untitled hostel').replace(/[&<>"']/g, (character) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
  const escapedLocation = String(hostel.location || 'Location not provided').replace(/[&<>"']/g, (character) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
  return `
    <a href="hostel-detail.html?id=${encodeURIComponent(hostel.id)}" class="card focus-ring">
      <div class="relative">
        ${imageHtml}
        <span class="absolute top-3 left-3 text-xs font-medium px-2.5 py-1 rounded-full flex items-center gap-1" style="background: white; color: var(--green);">
          <i class="ti ti-shield-check text-sm" aria-hidden="true"></i> Verified
        </span>
        ${isFullyBooked ? '<span class="absolute top-3 right-3 text-[10px] font-medium px-2.5 py-1 rounded-full" style="background: #FDECEC; color: #B42318;">Fully booked</span>' : ''}
      </div>
      <div class="p-4">
        <p class="text-sm font-medium mb-1" style="color: var(--ink);">${escapedName}</p>
        <p class="text-xs mb-3" style="color: var(--navy-soft);">${escapedLocation} · ${distance}</p>
        <div class="flex gap-3 mb-3 flex-wrap">${amenities || '<span class="amenity-tag">No amenities listed</span>'}</div>
        <p class="font-mono text-sm font-medium" style="color: var(--navy);">${formatMoney(hostel.rent_per_semester)} <span class="text-xs font-normal" style="color: var(--navy-soft);">/ semester</span></p>
      </div>
    </a>`;
}
