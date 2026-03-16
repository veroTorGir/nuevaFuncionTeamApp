// middleware
redirectIfAdminOrColaborator();

window.addEventListener('load', () => {
    // Create Vuetify instance for Vue 3
    const vuetify = Vuetify.createVuetify();

    // Create Vue 3 app with Composition API
    const { createApp, ref, reactive, onMounted } = Vue;
    
    const app = createApp({
        delimiters: ['[[', ']]'],
        props: {
            source: String,
        },
        setup() {
            // Reactive state
            const isLoading = ref(true);
            const email = ref('');
            const password = ref('');
            const userId = ref(null);
            const userGroups = ref([]);
            const baseDialogInfo = reactive({
                opened: false,
                color: "red",
                message: ""
            });

            // Methods
            const login = () => {
                const payload = {
                    email: email.value,
                    username: email.value,
                    password: password.value
                };
                
                axios.post('/api/token/', payload)
                    .then(r => {
                        // Guardar token en localStorage
                        localStorage.setItem('access_token', r.data.access);
                        localStorage.setItem('refresh_token', r.data.refresh);
                        
                        // Configurar el token en las cabeceras de axios
                        axios.defaults.headers.common['Authorization'] = `Bearer ${r.data.access}`;
        
                        // Redirect to dashboard page
                        redirectIfAdminOrColaborator(r.data.access);
                    })
                    .catch((error) => {
                        baseDialogInfo.opened = true;
                        baseDialogInfo.message = "Contraseña o usuario incorrecto";
                    });
            };
            
            const redirectIfAdminOrColaborator = (access_token) => {
                // Obtener el id del usuario
                // Decode token
                try {
                    const decodedToken = JSON.parse(atob(access_token.split('.')[1]));
                    userId.value = decodedToken.user_id;
                    userGroups.value = decodedToken.groups;

                    // Validar si el usuario es administrador
                    if (userGroups.value.indexOf('admin') > -1) {
                        location.href = "/dashboard/admin/";
                    } else if (userGroups.value.indexOf('colaborator') > -1) {
                        location.href = "/dashboard/";
                    } else {
                        baseDialogInfo.opened = true;
                        baseDialogInfo.message = "No tienes permisos para acceder al dashboard";
                    }
                } catch (error) {
                    console.log(error);
                }
            };

            // Lifecycle hooks (equivalent to created in Vue 2)
            onMounted(() => {
                // Set loading to false after initial setup
                isLoading.value = false;
            });

            // Return all reactive properties and methods to be used in the template
            return {
                isLoading,
                email,
                password,
                baseDialogInfo,
                userId,
                userGroups,
                login,
                redirectIfAdminOrColaborator
            };
        }
    });

    // Mount the Vue app
    app.use(vuetify).mount('#app');
});
