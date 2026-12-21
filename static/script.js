// 1. Отображение имени выбранного файла и поддержка перетаскивания (Drag-and-Drop)
const fileInput = document.getElementById('image');
const fileNameDisplay = document.getElementById('file-name');
const dropzone = document.getElementById('dropzone');

fileInput.addEventListener('change', () => {
    if (fileInput.files.length > 0) {
        fileNameDisplay.textContent = fileInput.files[0].name;
        fileNameDisplay.classList.add('selected');
    }
});

['dragover', 'dragenter'].forEach(evt => {
    dropzone.addEventListener(evt, e => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });
});

['dragleave', 'drop'].forEach(evt => {
    dropzone.addEventListener(evt, e => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
    });
});

dropzone.addEventListener('drop', e => {
    if (e.dataTransfer.files.length > 0) {
        fileInput.files = e.dataTransfer.files;
        fileNameDisplay.textContent = e.dataTransfer.files[0].name;
        fileNameDisplay.classList.add('selected');
    }
});

// 2. Переключатель направления полос (кнопки <-> скрытый select формы Flask)
const dirSelect = document.getElementById('direction-select');
const segButtons = document.querySelectorAll('.seg-btn');

function syncSegButtons(val) {
    segButtons.forEach(btn => {
        btn.classList.toggle('active', btn.dataset.val === val);
    });
}
syncSegButtons(dirSelect.value);

segButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        dirSelect.value = btn.dataset.val;
        syncSegButtons(btn.dataset.val);
    });
});

// 3. Синхронизация числового поля и ползунка ширины полосы
const widthNum = document.getElementById('width-num');
const widthRange = document.getElementById('width-range');

widthRange.addEventListener('input', () => {
    widthNum.value = widthRange.value;
});

widthNum.addEventListener('input', () => {
    const v = Math.min(200, Math.max(1, Number(widthNum.value) || 1));
    widthRange.value = v;
});

// 4. Переключение полей настроек водяного знака
const wmType = document.getElementById('wm-type');
const wmOptions = document.getElementById('wm-options');
const wmTextWrap = document.getElementById('wm-text-wrap');
const wmLogoWrap = document.getElementById('wm-logo-wrap');

function updateWatermarkUI() {
    if (!wmType) return;
    const val = wmType.value;
    if (val === 'none') {
        wmOptions.style.display = 'none';
    } else {
        wmOptions.style.display = 'flex';
        wmTextWrap.style.display = (val === 'text') ? 'block' : 'none';
        wmLogoWrap.style.display = (val === 'image') ? 'block' : 'none';
    }
}

if (wmType) {
    wmType.addEventListener('change', updateWatermarkUI);
    updateWatermarkUI();
}
