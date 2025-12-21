document.getElementById('upload-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById('file-input');
    if (!fileInput.files.length) return;

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    const submitButton = e.target.querySelector('button[type="submit"]');
    const originalButtonText = submitButton.textContent;
    submitButton.textContent = 'Processing...';
    submitButton.disabled = true;

    document.getElementById('results').style.display = 'none';
    document.getElementById('error-message').style.display = 'none';

    try {
        const response = await fetch('/detect', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || `Server error: ${response.status}`);
        }

        const data = await response.json();

        document.getElementById('original-img').src = data.original_image;
        document.getElementById('annotated-img').src = data.annotated_image;

        const detectionsDiv = document.getElementById('detections');

        if (data.detections && data.detections.length > 0) {
            const classIcons = {
                'Алюминиевая банка': '🥫',
                'Стеклянная бутылка': '🍾',
                'Пластиковая бутылка (PET)': '🧴',
                'Пластиковый контейнер (HDPE)': '🥤'
            };

            let detectionItems = '';
            data.detections.forEach((det, index) => {
                const icon = classIcons[det.class] || '🗑️';
                const confidencePercent = (det.confidence * 100).toFixed(1);

                detectionItems += `
                    <div class="detection-item">
                        <div class="detection-header">
                            <span class="detection-icon">${icon}</span>
                            <span class="detection-class"><strong>${index + 1}. ${det.class}</strong></span>
                            <span class="detection-confidence">${confidencePercent}%</span>
                        </div>
                        <div class="detection-details">
                            <small>Координаты: [${det.bbox.map(coord => coord.toFixed(1)).join(', ')}]</small>
                        </div>
                    </div>
                `;
            });

            let classStats = '';
            Object.entries(data.class_counts).forEach(([cls, count]) => {
                const icon = classIcons[cls] || '🗑️';
                classStats += `<span class="class-stat">${icon} ${cls}: ${count}</span>`;
            });

            detectionsDiv.innerHTML = `
                <div class="stats-summary">
                    <h3>📊 Результаты детекции</h3>
                    <div class="total-objects">
                        <strong>Всего объектов:</strong> ${data.total_objects}
                    </div>
                    <div class="class-stats">
                        <strong>Распределение:</strong><br>
                        <div class="class-stats-grid">${classStats}</div>
                    </div>
                </div>
                <div class="detections-list">
                    <h4>🔍 Обнаруженные объекты:</h4>
                    ${detectionItems}
                </div>
            `;
        } else {
            detectionsDiv.innerHTML = `
                <div class="no-detections">
                    <h3>🔍 Результаты детекции</h3>
                    <p>На изображении не обнаружено объектов мусора.</p>
                    <p class="hint">Попробуйте загрузить другое изображение с более четкими объектами.</p>
                </div>
            `;
        }

        document.getElementById('results').style.display = 'block';
    } catch (error) {
        console.error('Error:', error);
        document.getElementById('error-message').textContent = 'Ошибка детекции: ' + error.message;
        document.getElementById('error-message').style.display = 'block';
    } finally {
        submitButton.textContent = originalButtonText;
        submitButton.disabled = false;
    }
});

async function loadClassInfo() {
    try {
        const response = await fetch('/class-info');
        if (response.ok) {
            const data = await response.json();
            console.log('Доступные классы:', data.classes);
        }
    } catch (error) {
        console.error('Error loading class info:', error);
    }
}

window.addEventListener('beforeunload', async () => {
    try {
        await fetch('/cleanup', { method: 'POST' });
    } catch (error) {
        console.error('Cleanup error:', error);
    }
});

window.addEventListener('DOMContentLoaded', loadClassInfo);
