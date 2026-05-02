'use strict';



function initMobileMenu() {
    const burger = document.getElementById('menuToggle');
    const nav    = document.getElementById('mainNav');
    if (!burger || !nav) return;

    burger.addEventListener('click', () => {
        const isOpen = nav.classList.toggle('nav--open');
        burger.setAttribute('aria-expanded', String(isOpen));
        burger.setAttribute('aria-label', isOpen ? 'Close menu' : 'Open menu');
    });

    document.addEventListener('click', (e) => {
        if (!nav.contains(e.target) && !burger.contains(e.target)) {
            nav.classList.remove('nav--open');
            burger.setAttribute('aria-expanded', 'false');
        }
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            nav.classList.remove('nav--open');
            burger.setAttribute('aria-expanded', 'false');
        }
    });
}




function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', (e) => {
            const target = document.querySelector(anchor.getAttribute('href'));
            if (!target) return;

            e.preventDefault();
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            target.focus({ preventScroll: true }); // move keyboard focus to section
        });
    });
}


function initModals() {
    document.querySelectorAll('[data-modal-open]').forEach(trigger => {
        trigger.addEventListener('click', () => {
            const modal = document.getElementById(trigger.dataset.modalOpen);
            if (!modal) return;
            modal.removeAttribute('hidden');
            modal.setAttribute('aria-modal', 'true');
            modal.querySelector('[data-modal-close]')?.focus();
        });
    });

    document.querySelectorAll('[data-modal-close]').forEach(btn => {
        btn.addEventListener('click', () => {
            btn.closest('[role="dialog"]')?.setAttribute('hidden', '');
        });
    });

    document.querySelectorAll('[role="dialog"]').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) modal.setAttribute('hidden', '');
        });
    });
}


document.addEventListener('DOMContentLoaded', () => {
    initMobileMenu();
    initSmoothScroll();
    initModals();
});
