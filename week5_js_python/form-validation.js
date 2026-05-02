'use strict';

function showError(field, message) {
    field.classList.add('field--error');
    field.classList.remove('field--ok');

    let hint = field.parentElement.querySelector('.field__hint');
    if (!hint) {
        hint = document.createElement('span');
        hint.className = 'field__hint';
        field.parentElement.appendChild(hint);
    }
    hint.textContent = message;
}

function clearError(field) {
    field.classList.remove('field--error');
    field.classList.add('field--ok');

    const hint = field.parentElement.querySelector('.field__hint');
    if (hint) hint.textContent = '';
}



const rules = {
    name: [
        { test: v => v.trim().length >= 2,   message: 'Name must be at least 2 characters.' },
        { test: v => v.trim().length <= 100,  message: 'Name is too long (max 100 characters).' },
    ],
    email: [
        { test: v => v.trim().length > 0, message: 'Email is required.' },
        {
            test: v => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()),
            message: 'Please enter a valid email address.',
        },
    ],
    phone: [
        {
            test: v => v.trim() === '' || /^\+?[\d\s\-()]{7,20}$/.test(v.trim()),
            message: 'Please enter a valid phone number.',
        },
    ],
    message: [
        { test: v => v.trim().length >= 10,   message: 'Message must be at least 10 characters.' },
        { test: v => v.trim().length <= 2000,  message: 'Message is too long (max 2 000 characters).' },
    ],
};

function validateField(field) {
    const fieldRules = rules[field.name];
    if (!fieldRules) return true; 

    for (const rule of fieldRules) {
        if (!rule.test(field.value)) {
            showError(field, rule.message);
            return false;
        }
    }
    clearError(field);
    return true;
}



function initContactForm() {
    const form = document.getElementById('contactForm');
    if (!form) return;

    const fields     = Array.from(form.querySelectorAll('input, textarea, select'));
    const submitBtn  = form.querySelector('[type="submit"]');
    const successMsg = document.getElementById('formSuccess');

    // Real-time validation: validate on blur (when user leaves a field)
    fields.forEach(field => {
        field.addEventListener('blur', () => validateField(field));

        // Also re-validate while user is correcting an error
        field.addEventListener('input', () => {
            if (field.classList.contains('field--error')) {
                validateField(field);
            }
        });
    });

    const honeypot = form.querySelector('[name="_hp"]');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Bot check
        if (honeypot && honeypot.value) {
            console.warn('Honeypot triggered – submission rejected.');
            return;
        }

        const isValid = fields.every(f => validateField(f));
        if (!isValid) {
            form.querySelector('.field--error')?.focus();
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = 'Sending…';

        try {
            const response = await fetch('/api/contact', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(Object.fromEntries(new FormData(form))),
            });

            if (!response.ok) throw new Error(`Server error: ${response.status}`);

            form.reset();
            fields.forEach(f => f.classList.remove('field--ok'));
            if (successMsg) successMsg.hidden = false;

        } catch (err) {
            console.error('Form submission failed:', err);
            alert('Something went wrong. Please try again or contact us by phone.');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Send Message';
        }
    });
}


document.addEventListener('DOMContentLoaded', () => {
    initContactForm();
});
