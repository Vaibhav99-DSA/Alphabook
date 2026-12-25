/* ALPHABOOK — Main UI & Shared Utilities */

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

window.alphabookFetch = function (url, options = {}) {
    const headers = Object.assign({
        'X-CSRFToken': getCookie('csrftoken'),
        'X-Requested-With': 'XMLHttpRequest',
    }, options.headers || {});
    return fetch(url, Object.assign({}, options, { headers }));
};

document.addEventListener('DOMContentLoaded', () => {
    // Initialize Lucide icons if loaded
    if (window.lucide && typeof window.lucide.createIcons === 'function') {
        window.lucide.createIcons();
    }

    // Mobile navigation toggle
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const sidebarLeft = document.getElementById('sidebarLeft');
    if (mobileMenuBtn && sidebarLeft) {
        mobileMenuBtn.addEventListener('click', () => {
            sidebarLeft.classList.toggle('open');
        });
    }

    // Dismiss alert messages
    document.querySelectorAll('.alert-close').forEach((btn) => {
        btn.addEventListener('click', () => {
            const alert = btn.closest('.alert');
            if (alert) alert.remove();
        });
    });

    // AJAX Follow / Unfollow
    document.addEventListener('submit', async (e) => {
        const form = e.target.closest('.js-follow-form');
        if (!form) return;
        e.preventDefault();
        try {
            const res = await window.alphabookFetch(form.action, { method: 'POST' });
            if (!res.ok) return;
            const data = await res.json();
            const btn = form.querySelector('button');
            if (btn) {
                if (data.is_following) {
                    btn.textContent = 'Following';
                    btn.classList.remove('btn-primary', 'btn-outline');
                    btn.classList.add('btn-secondary');
                } else {
                    btn.textContent = 'Follow';
                    btn.classList.remove('btn-secondary');
                    btn.classList.add('btn-primary');
                }
            }
            const followersEl = document.getElementById('followersCount');
            if (followersEl && typeof data.followers_count === 'number') {
                followersEl.textContent = data.followers_count;
            }
        } catch (err) {
            console.error('Follow error:', err);
        }
    });
});
