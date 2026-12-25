document.addEventListener('DOMContentLoaded', () => {
    // 1. Add Story image live preview
    const fileInput = document.querySelector('.story-file-input');
    const previewImg = document.getElementById('storyPreviewImg');
    const placeholder = document.getElementById('storyPlaceholder');
    const removeBtn = document.getElementById('storyRemovePreview');

    if (fileInput && previewImg && placeholder && removeBtn) {
        fileInput.addEventListener('change', () => {
            const file = fileInput.files && fileInput.files[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = (e) => {
                previewImg.src = e.target.result;
                previewImg.hidden = false;
                placeholder.hidden = true;
                removeBtn.hidden = false;
            };
            reader.readAsDataURL(file);
        });

        removeBtn.addEventListener('click', () => {
            fileInput.value = '';
            previewImg.src = '';
            previewImg.hidden = true;
            placeholder.hidden = false;
            removeBtn.hidden = true;
        });
    }

    // 2. Story Viewer auto-advance & keyboard navigation
    const viewer = document.getElementById('storyViewer');
    if (!viewer) return;

    const nextUrl = viewer.dataset.nextUrl || '';
    const prevUrl = viewer.dataset.prevUrl || '';
    const closeUrl = viewer.dataset.closeUrl || '/';
    const duration = parseInt(viewer.dataset.duration || '6000', 10);
    const progressEl = document.getElementById('activeStoryProgress');
    const pauseBtn = document.getElementById('storyPauseBtn');
    const viewsToggle = document.getElementById('storyViewsToggle');
    const viewersPanel = document.getElementById('storyViewersPanel');
    const viewersClose = document.getElementById('storyViewersClose');

    let paused = false;
    let elapsed = 0;
    let lastTick = performance.now();
    let rafId = null;

    function tick(now) {
        if (!paused) {
            elapsed += now - lastTick;
            const pct = Math.min(100, (elapsed / duration) * 100);
            if (progressEl) {
                progressEl.style.width = `${pct}%`;
            }
            if (elapsed >= duration) {
                if (nextUrl) {
                    window.location.href = nextUrl;
                } else {
                    window.location.href = closeUrl;
                }
                return;
            }
        }
        lastTick = now;
        rafId = requestAnimationFrame(tick);
    }

    function setPaused(state) {
        paused = state;
        lastTick = performance.now();
        if (pauseBtn) {
            pauseBtn.setAttribute('aria-label', paused ? 'Resume story' : 'Pause story');
            pauseBtn.innerHTML = paused ? '<i data-lucide="play"></i>' : '<i data-lucide="pause"></i>';
            if (window.lucide && typeof window.lucide.createIcons === 'function') {
                window.lucide.createIcons();
            }
        }
    }

    if (pauseBtn) {
        pauseBtn.addEventListener('click', () => setPaused(!paused));
    }

    if (viewsToggle && viewersPanel) {
        viewsToggle.addEventListener('click', () => {
            viewersPanel.hidden = false;
            setPaused(true);
        });
    }

    if (viewersClose && viewersPanel) {
        viewersClose.addEventListener('click', () => {
            viewersPanel.hidden = true;
            setPaused(false);
        });
    }

    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight' && nextUrl) {
            window.location.href = nextUrl;
        } else if (e.key === 'ArrowLeft' && prevUrl) {
            window.location.href = prevUrl;
        } else if (e.key === 'Escape') {
            if (viewersPanel && !viewersPanel.hidden) {
                viewersPanel.hidden = true;
                setPaused(false);
            } else {
                window.location.href = closeUrl;
            }
        } else if (e.key === ' ') {
            e.preventDefault();
            setPaused(!paused);
        }
    });

    rafId = requestAnimationFrame(tick);
});
