/* ALPHABOOK — AJAX Comments */

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

document.addEventListener('DOMContentLoaded', () => {
    // Add comment
    document.addEventListener('submit', async (e) => {
        const form = e.target.closest('.js-comment-form');
        if (!form) return;
        e.preventDefault();
        const postId = form.dataset.postId;
        const input = form.querySelector('input[name="content"]');
        if (!input || !input.value.trim()) return;

        try {
            const res = await window.alphabookFetch(form.action, {
                method: 'POST',
                body: new FormData(form),
            });
            if (!res.ok) return;
            const data = await res.json();
            if (data.status === 'ok') {
                const list = document.querySelector(`.js-comments-list[data-post-id="${postId}"]`);
                if (list) {
                    const emptyMsg = list.querySelector('.js-no-comments');
                    if (emptyMsg) emptyMsg.remove();
                    const c = data.comment;
                    const avatarHtml = c.author_avatar
                        ? `<img src="${escapeHtml(c.author_avatar)}" alt="${escapeHtml(c.author_username)}" class="avatar avatar-sm">`
                        : `<div class="avatar-placeholder avatar-sm">${escapeHtml(c.author_initials)}</div>`;
                    const item = document.createElement('div');
                    item.className = 'comment-item';
                    item.id = `comment-${c.id}`;
                    item.innerHTML = `
                        ${avatarHtml}
                        <div class="comment-bubble">
                            <div class="comment-header">
                                <a href="${escapeHtml(c.author_url)}" class="comment-author">${escapeHtml(c.author_display_name)}</a>
                                <div class="comment-meta-actions"><span>${escapeHtml(c.created_at)}</span></div>
                            </div>
                            <p class="comment-content">${escapeHtml(c.content)}</p>
                        </div>
                    `;
                    list.appendChild(item);
                }
                document.querySelectorAll(`.js-comment-count-${postId}`).forEach((el) => {
                    el.textContent = data.comments_count;
                });
                input.value = '';
            }
        } catch (err) {
            console.error('Comment error:', err);
        }
    });

    // Delete comment
    document.addEventListener('submit', async (e) => {
        const form = e.target.closest('.js-delete-comment-form');
        if (!form) return;
        e.preventDefault();
        const postId = form.dataset.postId;
        const commentId = form.dataset.commentId;
        try {
            const res = await window.alphabookFetch(form.action, { method: 'POST' });
            if (!res.ok) return;
            const data = await res.json();
            if (data.status === 'ok') {
                const item = document.getElementById(`comment-${commentId}`);
                if (item) item.remove();
                document.querySelectorAll(`.js-comment-count-${postId}`).forEach((el) => {
                    el.textContent = data.comments_count;
                });
            }
        } catch (err) {
            console.error('Delete comment error:', err);
        }
    });
});
