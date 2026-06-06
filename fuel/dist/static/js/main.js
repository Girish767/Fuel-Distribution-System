/* ============================================================
   Fuel Distribution Management System — main.js
   ============================================================ */

'use strict';

/* ---------- Hamburger nav ---------- */
function initNav() {
    const btn  = document.getElementById('hamburger');
    const menu = document.getElementById('navMenu');
    if (!btn || !menu) return;
    btn.addEventListener('click', () => {
        menu.classList.toggle('open');
        btn.setAttribute('aria-expanded', menu.classList.contains('open'));
    });
    document.addEventListener('click', e => {
        if (!btn.contains(e.target) && !menu.contains(e.target)) {
            menu.classList.remove('open');
        }
    });
}

/* ---------- Auto-dismiss flash alerts ---------- */
function initAlerts() {
    document.querySelectorAll('.alert').forEach(el => {
        // close button
        const btn = el.querySelector('.alert-close');
        if (btn) btn.addEventListener('click', () => dismissAlert(el));
        // auto-dismiss after 5 s
        setTimeout(() => dismissAlert(el), 5000);
    });
}
function dismissAlert(el) {
    el.style.transition = 'opacity .4s, max-height .4s, margin .4s, padding .4s';
    el.style.opacity    = '0';
    el.style.maxHeight  = '0';
    el.style.margin     = '0';
    el.style.padding    = '0';
    setTimeout(() => el.remove(), 420);
}

/* ---------- Confirm-delete links ---------- */
function initConfirm() {
    document.querySelectorAll('[data-confirm]').forEach(el => {
        el.addEventListener('click', e => {
            if (!confirm(el.dataset.confirm || 'Are you sure?')) e.preventDefault();
        });
    });
}

/* ---------- Fuel-price calculator (book_fuel page) ---------- */
function initBookingCalc() {
    const fuelSel  = document.getElementById('fuel_type');
    const qtyInput = document.getElementById('quantity');
    const totalBox = document.getElementById('total_price_display');
    if (!fuelSel || !qtyInput || !totalBox) return;

    function recalc() {
        const price = parseFloat(fuelSel.selectedOptions[0]?.dataset.price || 0);
        const qty   = parseFloat(qtyInput.value) || 0;
        const total = (price * qty).toFixed(2);
        totalBox.textContent = qty > 0 ? '₹' + total : '—';
    }
    fuelSel.addEventListener('change', recalc);
    qtyInput.addEventListener('input',  recalc);
    recalc();
}

/* ---------- Inline price update forms (dist view_fuel_price) ---------- */
function initInlineUpdate() {
    document.querySelectorAll('.inline-update-form').forEach(form => {
        const input  = form.querySelector('.input-sm');
        const origVal = input ? input.defaultValue : null;
        form.addEventListener('submit', e => {
            const v = parseFloat(input.value);
            if (!input.value.trim() || isNaN(v) || v <= 0) {
                e.preventDefault();
                showToast('Please enter a valid price greater than 0.', 'danger');
            }
        });
    });
}

/* ---------- Client-side form validation ---------- */
function initFormValidation() {
    document.querySelectorAll('form.validate').forEach(form => {
        form.addEventListener('submit', e => {
            let ok = true;
            form.querySelectorAll('[required]').forEach(field => {
                const val = field.value.trim();
                if (!val) {
                    ok = false;
                    field.classList.add('field-error');
                    field.addEventListener('input', () => field.classList.remove('field-error'), { once: true });
                }
            });
            // phone basic check
            const phone = form.querySelector('[name="phone"]');
            if (phone && phone.value.trim() && !/^\d{7,15}$/.test(phone.value.trim())) {
                ok = false;
                phone.classList.add('field-error');
                showToast('Please enter a valid phone number (7-15 digits).', 'danger');
            }
            // password confirm
            const pw  = form.querySelector('[name="password"]');
            const cpw = form.querySelector('[name="confirm"]');
            if (pw && cpw && pw.value !== cpw.value) {
                ok = false;
                cpw.classList.add('field-error');
                showToast('Passwords do not match.', 'danger');
            }
            if (!ok) e.preventDefault();
        });
    });
}

/* ---------- Toast helper ---------- */
function showToast(msg, type = 'info') {
    const container = document.querySelector('.flashes') || (() => {
        const d = document.createElement('div');
        d.className = 'flashes';
        document.querySelector('.page-body')?.prepend(d);
        return d;
    })();
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.innerHTML = `${msg} <button class="alert-close" aria-label="Close">✕</button>`;
    container.prepend(alert);
    initAlerts(); // re-bind
}

/* ---------- Set today's date in booking form ---------- */
function initDateField() {
    const el = document.getElementById('booking_date_display');
    if (!el) return;
    const now = new Date();
    const dd  = String(now.getDate()).padStart(2, '0');
    const mm  = String(now.getMonth() + 1).padStart(2, '0');
    const yyyy = now.getFullYear();
    el.value = `${dd}-${mm}-${yyyy}`;
}

/* ---------- Search clear button ---------- */
function initSearchClear() {
    const inp = document.querySelector('.search-input');
    const clr = document.getElementById('clearSearch');
    if (!inp || !clr) return;
    inp.addEventListener('input', () => {
        clr.style.display = inp.value ? 'inline-flex' : 'none';
    });
}

/* ---------- Highlight active nav link (fallback) ---------- */
function initActiveNav() {
    const path = window.location.pathname;
    document.querySelectorAll('.nav-menu a').forEach(a => {
        if (a.getAttribute('href') === path) a.classList.add('active');
    });
}

/* ---------- Bootstrap ---------- */
document.addEventListener('DOMContentLoaded', () => {
    initNav();
    initAlerts();
    initConfirm();
    initBookingCalc();
    initInlineUpdate();
    initFormValidation();
    initDateField();
    initSearchClear();
    initActiveNav();
});
