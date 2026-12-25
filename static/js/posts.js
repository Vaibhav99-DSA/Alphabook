/* ALPHABOOK — Post Image Preview */

document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.querySelector('input[type="file"][name="image"]');
    const previewWrap = document.getElementById('composerPreviewWrap');
    const previewImg = document.getElementById('composerPreviewImg');
    const removeBtn = document.getElementById('removePreviewBtn');

    if (fileInput && previewWrap && previewImg) {
        fileInput.addEventListener('change', () => {
            const file = fileInput.files && fileInput.files[0];
            if (file && file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = (ev) => {
                    previewImg.src = ev.target.result;
                    previewWrap.style.display = 'block';
                };
                reader.readAsDataURL(file);
            } else {
                previewImg.src = '';
                previewWrap.style.display = 'none';
            }
        });
    }

    if (removeBtn && fileInput && previewWrap && previewImg) {
        removeBtn.addEventListener('click', () => {
            fileInput.value = '';
            previewImg.src = '';
            previewWrap.style.display = 'none';
        });
    }
});
