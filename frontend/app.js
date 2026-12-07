(() => {
    const apiConfig = window.APP_CONFIG || {};
    const loginForm = document.getElementById('login-form');
    const contactForm = document.getElementById('contact-form');
    const appSection = document.getElementById('app-section');
    const contactList = document.getElementById('contact-list');
    const notice = document.getElementById('notice');
    const apiBaseInput = document.getElementById('api-base');
    const sessionStatus = document.getElementById('session-status');
    const logoutButton = document.getElementById('logout-button');
    const searchInput = document.getElementById('contact-search');
    const iaContact = document.getElementById('ia-contact');
    const iaButton = document.getElementById('ia-button');
    const iaResult = document.getElementById('ia-result');
    const iaHistory = document.getElementById('ia-history');
    const chartPeriod = document.getElementById('chart-period');
    const chartStatus = document.getElementById('chart-status');
    const themeToggle = document.getElementById('theme-toggle');
    let contacts = [];
    let editingId = null;
    let contactsChart = null;

    function configuredBase() {
        return (localStorage.getItem('api-base') || apiConfig.API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
    }

    apiBaseInput.value = configuredBase();
    apiBaseInput.addEventListener('change', () => {
        localStorage.setItem('api-base', apiBaseInput.value.trim().replace(/\/$/, ''));
        showNotice('URL del backend guardada.');
    });

    function showNotice(message, isError = false) {
        notice.textContent = message;
        notice.classList.toggle('error', isError);
        notice.hidden = !message;
    }

    function getErrorMessage(data, fallback) {
        if (typeof data === 'string') return data;
        if (data && typeof data === 'object') {
            return Object.entries(data)
                .map(([field, errors]) => `${field}: ${Array.isArray(errors) ? errors.join(' ') : errors}`)
                .join(' ') || fallback;
        }
        return fallback;
    }

    async function sendRequest(path, options = {}, retry = true) {
        const headers = new Headers(options.headers || {});
        const access = sessionStorage.getItem('access');
        if (access) headers.set('Authorization', `Bearer ${access}`);
        if (options.body) headers.set('Content-Type', 'application/json');

        const response = await fetch(`${configuredBase()}${path}`, { ...options, headers });
        if (response.status === 401 && retry && sessionStorage.getItem('refresh')) {
            const refreshResponse = await fetch(`${configuredBase()}/api/token/refresh/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh: sessionStorage.getItem('refresh') })
            });
            if (refreshResponse.ok) {
                const tokens = await refreshResponse.json();
                sessionStorage.setItem('access', tokens.access);
                return sendRequest(path, options, false);
            }
            clearSession();
            throw new Error('La sesión expiró. Inicia sesión nuevamente.');
        }

        const data = response.status === 204 ? null : await response.json().catch(() => null);
        if (!response.ok) throw new Error(getErrorMessage(data, `Error de API (${response.status}).`));
        return data;
    }

    function clearSession() {
        sessionStorage.removeItem('access');
        sessionStorage.removeItem('refresh');
        appSection.hidden = true;
        logoutButton.hidden = true;
        sessionStatus.textContent = 'Sin conexión';
        contactList.replaceChildren();
    }

    function makeCell(value) {
        const cell = document.createElement('td');
        cell.textContent = value || '-';
        return cell;
    }

    function categoryLabel(value) {
        return {
            CLIENTE: 'Cliente',
            PROSPECTO: 'Prospecto',
            SEGUIMIENTO: 'Seguimiento',
            SIN_CLASIFICAR: 'Sin clasificar'
        }[value] || 'Sin clasificar';
    }

    function renderContacts() {
        const query = searchInput.value.trim().toLowerCase();
        const visible = contacts.filter((contact) =>
            [contact.nombre, contact.apellido, contact.email, contact.telefono, contact.direccion, categoryLabel(contact.categoria)]
                .some((value) => (value || '').toLowerCase().includes(query))
        );
        contactList.replaceChildren();

        if (!visible.length) {
            const row = document.createElement('tr');
            const cell = document.createElement('td');
            cell.colSpan = 6;
            cell.textContent = 'No hay contactos que mostrar.';
            row.append(cell);
            contactList.append(row);
            return;
        }

        visible.forEach((contact) => {
            const row = document.createElement('tr');
            row.append(
                makeCell(`${contact.nombre} ${contact.apellido}`),
                makeCell(contact.email),
                makeCell(contact.telefono),
                makeCell(contact.direccion),
                makeCell(categoryLabel(contact.categoria))
            );
            const actions = document.createElement('td');
            const edit = document.createElement('button');
            edit.type = 'button';
            edit.textContent = 'Editar';
            edit.dataset.action = 'edit';
            edit.dataset.id = contact.id;
            const remove = document.createElement('button');
            remove.type = 'button';
            remove.textContent = 'Eliminar';
            remove.className = 'secondary-button';
            remove.dataset.action = 'delete';
            remove.dataset.id = contact.id;
            actions.append(edit, remove);
            row.append(actions);
            contactList.append(row);
        });
    }

    async function loadContacts() {
        contacts = await sendRequest('/api/contactos/');
        renderContacts();
        renderIaOptions();
        await loadChart();
        await loadHistory();
    }

    function renderIaOptions() {
        iaContact.replaceChildren();
        iaButton.disabled = !contacts.length;
        contacts.forEach((contact) => {
            const option = document.createElement('option');
            option.value = contact.id;
            option.textContent = `${contact.nombre} ${contact.apellido}`;
            iaContact.append(option);
        });
    }

    async function loadChart() {
        chartStatus.textContent = 'Cargando datos...';
        try {
            const data = await sendRequest(`/api/contactos/estadisticas/?meses=${chartPeriod.value}`);
            if (contactsChart) contactsChart.destroy();
            contactsChart = new Chart(document.getElementById('contacts-chart'), {
                type: 'bar',
                data: {
                    labels: data.por_mes.map((item) => item.label),
                    datasets: [{
                        label: 'Contactos registrados',
                        data: data.por_mes.map((item) => item.total),
                        backgroundColor: document.documentElement.dataset.theme === 'dark' ? '#818cf8' : '#6366f1',
                        borderRadius: 6
                    }]
                },
                options: { responsive: true, scales: { y: { beginAtZero: true } } }
            });
            chartStatus.textContent = `${data.total} contactos totales`;
        } catch (error) {
            chartStatus.textContent = error.message;
        }
    }

    async function loadHistory() {
        iaHistory.textContent = 'Cargando historial...';
        try {
            const history = await sendRequest('/api/resultados-ia/');
            iaHistory.replaceChildren();
            if (!history.length) {
                iaHistory.textContent = 'Todavía no hay análisis registrados.';
                return;
            }
            history.forEach((item) => {
                const article = document.createElement('article');
                const title = document.createElement('strong');
                title.textContent = `${item.contacto_nombre || 'Contacto'} - ${item.clasificacion}`;
                const summary = document.createElement('p');
                summary.textContent = item.resumen;
                const recommendation = document.createElement('p');
                recommendation.textContent = `Recomendación: ${item.recomendacion}`;
                const meta = document.createElement('small');
                meta.textContent = `Prioridad: ${item.nivel_prioridad} · Modelo: ${item.modelo}`;
                article.append(title, summary, recommendation, meta);
                iaHistory.append(article);
            });
        } catch (error) {
            iaHistory.textContent = error.message;
        }
    }

    loginForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        showNotice('');
        try {
            const response = await fetch(`${configuredBase()}/api/token/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    username: document.getElementById('username').value,
                    password: document.getElementById('password').value
                })
            });
            const tokens = await response.json().catch(() => null);
            if (!response.ok) throw new Error(getErrorMessage(tokens, 'No se pudo iniciar sesión.'));
            sessionStorage.setItem('access', tokens.access);
            sessionStorage.setItem('refresh', tokens.refresh);
            appSection.hidden = false;
            logoutButton.hidden = false;
            sessionStatus.textContent = 'Sesión activa';
            await loadContacts();
            showNotice('Sesión iniciada. API conectada.');
        } catch (error) {
            showNotice(error.message, true);
        }
    });

    contactForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        showNotice('');
        const contact = Object.fromEntries(new FormData(contactForm));
        const wasEditing = Boolean(editingId);
        const path = editingId ? `/api/contactos/${editingId}/` : '/api/contactos/';
        try {
            await sendRequest(path, {
                method: editingId ? 'PUT' : 'POST',
                body: JSON.stringify(contact)
            });
            contactForm.reset();
            editingId = null;
            document.getElementById('save-contact').textContent = 'Guardar contacto';
            document.getElementById('cancel-edit').hidden = true;
            await loadContacts();
            showNotice(wasEditing ? 'Contacto actualizado.' : 'Contacto guardado correctamente.');
        } catch (error) {
            showNotice(error.message, true);
        }
    });

    contactList.addEventListener('click', async (event) => {
        const button = event.target.closest('button[data-action]');
        if (!button) return;
        const contact = contacts.find((item) => String(item.id) === button.dataset.id);
        if (!contact) return;

        if (button.dataset.action === 'edit') {
            editingId = contact.id;
            for (const field of ['nombre', 'apellido', 'email', 'telefono', 'direccion', 'categoria']) {
                contactForm.elements[field].value = contact[field] || (field === 'categoria' ? 'SIN_CLASIFICAR' : '');
            }
            document.getElementById('save-contact').textContent = 'Actualizar contacto';
            document.getElementById('cancel-edit').hidden = false;
            contactForm.scrollIntoView({ behavior: 'smooth', block: 'start' });
            return;
        }

        if (window.confirm(`¿Eliminar a ${contact.nombre} ${contact.apellido}?`)) {
            try {
                await sendRequest(`/api/contactos/${contact.id}/`, { method: 'DELETE' });
                await loadContacts();
                showNotice('Contacto eliminado correctamente.');
            } catch (error) {
                showNotice(error.message, true);
            }
        }
    });

    document.getElementById('cancel-edit').addEventListener('click', () => {
        contactForm.reset();
        editingId = null;
        document.getElementById('save-contact').textContent = 'Guardar contacto';
        document.getElementById('cancel-edit').hidden = true;
    });

    logoutButton.addEventListener('click', () => {
        clearSession();
        showNotice('Sesión cerrada.');
    });

    searchInput.addEventListener('input', renderContacts);
    chartPeriod.addEventListener('change', loadChart);

    iaButton.addEventListener('click', async () => {
        if (!iaContact.value) return;
        iaButton.disabled = true;
        iaResult.hidden = false;
        iaResult.textContent = 'Analizando datos del contacto...';
        try {
            const result = await sendRequest(
                `/api/contactos/${iaContact.value}/analizar-ia/`,
                { method: 'POST', body: '{}' }
            );
            iaResult.replaceChildren();
            const title = document.createElement('strong');
            title.textContent = result.clasificacion;
            const summary = document.createElement('p');
            summary.textContent = result.resumen;
            const recommendation = document.createElement('p');
            recommendation.textContent = `Recomendación: ${result.recomendacion}`;
            const meta = document.createElement('p');
            meta.textContent = `Prioridad: ${result.nivel_prioridad} · Modelo: ${result.modelo}`;
            iaResult.append(title, summary, recommendation, meta);
            await loadHistory();
        } catch (error) {
            iaResult.textContent = error.message;
        } finally {
            iaButton.disabled = false;
        }
    });

    function applyTheme(theme) {
        document.documentElement.dataset.theme = theme;
        themeToggle.textContent = theme === 'dark' ? 'Modo claro' : 'Modo oscuro';
    }

    const savedTheme = localStorage.getItem('agenda-theme');
    applyTheme(savedTheme || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
    themeToggle.addEventListener('click', () => {
        const nextTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
        localStorage.setItem('agenda-theme', nextTheme);
        applyTheme(nextTheme);
        if (contactsChart) loadChart();
    });

    if (sessionStorage.getItem('access')) {
        appSection.hidden = false;
        logoutButton.hidden = false;
        sessionStatus.textContent = 'Sesión activa';
        loadContacts().catch((error) => showNotice(error.message, true));
    }
})();
