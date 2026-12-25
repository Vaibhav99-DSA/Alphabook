/* ALPHABOOK — AJAX Likes & Saved Posts */

document.addEventListener('DOMContentLoaded', () => {
    // Toggle Like
    document.addEventListener('submit', async (e) => {
        const form = e.target.closest('.js-like-form');
        if (!form) return;
        e.preventDefault();
        try {
            const res = await window.alphabookFetch(form.action, { method: 'POST' });
            if (!res.ok) return;
            const data = await res.json();
            const btn = form.querySelector('.action-btn');
            const countEl = form.querySelector('.js-like-count');
            if (btn) btn.classList.toggle('liked', data.liked);
            if (countEl) countEl.textContent = data.likes_count;
        } catch (err) {
            console.error('Like error:', err);
        }
    });

    // Toggle Save
    document.addEventListener('submit', async (e) => {
        const form = e.target.closest('.js-save-form');
        if (!form) return;
        e.preventDefault();
        try {
            const res = await window.alphabookFetch(form.action, { method: 'POST' });
            if (!res.ok) return;
            const data = await res.json();
            const btn = form.querySelector('.action-btn');
            const labelEl = form.querySelector('.js-save-label');
            if (btn) btn.classList.toggle('saved', data.saved);
            if (labelEl) labelEl.textContent = data.saved ? 'Saved' : 'Save';
        } catch (err) {
            console.error('Save error:', err);
        }
    });
});
