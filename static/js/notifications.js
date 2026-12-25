/* ALPHABOOK — AJAX Notifications */

document.addEventListener('DOMContentLoaded', () => {
    const updateBadge = (count) => {
        const badge = document.getElementById('navUnreadBadge');
        if (!badge) return;
        if (count > 0) {
            badge.textContent = count;
        } else {
            badge.remove();
        }
    };

    document.addEventListener('submit', async (e) => {
        const form = e.target.closest('.js-mark-read-form');
        if (!form) return;
        e.preventDefault();
        const id = form.dataset.id;
        try {
            const res = await window.alphabookFetch(form.action, { method: 'POST' });
            if (!res.ok) return;
            const data = await res.json();
            const row = document.getElementById(`notif-${id}`);
            if (row) {
                row.classList.remove('unread');
                const dot = row.querySelector('.unread-dot');
                if (dot) dot.remove();
            }
            form.remove();
            updateBadge(data.unread_count);
        } catch (err) {
            console.error('Notification mark read error:', err);
        }
    });

    const markAllForm = document.getElementById('markAllReadForm');
    if (markAllForm) {
        markAllForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            try {
                const res = await window.alphabookFetch(markAllForm.action, { method: 'POST' });
                if (!res.ok) return;
                document.querySelectorAll('.notification-item.unread').forEach((row) => {
                    row.classList.remove('unread');
                    const dot = row.querySelector('.unread-dot');
                    if (dot) dot.remove();
                    const f = row.querySelector('.js-mark-read-form');
                    if (f) f.remove();
                });
                updateBadge(0);
            } catch (err) {
                console.error('Mark all read error:', err);
            }
        });
    }

    const promoCard = document.getElementById('enableNotificationsCard');
    const promoBtn = document.getElementById('enableNotificationsBtn');
    if (promoCard && promoBtn) {
        if (!('Notification' in window) || Notification.permission === 'granted') {
            promoCard.style.display = 'none';
        } else if (Notification.permission === 'denied') {
            promoBtn.disabled = true;
            promoBtn.textContent = 'Notifications Blocked';
        } else {
            promoBtn.addEventListener('click', async () => {
                try {
                    const result = await Notification.requestPermission();
                    if (result === 'granted') {
                        promoCard.style.display = 'none';
                    } else if (result === 'denied') {
                        promoBtn.disabled = true;
                        promoBtn.textContent = 'Notifications Blocked';
                    }
                } catch (err) {
                    console.error('Notification permission error:', err);
                }
            });
        }
    }
});
