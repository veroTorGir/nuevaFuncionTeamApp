// Import Vue 3 components from CDN (to add in your HTML)
// <script src="https://unpkg.com/vue@3/dist/vue.global.js"></script>
// <script src="https://cdn.jsdelivr.net/npm/vuetify@3/dist/vuetify.min.js"></script>

// middleware
redirectIfAdminOrColaborator();

// Create Vue app when page loads
window.addEventListener('load', () => {
    // Create Vuetify instance for Vue 3
    const vuetify = Vuetify.createVuetify();

    // Create Vue 3 app
    const { createApp, ref, computed, watch, reactive, onMounted } = Vue;
    
    const app = createApp({
        delimiters: ['[[', ']]'],
        props: {
            source: String,
        },
        setup() {
            // Reactive state using Vue 3 Composition API
            const isLoading = ref(true);
            const isAssigningWallet = ref(false);
            const axiosInstance = ref(null);
            const drawer = ref(false);
            const walletDialog = reactive({
                show: false,
                publicKey: '',
                error: '',
                colaborator: null
            });
            const sidebarItems = ref([
                {
                    title: "Equipo",
                    icon: "mdi-account-group",
                    enabled: true
                },
                {
                    title: "Tiendita",
                    icon: "mdi-cart",
                    enabled: true
                },
                {
                    title: "Restaurante",
                    icon: "mdi-silverware",
                    enabled: true
                },
                {
                    title: "Reportes",
                    icon: "mdi-chart-box",
                    enabled: true
                }
            ]);
            const selectedSideItem = ref(0);
            const headerDate = ref((new Date()).toLocaleDateString(
                "es-CO",
                {
                    weekday: "long",
                    year: "numeric",
                    month: "long",
                    day: "numeric",
                }
            ));
            
            const headerSocketOpen = ref(false);
            
            // Variables para reportes de comida
            const reportDateFrom = ref('');
            const reportDateTo = ref('');
            const reportType = ref('json');
            const selectedCompany = ref(null);
            const companies = ref([]);
            const reportTypes = ref([
                { text: 'Excel', value: 'json' },
                { text: 'Google Sheet', value: 'gsheet' }
            ]);
            const spreadSheetUrl = ref('');
            const clientEmail = ref('');
            const isGeneratingReport = ref(false);
            const reportResults = ref(null);
            const searchReport = ref('');
            const colaborators = ref([]);
            const areas = ref([globalAreaMockObj]);
            const scheduleRooms = ref([globalScheduleRoomMockObj]);
            const stock = ref([]);
            const teamTextField = ref("");
            const teamSearch = ref("");
            const selectedArea = ref(globalAreaMockObj.id);
            const selectedScheduleRoom = ref(globalScheduleRoomMockObj.id);
            const selectedColaborator = ref(null);
            const selectedColaboratorStaff = ref(null);
            const cart = ref([]);
            const dialog = ref(false);
            const onBuy = ref(true);
            const loadBtn = ref(false);
            const userId = ref(null);
            const userGroups = ref([]);
            
            // Sección de puerta
            const doorList = ref([]);
            const doorListDialog = ref(false);
            const doorSelected = ref(null);
            
            // Sección de restaurante
            const restaurantTableHeaders = ref([
                {
                    title: 'Nombre',
                    align: 'start',
                    sortable: false,
                    value: 'user.first_name',
                },
                {
                    title: 'Desayuno',
                    value: 'today.breakfast'
                },
                {
                    title: 'Desayuno Vegetariano',
                    value: 'today.breakfast_vegan'
                },
                {
                    title: 'Almuerzo',
                    value: 'today.lunch'
                },
                {
                    title: 'Almuerzo Vegetariano',
                    value: 'today.lunch_vegan'
                },
                {
                    title: 'Cena',
                    value: 'today.dinner'
                },
                {
                    title: 'Cena Vegetariana',
                    value: 'today.dinner_vegan'
                },
            ]);
            const restaurantTableSearch = ref("");
            const restaurantTableTextField = ref("");
            const restaurantPage = ref(1);
            const restaurantTablePerPage = ref(10);
            const restaurantTableLoading = ref(false);
            const restaurantTableTotalItems = ref(0);

            const notificationSongOff = ref(new Audio("/static_main/dashboard/sound/foodOff-LongPop.wav"));
            const notificationSongOn = ref(new Audio("/static_main/dashboard/sound/foodOn-mysteryAlert.wav"));
            const nofitifacionSongWaiting = ref(true);
            
            const accumulatedValues = ref([
                {
                    name: "Desayuno",
                    icon: "mdi-food-apple",
                    limitHour: "7:20 AM",
                    dateLimit: '07:20:00-05:00', // 7:20 AM
                    total: 0,
                    totalVegan: 0,
                },
                {
                    name: "Almuerzo",
                    icon: "mdi-food",
                    limitHour: "9:15 AM",
                    dateLimit: '09:15:00-05:00', // 9:15 AM
                    total: 0,
                    totalVegan: 0,
                },
                {
                    name: "Comida",
                    icon: "mdi-pasta",
                    limitHour: "3:00 PM",
                    dateLimit: '15:00:00-05:00', // 3:00 PM
                    total: 0,
                    totalVegan: 0,
                }
            ]);
            let restaurantSocket = null;

            // Función para cargar las compañías
            const loadCompanies = async () => {
                try {
                    const response = await axiosInstance.value.get('/api/companies/');
                    companies.value = response.data;
                } catch (error) {
                    console.error('Error al cargar compañías:', error);
                }
            };

            // Lifecycle hooks (onMounted)
            onMounted(() => {
                const token = localStorage.getItem('access_token');
                if (!token) {
                    window.location.href = '/';
                    return;
                }

                axiosInstance.value = axios.create({
                    headers: {
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json',
                    },
                });

                // Obtener el id del usuario
                // Decode token
                let decodedToken = JSON.parse(atob(localStorage.getItem('access_token').split('.')[1]));
                userId.value = decodedToken.user_id;
                userGroups.value = decodedToken.groups;

                // Seleccionar item de barra lateral
                mtSelectedSideItemSuperUser();

                // // Consultar lista de puertas
                // doors();

                // Consultar datos
                axiosInstance.value.get('/dashboard/area/').then(response => {
                    if (response.data.length > 0) {
                        areas.value.push(...response.data);
                    }
                });

                axiosInstance.value.get('/dashboard/schedule/rooms/').then(response => {
                    if (response.data.length > 0) {
                        scheduleRooms.value.push(...response.data);
                    }
                });

                requestColaboratorList({ page: 1, itemsPerPage: restaurantTablePerPage.value });

                // axiosInstance.value.get('/store/stock/').then(response => {
                //     stock.value = response.data;
                // });

                // Socket conexion
                restaurantSocketStartConnection();

                // Obtener el email para Google Sheets
                getClientEmail();
                // Cargar compañías
                loadCompanies();

                isLoading.value = false;
            });
            
            // Methods
            // Authentication
            const logout = () => {
                localStorage.removeItem('access_token');
                localStorage.removeItem('refresh_token');
                location.href = "/";
            };

            // Socket connection
            const restaurantSocketStartConnection = () => {
                // Socket conexion
                let proto = (window.location.protocol == 'http:') ? 'ws://' : 'wss://';
                let authParams = `?token=${localStorage.getItem('access_token')}`;
                restaurantSocket = new WebSocket(proto + window.location.host + '/ws/restaurant/' + authParams);
                restaurantOnOpen();
                restaurantOnClose();
                restaurantOnMessage();
            };
            const restaurantOnMessage = () => {
                restaurantSocket.onmessage = (e) => {
                    let data = JSON.parse(e.data);
                    if (!data.initial) { // Si es un mensaje despues de la primera conexión
                        let scheduleDayObj = data.data;
                        let scheduleDayError = data.errors;

                        if (Object.keys(scheduleDayObj).length > 0) { // No hay errores
                            let breakfastChanged = false;
                            let breakfastVeganChanged = false;
                            let lunchChanged = false;
                            let lunchVeganChanged = false;
                            let dinnerChanged = false;
                            let dinnerVeganChanged = false;

                            colaborators.value.forEach(e => {
                                if (e.today.id == scheduleDayObj.id) {
                                    // Validar si alguna de las opciones cambió de true a false o viceversa
                                    // Si alguna variable queda en -1 entonces cambió de false a true (songOn)
                                    // Si alguna variable queda en 1 entonces cambió de true a false (songOff)
                                    breakfastChanged = e.today.breakfast - scheduleDayObj.breakfast;
                                    breakfastVeganChanged = e.today.breakfast - scheduleDayObj.breakfast_vegan;
                                    lunchChanged = e.today.lunch - scheduleDayObj.lunch;
                                    lunchVeganChanged = e.today.lunch - scheduleDayObj.lunch_vegan;
                                    dinnerChanged = e.today.dinner - scheduleDayObj.dinner;
                                    dinnerVeganChanged = e.today.dinner - scheduleDayObj.dinner_vegan;

                                    e.today.breakfast = scheduleDayObj.breakfast;
                                    e.today.breakfast_vegan = scheduleDayObj.breakfast_vegan;
                                    e.today.lunch = scheduleDayObj.lunch;
                                    e.today.lunch_vegan = scheduleDayObj.lunch_vegan;
                                    e.today.dinner = scheduleDayObj.dinner;
                                    e.today.dinner_vegan = scheduleDayObj.dinner_vegan;
                                }
                            });

                            if (nofitifacionSongWaiting.value) {
                                let songOff = [
                                    breakfastChanged,
                                    breakfastVeganChanged,
                                    lunchChanged,
                                    lunchVeganChanged,
                                    dinnerChanged,
                                    dinnerVeganChanged,
                                ].indexOf(-1) == -1;
                                if (songOff) {
                                    notificationSongOff.value.play();
                                } else {
                                    notificationSongOn.value.play();
                                }
                            }
                            
                            // Actualizar acumulados de las comidas pedidas
                            getAccumulatedValues();

                        } else {
                            // TODO: Mostrar una alerta mas bonita
                            alert(scheduleDayError)
                        }
                    }
                }
            };
            const restaurantOnOpen = () => {
                restaurantSocket.onopen = (e) => {
                    headerSocketOpen.value = true;
                }
            };
            
            const restaurantOnClose = () => {
                restaurantSocket.onclose = async (e) => {
                    headerSocketOpen.value = false;
                    await restaurantShowMessageOnClose();
                }
            };

            const restaurantShowMessageOnClose = async () => {
                // TODO: Mostrar alerta para sugerir recargar la página y crear una nueva conexión al socket
                // si se acepta la sugerencia.
                const { value: accept } = await Swal.fire({
                    title: '¡Wifi desconectado!',
                    text: `Intente aceptar la reconexión o recargue la página. Si esto no funciona, espere un minuto y vuelva a intentar`,
                    icon: 'warning',
                    confirmButtonText: 'Reconectar',
                    confirmButtonColor: '#4caf50',
                    inputValidator: (result) => {
                        return !result
                    }
                });
                // Si se acepta la reconexión se hace una nueva llamada al socket y a todas las funciones relacionadas
                if (accept) {
                    requestColaboratorList({ page: restaurantPage.value, itemsPerPage: restaurantTablePerPage.value });
                    restaurantSocketStartConnection();
                }
            };

            // Get Colaborator List
            const requestColaboratorList = ({ page, itemsPerPage }) => {
                // Loading state
                restaurantTableLoading.value = true;
                // Consultar la lista de colaboradores

                let endpoint = '/api/admin_store/colaborator/?page_size=' + itemsPerPage + '&page=' + page;

                // Añadir filtro por área si está seleccionada
                if (selectedArea.value && selectedArea.value !== globalAreaMockObj.id) {
                    endpoint += '&position__area_fk=' + selectedArea.value;
                }

                // Añadir filtro por sala si está seleccionada
                if (selectedScheduleRoom.value && selectedScheduleRoom.value !== globalScheduleRoomMockObj.id) {
                    endpoint += '&rooms=' + selectedScheduleRoom.value;
                }

                // Usar teamSearch para la vista de equipo o restaurantTableTextField para la vista de restaurante
                if (sidebarItems.value[selectedSideItem.value].title === "Equipo") {
                    if (teamSearch.value) {
                        endpoint += '&search=' + teamSearch.value;
                    }
                } else if (restaurantTableTextField.value) {
                    endpoint += '&search=' + restaurantTableTextField.value;
                }

                axiosInstance.value.get(endpoint).then(async response => {
                    // Agregar el scheduleDay de hoy y consultar balances
                    const colaboratorsWithBalances = await Promise.all(response.data.results.map(async e => {
                        const balance = await fetchColaboratorBalance(e.id);
                        return {
                            ...e,
                            today: selectScheduleDay(e),
                            balance: balance
                        };
                    }));
                    
                    colaborators.value = colaboratorsWithBalances;
                    restaurantTableTotalItems.value = response.data.count;
                    restaurantTableLoading.value = false;
                });
            };


            // Seccion (Home, Equipo)
            const selectColaborator = (colaborator) => {
                selectedColaborator.value = colaborator;
                selectedSideItem.value = sidebarItems.value.findIndex(e => e.title === "Tiendita");
                enableSideBarItem({title: "Tiendita"});
                // TODO: Poner la foto del usuario seleccionado en en la sidebarItem de Tiendita
            };

            // Seccion de manejo de barra lateral
            // param {string} title - Nombre del item de la barra lateral

            const enableSideBarItem = ({title}) => {
                for (const item of sidebarItems.value) {
                    if (item.title === title) {
                        item.enabled = true;
                    } else {
                        item.enabled = false;
                    }
                }
            };
            
            const mtSelectedSideItemSuperUser = () => {
                // También cambia el item seleccionado en la barra de menu izq.
                // 3 es el indice de la lista 'this.sidebarItems' que representa al Restaurante
                selectedSideItem.value = sidebarItems.value.findIndex(e => e.title === "Restaurante");

                // Solo si es superusuario puede ver el numero acumulado de comidas
                getAccumulatedValues();
            };

            // Seccion Puerta
            const openDoor = (door_id) => {
                axiosInstance.value.get(`/api/colaborator/open_door/?door_id=${door_id}`).then(response => {
                    if (response.status == 200) {
                        Swal.fire({
                            title: 'Información de Don Victor',
                            text: "Puerta abierta por 1.5 seg",
                            icon: 'success',
                            confirmButtonText: 'Ok',
                            confirmButtonColor: '#000000',
                        });
                    }
                });
            };
            
            const doors = () => {
                axiosInstance.value.get('/api/colaborator/doors/').then(response => {
                    if (response.status == 200) {
                        doorList.value = response.data;
                    } else {
                        doorList.value = globalDoorMockObj;
                    }
                }).catch((error) => {
                    console.log("Error al consultar las puertas");
                    doorList.value = globalDoorMockObj;
                });
            };

            // Seccion Tiendita
            const addToCart = (productId) => {
                let product = stock.value.find(e => e.id == productId);
                if (inCart(productId) < product.quantity) {
                    cart.value.push(product);
                }
            };
            
            const removeFromCart = (productId) => {
                let product = stock.value.find(e => e.id == productId);
                if (product) {
                    let index = cart.value.indexOf(productId);
                    cart.value.splice(index, 1);
                }
            };
            
            const inCart = (productId) => {
                if (cart.value.length > 0) {
                    let items = cart.value.filter(e => e.id == productId);
                    return items.length;
                } else {
                    return 0;
                }
            };
            const openDialog = () => {
                // Use the computed property directly
                if (cartFiltered.value.length > 0) {
                    dialog.value = true;
                } else {
                    Swal.fire({
                        title: 'Información de doña rosita',
                        text: "No gaste su dinero sin seleccionar un producto",
                        icon: 'warning',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    });
                    dialog.value = false;
                }
            };
            const buy = () => {
                let stockArray = [];
                let quantityArray = [];
                cartFiltered.value.forEach(item => {
                    stockArray.push(item.id);
                    quantityArray.push(inCart(item.id));
                });
                let payload = {
                    "user": selectedColaborator.value.user.id,
                    "stock": stockArray,
                    "quantity": quantityArray
                };
                loadBtn.value = true;
                axiosInstance.value.post('/store/stock/trust_purchase/', payload).then(_ => {
                    updateColaboratorBalance(selectedColaborator.value);
                    Swal.fire({
                        title: '¡Confirmación de compra!',
                        text: `Compra exitosa`,
                        icon: 'success',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    });
                    loadBtn.value = false;
                    onBuy.value = false;
                }).catch((error) => {
                    let errors = error.response.data;
                    let message = "";
                    
                    // Validación de errores según el campo
                    if (Object.keys(errors).indexOf("user") != -1) {
                        message += `\nUser: ${errors.user}`;
                    }

                    if (Object.keys(errors).indexOf("stock") != -1) {
                        message += `\nStock: ${errors.stock}`;
                    }

                    if (Object.keys(errors).indexOf("quantity") != -1) {
                        message += `\nQuantity: ${errors.quantity}`;
                    }

                    if (Object.keys(errors).indexOf("stock_quantity") != -1) {
                        // @note error que muestra el producto y la cantidad del producto
                        // cuando no existe el producto o la cantidad supera el stock
                        let stock_quantity = errors.stock_quantity;
                        let stock = stock_quantity.stock;
                        let quantity = stock_quantity.quantity;
                        let tmpMessage = "";
                        stock.forEach((item, index) => {
                            let quantityPerItem = quantity[index];
                            tmpMessage += `Item: ${item}, Quantity: ${quantityPerItem}`;
                        });
                        
                        message += `\nStockQuantity: ${tmpMessage}`;
                    }

                    Swal.fire({
                        title: 'Confirmación de compra',
                        text: message,
                        icon: 'warning',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    });
                    loadBtn.value = false;
                    onBuy.value = false;
                });
            };
            
            const reBuy = () => {
                cart.value = [];
                dialog.value = false;
                onBuy.value = true;
            };

            // Metodos para escoger comidas (Seccion Home, Equipo, Resturante)
            const selectScheduleDay = (colaborator) => {
                // Buscar la sala pero solo para el día actual
                let datetime = new Date();

                function toDate(scheduleDay, datetime) {
                    let [year, month, day] = scheduleDay.split("-");
                    let [monthNow, dayNow, yearNow] = datetime.toLocaleDateString("en-US").split("/");

                    return (parseInt(year) == parseInt(yearNow) && parseInt(month) == parseInt(monthNow) && parseInt(day) == parseInt(dayNow));
                }

                if (colaborator.schedule.monday != null && toDate(colaborator.schedule.monday.day, datetime)) {
                    return colaborator.schedule.monday;
                } else if (colaborator.schedule.tuesday != null && toDate(colaborator.schedule.tuesday.day, datetime)) {
                    return colaborator.schedule.tuesday;
                } else if (colaborator.schedule.wednesday != null && toDate(colaborator.schedule.wednesday.day, datetime)) {
                    return colaborator.schedule.wednesday;
                } else if (colaborator.schedule.thursday != null && toDate(colaborator.schedule.thursday.day, datetime)) {
                    return colaborator.schedule.thursday;
                } else if (colaborator.schedule.friday != null && toDate(colaborator.schedule.friday.day, datetime)) {
                    return colaborator.schedule.friday;
                } else if (colaborator.schedule.saturday != null && toDate(colaborator.schedule.saturday.day, datetime)) {
                    return colaborator.schedule.saturday;
                } else if (colaborator.schedule.sunday != null && toDate(colaborator.schedule.sunday.day, datetime)) {
                    return colaborator.schedule.sunday;
                } else {
                    // Fue necesario hacerlo así para que todos tengan una copia y la puedan editar independientemente
                    return { ...globalScheduleDayMockObj };
                }
            };
            const foodUpdate = (colaborator, footType, vegan) => {
                let scheduleSelected = colaborator.today;

                // Solo enviar mensaje a socket si el objeto no es un mock
                if (Object.keys(scheduleSelected).indexOf("mock") == -1) {
                    // @note Todas las comidas ahora se pueden pedir a cualquier hora desde un perfil de admin

                    // Personalizar mensaje de confirmación
                    let swalConfirmText = `¿Desea marcar/desmarcar la comida para <b>${colaborator.user.first_name}<b\>?`;
                    if (userId.value == colaborator.user.id) {
                        swalConfirmText = `¿Desea marcar/desmarcar su comida?`;
                    }
                    Swal.fire({
                        title: '¡Confirmación de comida!',
                        html: swalConfirmText,
                        icon: 'warning',
                        showCancelButton: true,
                        confirmButtonColor: '#4caf50',
                        cancelButtonColor: '#999999',
                        confirmButtonText: '¡Sí!',
                        cancelButtonText: 'No, aún no',
                    }).then((result) => {
                        if (result.isConfirmed) {
                                
                            // Validar si el desayuno es vegano o no
                            if (vegan) {
                                if (footType === 'breakfast') {
                                    scheduleSelected.breakfast_vegan = !scheduleSelected.breakfast_vegan;
                                } else if (footType === 'lunch') {
                                    scheduleSelected.lunch_vegan = !scheduleSelected.lunch_vegan;
                                } else { // dinner
                                    scheduleSelected.dinner_vegan = !scheduleSelected.dinner_vegan;
                                }
                            } else {
                                if (footType === 'breakfast') {
                                    scheduleSelected.breakfast = !scheduleSelected.breakfast;
                                } else if (footType === 'lunch') {
                                    scheduleSelected.lunch = !scheduleSelected.lunch;
                                } else { // dinner
                                    scheduleSelected.dinner = !scheduleSelected.dinner;
                                }
                            }
                            restaurantSocket.send(JSON.stringify(scheduleSelected));
                        }
                    });
                } else {
                    Swal.fire({
                        title: '¡Com\' como é posible e egte suceso!',
                        text: 'Le va a tocar comer en la esquina ja, ja, ja ... Mentira, tal vez solo necesite un horario por defecto asociado a su usuario',
                        icon: 'warning',
                        confirmButtonText: 'Ok, iré por ayuda',
                        confirmButtonColor: '#4caf50',
                    });
                }
            };
            
            const setBreakfast = (colaborator, vegan) => {
                foodUpdate(colaborator, 'breakfast', vegan);
            };
            
            const setLunch = (colaborator, vegan) => {
                foodUpdate(colaborator, 'lunch', vegan);
            };
            
            const setDinner = (colaborator, vegan) => {
                foodUpdate(colaborator, 'dinner', vegan);
            };

            const confirmFood = (item, foodType) => {
                const colaboratorName = item.user.first_name;
                const foodLabels = {
                    breakfast: 'Desayuno',
                    breakfast_vegan: 'Desayuno Vegetariano',
                    lunch: 'Almuerzo',
                    lunch_vegan: 'Almuerzo Vegetariano',
                    dinner: 'Cena',
                    dinner_vegan: 'Cena Vegetariana',
                };
                Swal.fire({
                    title: 'Confirmar comida',
                    html: `¿Confirmar <b>${foodLabels[foodType]}</b> para <b>${colaboratorName}</b>?<br><small>Una vez confirmada, no podrá ser transferida ni dejada vacante.</small>`,
                    icon: 'question',
                    showCancelButton: true,
                    confirmButtonColor: '#FF9800',
                    cancelButtonColor: '#999999',
                    confirmButtonText: 'Confirmar',
                    cancelButtonText: 'Cancelar',
                }).then((result) => {
                    if (result.isConfirmed) {
                        axiosInstance.value.post('/api/restaurant/food_transfer/confirm/', {
                            colaborator_id: item.id,
                            food_type: foodType,
                        }).then(() => {
                            item.today[`${foodType}_confirmed`] = true;
                            Swal.fire({
                                title: 'Confirmado',
                                text: `${foodLabels[foodType]} confirmado para ${colaboratorName}`,
                                icon: 'success',
                                timer: 1500,
                                showConfirmButton: false,
                            });
                        }).catch((error) => {
                            const msg = error.response?.data?.food_type?.[0]
                                || error.response?.data?.colaborator_id?.[0]
                                || error.response?.data?.detail
                                || 'Error al confirmar la comida';
                            Swal.fire({
                                title: 'Error',
                                text: msg,
                                icon: 'error',
                            });
                        });
                    }
                });
            };

            // Métodos para reportes de comida
            const getClientEmail = async () => {
                try {
                    const response = await axiosInstance.value.get('/api/restaurant/report/generate/');
                    clientEmail.value = response.data.client_email;
                } catch (error) {
                    console.error('Error al obtener el email del cliente:', error);
                    Swal.fire({
                        title: 'Error',
                        text: 'No se pudo obtener el email del cliente para Google Sheets',
                        icon: 'error'
                    });
                }
            };

            const generateFoodReport = async () => {
                if (!reportDateFrom.value || !reportDateTo.value) {
                    Swal.fire({
                        title: 'Error',
                        text: 'Por favor seleccione las fechas del reporte',
                        icon: 'warning'
                    });
                    return;
                }

                if (reportType.value === 'gsheet' && !spreadSheetUrl.value) {
                    Swal.fire({
                        title: 'Error',
                        text: 'Por favor ingrese la URL del Google Spreadsheet',
                        icon: 'warning'
                    });
                    return;
                }

                isGeneratingReport.value = true;
                try {
                    const payload = {
                        date_from: reportDateFrom.value,
                        date_to: reportDateTo.value,
                        output_type: reportType.value,
                        spread_sheet_url_shared: reportType.value === 'gsheet' ? spreadSheetUrl.value : null,
                        company: null
                    };

                    // Agregar compañía al payload solo si está seleccionada
                    if (selectedCompany.value) {
                        payload.company = selectedCompany.value;
                    }

                    const response = await axiosInstance.value.post('/api/restaurant/report/generate/', payload);
                    

                    let successMessage = 'Reporte generado exitosamente';
                    if (reportType.value === 'gsheet') {
                        successMessage += `. Puede verlo en: ${spreadSheetUrl.value}`;
                        reportResults.value = null;
                    } else {
                        // Si es JSON, mostrar los datos en la vista y ofrecer descarga
                        const jsonData = response.data.dataframe_json;
                        reportResults.value = jsonData;
                        
                    }

                    Swal.fire({
                        title: '¡Éxito!',
                        text: successMessage,
                        icon: 'success',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    });

                    // Limpiar los campos después de generar exitosamente el reporte
                    if (reportType.value === 'gsheet') {
                        spreadSheetUrl.value = '';
                    }
                } catch (error) {
                    console.error('Error al generar el reporte:', error);
                    let errorMessage = 'No se pudo generar el reporte. ';
                    
                    if (error.response?.data?.spread_sheet_url_shared) {
                        errorMessage += 'La URL del Google Spreadsheet es necesaria.';
                    } else if (error.response?.data?.detail) {
                        errorMessage += error.response.data.detail;
                    }
                    
                    Swal.fire({
                        title: 'Error',
                        text: errorMessage,
                        icon: 'error'
                    });
                } finally {
                    isGeneratingReport.value = false;
                }
            };

            // Metodos para enviar mensaje de comidas listas
            const foodCaller = (foodType) => {
                // Traducir el tipo de comida y pasarlo a mayusculas
                let foodTypeTranslated = '¿La Comida está lista?';
                if (foodType === 'breakfast') {
                    foodTypeTranslated = '¿El Desayuno está listo?';
                } else if (foodType === 'lunch') {
                    foodTypeTranslated = '¿El Almuerzo está listo?';
                }

                Swal.fire({
                    title: foodTypeTranslated,
                    text: `Se va a enviar un mensaje por Discord a todo el equipo`,
                    icon: 'warning',
                    showCancelButton: true,
                    confirmButtonColor: '#4caf50',
                    cancelButtonColor: '#999999',
                    confirmButtonText: '¡Sí, obvio!',
                    cancelButtonText: 'No, aún no',
                }).then((desicionObj) => {
                    if (desicionObj.isConfirmed) {
                        let payload = {
                            "food_type": foodType
                        };
                        axiosInstance.value.post('/api/restaurant/food_caller/', payload).then(response => {
                            if (response.status == 201) {
                                Swal.fire({
                                    title: 'Información',
                                    text: "Mensaje enviado a Discord",
                                    icon: 'success',
                                    confirmButtonText: 'Ok',
                                    confirmButtonColor: '#4caf50',
                                });
                            }
                        });
                    }
                });
            };
            
            const getAccumulatedValues = () => {
                let dateTime = new Date();
                let dateISO = dateTime.toISOString();
                let date = dateISO.split('T')[0];

                axiosInstance.value.get(`/api/restaurant/accumulated_food_account/?date=${date}`).then(response => {
                    if (response.status == 200) {
                        accumulatedValues.value[0].total = response.data.total_b;
                        accumulatedValues.value[0].totalVegan = response.data.total_bv;
                        accumulatedValues.value[1].total = response.data.total_l;
                        accumulatedValues.value[1].totalVegan = response.data.total_lv;
                        accumulatedValues.value[2].total = response.data.total_d;
                        accumulatedValues.value[2].totalVegan = response.data.total_dv;
                    }
                });

                return accumulatedValues.value;
            };
            
            const fetchColaboratorBalance = async (colaboratorId) => {
                try {
                    const response = await axiosInstance.value.get(`/api/admin_store/colaborator/${colaboratorId}/balance/`);
                    return response.data.value;
                } catch (error) {
                    console.error("Error al consultar el balance del colaborador", error);
                    return 0;
                }
            };

            const updateColaboratorBalance = async (colaboratorObj) => {
                const balance = await fetchColaboratorBalance(colaboratorObj.id);
                
                // Actualizar el balance en el objeto del colaborador en la lista
                const index = colaborators.value.findIndex(c => c.id === colaboratorObj.id);
                if (index !== -1) {
                    colaborators.value[index].balance = balance;
                }

                // Si es el colaborador seleccionado, actualizar también su balance
                if (selectedColaborator.value?.id === colaboratorObj.id) {
                    selectedColaborator.value.balance = balance;
                }
            };

            const copyToClipboard = async (text) => {
                try {
                    await navigator.clipboard.writeText(text);
                    Swal.fire({
                        title: '¡Copiado!',
                        text: 'Dirección copiada al portapapeles',
                        icon: 'success',
                        timer: 1500,
                        showConfirmButton: false
                    });
                } catch (err) {
                    console.error('Error al copiar al portapapeles:', err);
                }
            };

            const downloadAsCSV = () => {
                if (!reportResults.value || reportResults.value.length === 0) return;
                
                // Define las columnas del CSV
                const headers = [
                    'Nombre Completo',
                    'Tipo Documento',
                    'Número Documento',
                    'Desayunos',
                    'Almuerzos',
                    'Cenas',
                    'Empresa'
                ];
                
                // Crear las filas de datos
                const rows = reportResults.value.map(item => [
                    item.full_name,
                    item.document_type.toUpperCase(),
                    item.document_number,
                    item.total_breakfast,
                    item.total_lunch,
                    item.total_dinner,
                    item.company_name
                ]);
                
                // Combinar headers y filas
                const csvContent = [
                    headers.join(','),
                    ...rows.map(row => row.join(','))
                ].join('\n');
                
                // Crear el blob y descargar
                const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
                const link = document.createElement('a');
                if (link.download !== undefined) {
                    const url = URL.createObjectURL(blob);
                    link.setAttribute('href', url);
                    link.setAttribute('download', `reporte_comidas_${reportDateFrom.value}_${reportDateTo.value}.csv`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }
            };

            const shouldShowWalletDialog = (publicKey) => {
                return !publicKey || publicKey.length !== 42;
            };

            const openWalletDialog = (colaborator) => {
                // Solo mostrar el diálogo si el public_key está vacío o no tiene la longitud correcta
                if (!shouldShowWalletDialog(colaborator.public_key)) {
                    Swal.fire({
                        title: 'Billetera ya asignada',
                        text: 'Este colaborador ya tiene una billetera válida asignada',
                        icon: 'info',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#4caf50'
                    });
                    return;
                }
                
                walletDialog.show = true;
                walletDialog.colaborator = colaborator;
                walletDialog.publicKey = colaborator.public_key || '';
                walletDialog.error = '';
            };

            const closeWalletDialog = () => {
                walletDialog.show = false;
                walletDialog.colaborator = null;
                walletDialog.publicKey = '';
                walletDialog.error = '';
                isAssigningWallet.value = false;
            };

            const confirmAssignWallet = async () => {
                if (!walletDialog.publicKey) {
                    walletDialog.error = 'La dirección de billetera es requerida';
                    return;
                }

                if (walletDialog.publicKey.length !== 42) {
                    walletDialog.error = 'La dirección de billetera debe tener exactamente 42 caracteres';
                    return;
                }

                try {
                    isAssigningWallet.value = true;
                    walletDialog.error = '';
                    
                    await axiosInstance.value.post(
                        `/api/admin_store/colaborator/${walletDialog.colaborator.id}/set_public_key/`,
                        { public_key: walletDialog.publicKey }
                    );

                    // Actualizar el colaborador en la lista
                    const index = colaborators.value.findIndex(c => c.id === walletDialog.colaborator.id);
                    if (index !== -1) {
                        colaborators.value[index].public_key = walletDialog.publicKey;
                    }

                    Swal.fire({
                        title: '¡Billetera asignada!',
                        text: 'Se ha asignado la billetera al colaborador exitosamente',
                        icon: 'success',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#4caf50'
                    });

                    closeWalletDialog();

                } catch (error) {
                    console.error('Error al asignar billetera:', error);
                    walletDialog.error = 'No se pudo asignar la billetera. Por favor, verifique la dirección e intente nuevamente.';
                } finally {
                    isAssigningWallet.value = false;
                }
            };


            // Computed Properties defined inside setup
            const filteredReportResults = computed(() => {
                if (!reportResults.value) return [];
                if (!searchReport.value) return reportResults.value;
                
                const searchTerm = searchReport.value;
                const searchTermLower = searchTerm.toLowerCase();
                
                return reportResults.value.filter(item => {
                    // Búsqueda por nombre (case insensitive)
                    const fullName = item.full_name.toLowerCase();
                    if (fullName.includes(searchTermLower)) return true;
                    
                    // Búsqueda exacta por número de documento
                    const documentNumber = item.document_number.toString();
                    if (documentNumber.includes(searchTerm)) return true;
                    
                    // Búsqueda por documento completo (tipo: número)
                    const documentType = item.document_type.toLowerCase();
                    const fullDocument = `${documentType}: ${documentNumber}`.toLowerCase();
                    if (fullDocument.includes(searchTermLower)) return true;
                    
                    return false;
                });
            });

            const cartFiltered = computed(() => {
                let filteredCart = [];
                cart.value.forEach(item => {
                    if (!filteredCart.find(e => e.id == item.id)) {
                        filteredCart.push(item);
                    }
                });
                return filteredCart;
            });

            const total = computed(() => {
                let totalSum = 0;
                cart.value.forEach(e => {
                    totalSum += e.value;
                });
                return totalSum;
            });
            
            const cpFilteredColaborators = computed(() => {
                let colaboratorsFiltered = colaborators.value;

                // Filtrar por Area
                if (selectedArea.value != globalAreaMockObj.id) {
                    colaboratorsFiltered = colaboratorsFiltered.filter(colaborator => {
                        // Validar que el Area este dentro de las areas del colaborador
                        let validation = colaborator.position.filter(position => {
                            return position.area_fk == selectedArea.value;
                        });

                        return validation.length > 0;
                    });
                }

                // Filtrar por Sala
                if (selectedScheduleRoom.value != globalScheduleRoomMockObj.id) {
                    colaboratorsFiltered = colaboratorsFiltered.filter(e => {
                        return e.today.room.id == selectedScheduleRoom.value;
                    });
                }

                return colaboratorsFiltered;
            });
            
            // Watchers
            const watchColaborator = watch(selectedColaborator, (newColaborator) => {
                if (newColaborator) {
                    updateColaboratorBalance(newColaborator);
                }
            });


            // Watch para el cambio en la búsqueda del equipo
            watch(teamSearch, (newValue) => {
                if (!isLoading.value && sidebarItems.value[selectedSideItem.value].title === "Equipo") {
                    restaurantPage.value = 1; // Reset a la primera página
                    requestColaboratorList({ 
                        page: 1, 
                        itemsPerPage: restaurantTablePerPage.value 
                    });
                }
            });

            // Watch para capturar cambio de selectedArea
            watch(selectedArea, (newArea) => {
                if (!isLoading.value) {
                    restaurantPage.value = 1; // Reset a la primera página
                    requestColaboratorList({ 
                        page: 1, 
                        itemsPerPage: restaurantTablePerPage.value 
                    });
                }
            });

            // Watch para capturar cambio de selectedScheduleRoom
            watch(selectedScheduleRoom, (newRoom) => {
                if (!isLoading.value) {
                    restaurantPage.value = 1; // Reset a la primera página
                    requestColaboratorList({ 
                        page: 1, 
                        itemsPerPage: restaurantTablePerPage.value 
                    });
                }
            });

            // Filters - Create a global filter function
            const currencyFilter = (val) => {
                return numeral(val / 100).format('0,0.00');
            };

            // Return all reactive properties and methods to be used in the template
            return {
                // State
                isLoading,
                isAssigningWallet,
                axiosInstance,
                drawer,
                sidebarItems,
                selectedSideItem,
                headerDate,
                headerSocketOpen,
                colaborators,
                areas,
                scheduleRooms,
                stock,
                teamTextField,
                teamSearch,
                selectedArea,
                selectedScheduleRoom,
                selectedColaborator,
                selectedColaboratorStaff,
                cart,
                dialog,
                onBuy,
                loadBtn,
                userId,
                userGroups,
                doorList,
                doorListDialog,
                doorSelected,
                restaurantTableHeaders,
                notificationSongOff,
                notificationSongOn,
                nofitifacionSongWaiting,
                accumulatedValues,
                restaurantTableTextField,
                restaurantTableSearch,
                restaurantPage,
                restaurantTablePerPage,
                restaurantTableLoading,
                restaurantTableTotalItems,
                // Variables para reportes
                reportDateFrom,
                reportDateTo,
                reportType,
                reportTypes,
                selectedCompany,
                companies,
                searchReport,
                filteredReportResults,
                spreadSheetUrl,
                clientEmail,
                isGeneratingReport,
                reportResults,
                // Methods
                logout,
                restaurantSocketStartConnection,
                restaurantOnMessage,
                restaurantOnOpen,
                restaurantOnClose,
                restaurantShowMessageOnClose,
                requestColaboratorList,
                selectColaborator,
                enableSideBarItem,
                mtSelectedSideItemSuperUser,
                openDoor,
                doors,
                addToCart,
                removeFromCart,
                inCart,
                openDialog,
                buy,
                reBuy,
                selectScheduleDay,
                foodUpdate,
                setBreakfast,
                setLunch,
                setDinner,
                foodCaller,
                confirmFood,
                getAccumulatedValues,
                updateColaboratorBalance,
                copyToClipboard,
                downloadAsCSV,
                openWalletDialog,
                closeWalletDialog,
                confirmAssignWallet,
                shouldShowWalletDialog,
                walletDialog,
                // Métodos para reportes
                getClientEmail,
                generateFoodReport,
                
                // Computed
                cartFiltered,
                total,
                cpFilteredColaborators,
                
                // Filters
                currency: (val) => numeral(val / 100).format('0,0.00')
            };
        }
    });

    // Mount the Vue app
    app.use(vuetify).mount('#app');
});