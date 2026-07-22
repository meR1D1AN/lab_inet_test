(function () {
    const form = document.getElementById('contact-form');
    const statusEl = document.getElementById('form-status');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
    const successMessage = 'Обращение успешно принято, ожидайте ответа на ваш email.';

    if (!form) {
        return;
    }

    function setStatus(message, type) {
        statusEl.textContent = message;
        statusEl.className = 'form-status';
        if (type) {
            statusEl.classList.add(`form-status--${type}`);
        }
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();

        const formData = new FormData(form);
        const payload = {
            name: String(formData.get('name') || '').trim(),
            phone: String(formData.get('phone') || '').trim(),
            email: String(formData.get('email') || '').trim(),
            comment: String(formData.get('comment') || '').trim(),
            consent_accepted: formData.get('consent_accepted') === 'on',
        };

        if (!payload.consent_accepted) {
            setStatus(
                'Необходимо согласие на обработку персональных данных.',
                'error',
            );
            return;
        }

        const submitButton = form.querySelector('button[type="submit"]');
        if (submitButton) {
            submitButton.disabled = true;
        }
        setStatus('Отправка...', '');

        try {
            const response = await fetch('/api/contact/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || '',
                },
                body: JSON.stringify(payload),
            });

            const data = await response.json();

            if (!response.ok) {
                const message = data?.errors?.[0]?.message || 'Не удалось отправить форму.';
                setStatus(message, 'error');
                return;
            }

            setStatus(successMessage, 'success');
            form.reset();
        } catch {
            setStatus('Сетевая ошибка. Попробуйте позже.', 'error');
        } finally {
            if (submitButton) {
                submitButton.disabled = false;
            }
        }
    });
})();
