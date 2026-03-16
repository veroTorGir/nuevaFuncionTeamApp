
async function isValidAccessToken() {
    // Validación para redirigir a dashboard si ya se está autenticado
    const access_token = localStorage.getItem('access_token');
    if (!access_token) {
        return false;
    }
    
    try {
        // Validar que el token esté vigente
        const response = await axios.post('/api/token/verify/', {token: access_token});
        return response.status === 200;
    } catch (error) {
        // Si el token no es válido, intentar renovarlo con refresh_token
        const refresh_token = localStorage.getItem('refresh_token');
        if (!refresh_token) {
            clearTokens();
            return false;
        }

        try {
            const response = await axios.post('/api/token/refresh/', {refresh: refresh_token});
            if (response.status !== 200) {
                clearTokens();
                return false;
            }

            // Guardar los nuevos tokens
            localStorage.setItem('access_token', response.data.access);
            localStorage.setItem('refresh_token', response.data.refresh);
            return true;
        } catch (error) {
            clearTokens();
            return false;
        }
    }
}


function clearTokens() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
}

async function redirectIfAdminOrColaborator() {
    const currentPage = window.location.pathname;
    const routes = {
        login: '/',
        dashboardAdmin: '/dashboard/admin/',
        dashboardColaborator: '/dashboard/'
    };

    // Validar si el usuario está autenticado
    const isValid = await isValidAccessToken();
    if (!isValid) {
        if (currentPage !== routes.login) {
            window.location.href = routes.login;
        }
        return;
    }

    try {
        // Decodificar token y obtener grupos del usuario
        const access_token = localStorage.getItem('access_token');
        const decodedToken = JSON.parse(atob(access_token.split('.')[1]));
        const userGroups = decodedToken.groups;

        // Determinar la redirección según el rol
        if (userGroups.includes('admin')) {
            if (currentPage === routes.login) {
                window.location.href = routes.dashboardAdmin;
            } else if (currentPage !== routes.dashboardAdmin) {
                window.location.href = routes.dashboardAdmin;
            }
        } else if (userGroups.includes('colaborator')) {
            if (currentPage === routes.login) {
                window.location.href = routes.dashboardColaborator;
            } else if (currentPage !== routes.dashboardColaborator) {
                window.location.href = routes.dashboardColaborator;
            }
        } else {
            // Si no tiene ningún rol válido, redirigir al login
            clearTokens();
            window.location.href = routes.login;
        }
    } catch (error) {
        console.error('Error al validar roles:', error);
        clearTokens();
        window.location.href = routes.login;
    }
}
