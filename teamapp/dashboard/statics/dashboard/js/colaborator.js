// middleware
redirectIfAdminOrColaborator();

// Después de que la página se haya cargado completamente, oculta el preloader
window.addEventListener('load', () => {

    // Oculta el preloader
    document.getElementById('preloader').style.display = 'none';

    // Muestra el contenido de Vue
    document.getElementById('index').style.display = 'block';
    
    new Vue({
        el: '#app',
        delimiters: ['[[', ']]'],
        vuetify: new Vuetify(),
        props: {
            source: String,
        },
        data() {
            return {
                axiosInstance: null,
                drawer: null,
                sidebarItems: [
                    {
                        id: 0,
                        name: "Home",
                        icon: "mdi-home",
                        enabled: true
                    },
                    {
                        id: 1,
                        name: "Equipo",
                        icon: "mdi-account-group",
                        enabled: true
                    },
                    {
                        id: 2,
                        name: "Tiendita",
                        icon: "mdi-cart",
                        enabled: true
                    },
                    {
                        id: 3,
                        name: "Restaurante",
                        icon: "mdi-silverware",
                        enabled: true
                    },

                ],
                selectedSideItem: 0,
                headerDate: (new Date()).toLocaleDateString(
                    "es-CO",
                    {
                        weekday: "long",
                        year: "numeric",
                        month: "long",
                        day: "numeric",
                    }
                ),
                headerSocketOpen: false,
                colaborators: [],
                requestedFullCollaboratorList: false,
                areas: [
                    globalAreaMockObj
                ],
                scheduleRooms: [
                    globalScheduleRoomMockObj
                ],
                stock: [],
                selectedArea: globalAreaMockObj.id,
                selectedScheduleRoom: globalScheduleRoomMockObj.id,
                selectedColaborator: null,
                selectedColaboratorStaff: null,
                cart: [],
                dialog: false,
                onBuy: true,
                loadBtn: false,
                userId: null,
                userGroups: [],

                // Sección de puerta
                doorList: [],
                doorListDialog: false,
                doorSelected: null,

                // Sección de restaurante
                restaurantTableHeaders: [
                    {
                        text: 'Nombre',
                        align: 'start',
                        sortable: false,
                        value: 'user.first_name',
                    },
                    {
                        text: 'Desayuno',
                        value: 'today.breakfast'
                    },
                    {
                        text: 'Desayuno Vegetariano',
                        value: 'today.breakfast_vegan'
                    },
                    {
                        text: 'Almuerzo',
                        value: 'today.lunch'
                    },
                    {
                        text: 'Almuerzo Vegetariano',
                        value: 'today.lunch_vegan'
                    },
                    {
                        text: 'Cena',
                        value: 'today.dinner'
                    },
                    {
                        text: 'Cena Vegetariana',
                        value: 'today.dinner_vegan'
                    },
                ],
                notificationSongOff: new Audio("/static_main/dashboard/sound/foodOff-LongPop.wav"),
                notificationSongOn: new Audio("/static_main/dashboard/sound/foodOn-mysteryAlert.wav"),
                nofitifacionSongWaiting: true,
                accumulatedValues: [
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
                ],
                colaboratorBalance: 0,
            }
        },
        created() {
            this.axiosInstance = axios.create({
                headers: {
                    'Authorization': 'Bearer ' + localStorage.getItem('access_token'),
                    'Content-Type': 'application/json',
                },
            });

            // Obtener el id del usuario
            // Decode token
            let decodedToken = JSON.parse(atob(localStorage.getItem('access_token').split('.')[1]));
            this.userId = decodedToken.user_id;
            this.userGroups = decodedToken.groups;
            
            // Seleccionar item de barra lateral
            this.mtSelectedSideItemSuperUser()

            // Consultar lista de puertas
            this.doors()

            // Consultar datos
            this.axiosInstance.get('/dashboard/area/').then(response => {
                if (response.data.length > 0) {
                    this.areas.push(...response.data)
                }
            })

            this.axiosInstance.get('/dashboard/schedule/rooms/').then(response => {
                if (response.data.length > 0) {
                    this.scheduleRooms.push(...response.data)
                }
            })

            this.requestColaboratorList();

            this.axiosInstance.get('/store/stock/').then(response => {
                this.stock = response.data
            })

            // Socket conexion
            this.restaurantSocketStartConnection();
            
        },
        methods: {
            // authentication
            logout() {
                localStorage.removeItem('access_token');
                localStorage.removeItem('refresh_token');
                location.href = "/"
            },

            // socket connection
            restaurantSocketStartConnection() {
                // Socket conexion
                let proto = (window.location.protocol == 'http:') ? 'ws://' : 'wss://';
                let authParams = `?token=${localStorage.getItem('access_token')}`
                this.restaurantSocket = new WebSocket(proto + window.location.host + '/ws/restaurant/' + authParams);
                this.restaurantOnOpen();
                this.restaurantOnClose();
                this.restaurantOnMessage();
            },
            restaurantOnMessage() {
                this.restaurantSocket.onmessage = (e) => {
                    let data = JSON.parse(e.data);
                    if (!data.initial) { // Si es un mensaje despues de la primera conexión
                        let scheduleDayObj = data.data
                        let scheduleDayError = data.errors

                        if (Object.keys(scheduleDayObj).length > 0) { // No hay errores
                            let breakfastChanged = false;
                            let breakfastVeganChanged = false;
                            let lunchChanged = false;
                            let lunchVeganChanged = false;
                            let dinnerChanged = false;
                            let dinnerVeganChanged = false;

                            this.colaborators.forEach(e => {
                                if (e.today.id == scheduleDayObj.id) {
                                    // Validar si alguna de las opciones cambió de true a false o viceversa
                                    // Si alguna variable queda en -1 entonces cambió de false a true (songOn)
                                    // Si alguna variable queda en 1 entonces cambió de true a false (songOff)
                                    breakfastChanged = e.today.breakfast - scheduleDayObj.breakfast
                                    breakfastVeganChanged = e.today.breakfast - scheduleDayObj.breakfast_vegan
                                    lunchChanged = e.today.lunch - scheduleDayObj.lunch
                                    lunchVeganChanged = e.today.lunch - scheduleDayObj.lunch_vegan
                                    dinnerChanged = e.today.dinner - scheduleDayObj.dinner
                                    dinnerVeganChanged = e.today.dinner - scheduleDayObj.dinner_vegan

                                    e.today.breakfast = scheduleDayObj.breakfast
                                    e.today.breakfast_vegan = scheduleDayObj.breakfast_vegan
                                    e.today.lunch = scheduleDayObj.lunch
                                    e.today.lunch_vegan = scheduleDayObj.lunch_vegan
                                    e.today.dinner = scheduleDayObj.dinner
                                    e.today.dinner_vegan = scheduleDayObj.dinner_vegan
                                }
                            })

                            if (this.nofitifacionSongWaiting) {
                                let songOff = [
                                    breakfastChanged,
                                    breakfastVeganChanged,
                                    lunchChanged,
                                    lunchVeganChanged,
                                    dinnerChanged,
                                    dinnerVeganChanged,
                                ].indexOf(-1) == -1
                                if (songOff) {
                                    this.notificationSongOff.play();
                                } else {
                                    this.notificationSongOn.play();
                                }
                            }
                            
                            // Actualizar acumulados de las comidas pedidas
                            this.getAccumulatedValues()

                        } else {
                            // TODO: Mostrar una alerta mas bonita
                            alert(scheduleDayError)
                        }
                    }
                }
            },
            restaurantOnOpen() {
                this.restaurantSocket.onopen = (e) => {
                    this.headerSocketOpen = true;
                }
            },
            restaurantOnClose() {
                this.restaurantSocket.onclose = async (e) => {
                    this.headerSocketOpen = false;
                    this.requestedFullCollaboratorList = false;
                    await this.restaurantShowMessageOnClose();
                }
            },

            async restaurantShowMessageOnClose() {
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
                })
                // Si se acepta la reconexión se hace una nueva llamada al socket y a todas las funciones relacionadas
                if (accept) {
                    this.requestColaboratorList();
                    this.restaurantSocketStartConnection();
                }
            },

            // Get Colaborator List
            requestColaboratorList(fullList = false) {
                if (this.userGroups.indexOf('admin') != -1 || fullList === true) {
                    
                    // Si no se ha pedido la lista se permite pedir otra vez
                    if (!this.requestedFullCollaboratorList) {
                        this.axiosInstance.get('/api/colaborator/').then(response => {
                            // Agregar el scheduleDay de hoy
                            this.colaborators = response.data.map(e => {
                                // Marcar variable de todos los colaboradores como pedida
                                this.requestedFullCollaboratorList = true
        
                                return {
                                    ...e,
                                    today: this.selectScheduleDay(e)
                                }
                            })
                
                            this.mtSelectedSideItemColaborator()
                        })
                    }
                } else {
                    this.axiosInstance.get('/api/colaborator/?from=me').then(response => {
                        // Agregar el scheduleDay de hoy
                        this.colaborators = response.data.map(e => {
                            // Reiniciar variable de todos los colaboradores porque se sobre escribe con solo un colaborador
                            this.requestedFullCollaboratorList = false
                            return {
                                ...e,
                                today: this.selectScheduleDay(e)
                            }
                        })
            
                        this.mtSelectedSideItemColaborator()
                    })
                }
            },

            // Seccion (Home, Equipo)
            selectColaborator(colaborator) {
                if (this.userGroups.indexOf('admin') != -1) {
                    this.selectedColaborator = colaborator
                    this.selectedSideItem = 2 // 2 = Tiendita
                    this.enableSideBarItemStore()
                    // TODO: Poner la foto del usuario seleccionado en en la sidebarItem de Tiendita
                } else {
                    this.selectedSideItem = 2 // 2 = Tiendita
                    this.enableSideBarItemStore()
                }
            },

            // Seccion de manejo de barra lateral
            disableSideBarItemHome() {
                this.sidebarItems[0].enabled = false
            },
            enableSideBarItemHome() {
                this.sidebarItems[0].enabled = true
            },
            disableSideBarItemStore() {
                this.sidebarItems[2].enabled = false
            },
            enableSideBarItemStore() {
                this.sidebarItems[2].enabled = true
            },
            disableSideBarItemRestaurant() {
                this.sidebarItems[3].enabled = false
            },
            enableSideBarItemRestaurant() {
                this.sidebarItems[3].enabled = true
            },
            mtSelectedSideItemSuperUser() {
                if (this.userGroups.indexOf('admin') != -1) {
                    // Por defecto se desactiva el item Home y Tientida.
                    // La ultima hasta que un superusuario haya seleccionado a un colaborador
                    this.disableSideBarItemHome()
                    this.disableSideBarItemStore()
                    // También cambia el item seleccionado en la barra de menu izq.
                    // 3 es el indice de la lista 'this.sidebarItems' que representa al Restaurante
                    this.selectedSideItem = 3

                    // Solo si es superusuario puede ver el numero acumulado de comidas
                    this.getAccumulatedValues()
                } else {
                    this.disableSideBarItemRestaurant()
                }
            },
            mtSelectedSideItemColaborator() {
                if (this.userGroups.indexOf('admin') == -1) {
                    // Seleccionar el objeto del Colaborador
                    let colaborator = this.colaborators.find(e => e.user.id == this.userId)
                    this.selectedColaborator = colaborator
                    this.selectedColaboratorStaff = colaborator
                }
            },

            // Seccion Puerta
            openDoor(door_id) {
                this.axiosInstance.get(`/api/colaborator/open_door/?door_id=${door_id}`).then(response => {
                    if (response.status == 200) {
                        Swal.fire({
                            title: 'Información de Don Victor',
                            text: "Puerta abierta por 1.5 seg",
                            icon: 'success',
                            confirmButtonText: 'Ok',
                            confirmButtonColor: '#000000',
                        })
                    }
                })
            },
            doors() {
                this.axiosInstance.get('/api/colaborator/doors/').then(response => {
                    if (response.status == 200) {
                        this.doorList = response.data
                    } else {
                        this.doorList = globalDoorMockObj
                    }
                }).catch((error) => {
                    console.log("Error al consultar las puertas");
                    this.doorList = globalDoorMockObj
                })
            },

            // Seccion Tiendita
            addToCart(productId) {
                let product = this.stock.find(e => e.id == productId)
                if (this.inCart(productId) < product.quantity) {
                    this.cart.push(product)
                }
            },
            removeFromCart(productId) {
                let product = this.stock.find(e => e.id == productId)
                if (product) {
                    let index = this.cart.indexOf(productId)
                    this.cart.splice(index, 1)
                }
            },
            inCart(productId) {
                if (this.cart.length > 0) {
                    let items = this.cart.filter(e => e.id == productId)
                    return items.length
                } else {
                    return 0
                }
            },
            openDialog(){
                let inCart = this.cartFiltered
                // Validación de items seleccionados
                if (inCart.length > 0) {
                    this.dialog = true
                } else {
                    Swal.fire({
                        title: 'Información de doña rosita',
                        text: "No gaste su dinero sin seleccionar un producto",
                        icon: 'warning',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    })
                    this.dialog = false
                }
            },
            buy() {
                let stock = []
                let quantity = []
                this.cartFiltered.forEach(item => {
                    stock.push(item.id)
                    quantity.push(this.inCart(item.id))
                })
                let payload = {
                    "user": this.selectedColaborator.user.id,
                    "stock": stock,
                    "quantity": quantity
                }
                this.loadBtn = true
                this.axiosInstance.post('/store/stock/trust_purchase/', payload).then(_ => {
                    this.updateColaboratorBalance(this.selectedColaborator)
                    Swal.fire({
                        title: '¡Confirmación de compra!',
                        text: `Compra exitosa`,
                        icon: 'success',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    })
                    this.loadBtn = false
                    this.onBuy = false
                }).catch((error) => {
                    let errors = error.response.data;
                    let message = "";
                    
                    // Validación de errores según el campo
                    if (Object.keys(errors).indexOf("user") != -1) {
                        message += `\nUser: ${errors.user}`
                    }

                    if (Object.keys(errors).indexOf("stock") != -1) {
                        message += `\nStock: ${errors.stock}`
                    }

                    if (Object.keys(errors).indexOf("quantity") != -1) {
                        message += `\nQuantity: ${errors.quantity}`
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
                        })
                        
                        message += `\nStockQuantity: ${tmpMessage}`
                    }


                    Swal.fire({
                        title: 'Confirmación de compra',
                        text: message,
                        icon: 'warning',
                        confirmButtonText: 'Ok',
                        confirmButtonColor: '#000000',
                    })
                    this.loadBtn = false
                    this.onBuy = false
                })
            },
            reBuy() {
                this.cart = []
                this.dialog = false
                this.onBuy = true
            },

            // Metodos para escoger comidas (Seccion Home, Equipo, Resturante)
            selectScheduleDay(colaborator) {
                // Buscar la sala pero solo para el día actual
                let datetime = new Date()

                function toDate(scheduleDay, datetime) {
                    let [year, month, day] = scheduleDay.split("-")
                    let [monthNow, dayNow, yearNow] = datetime.toLocaleDateString("en-US").split("/")

                    return (parseInt(year) == parseInt(yearNow) && parseInt(month) == parseInt(monthNow) && parseInt(day) == parseInt(dayNow))
                }

                if (colaborator.schedule.monday != null && toDate(colaborator.schedule.monday.day, datetime)) {
                    return colaborator.schedule.monday
                } else if (colaborator.schedule.tuesday != null && toDate(colaborator.schedule.tuesday.day, datetime)) {
                    return colaborator.schedule.tuesday
                } else if (colaborator.schedule.wednesday != null && toDate(colaborator.schedule.wednesday.day, datetime)) {
                    return colaborator.schedule.wednesday
                } else if (colaborator.schedule.thursday != null && toDate(colaborator.schedule.thursday.day, datetime)) {
                    return colaborator.schedule.thursday
                } else if (colaborator.schedule.friday != null && toDate(colaborator.schedule.friday.day, datetime)) {
                    return colaborator.schedule.friday
                } else if (colaborator.schedule.saturday != null && toDate(colaborator.schedule.saturday.day, datetime)) {
                    return colaborator.schedule.saturday
                } else if (colaborator.schedule.sunday != null && toDate(colaborator.schedule.sunday.day, datetime)) {
                    return colaborator.schedule.sunday
                } else {
                    // Fue necesario hacerlo así para que todos tengan una copia y la puedan editar independientemente
                    return { ...globalScheduleDayMockObj }
                }

            },
            $_food_update: function (colaborator, footType, vegan) {
                if (this.userGroups.indexOf('admin') != -1 || this.userId == colaborator.user.id) {
                    let scheduleSelected = colaborator.today

                    // Solo enviar mensaje a socket si el objeto no es un mock
                    if (Object.keys(scheduleSelected).indexOf("mock") == -1) {
                        // Validar que la hora para marcar el desyuno sea menor o igual al limite propuesto
                        let datetimeNow = new Date();
                        let dateLimit = null;
                        if (footType === 'breakfast') {
                            dateLimit = new Date(`${scheduleSelected.day}T${this.accumulatedValues[0].dateLimit}`);
                        } else if (footType === 'lunch') {
                            dateLimit = new Date(`${scheduleSelected.day}T${this.accumulatedValues[1].dateLimit}`);
                        } else { // dinner
                            dateLimit = new Date(`${scheduleSelected.day}T${this.accumulatedValues[2].dateLimit}`);
                        }

                        // @note Todas las comidas ahora se pueden pedir a cualquier hora desde un perfil de admin
                        if (this.userGroups.indexOf('admin') != -1 || datetimeNow <= dateLimit) {
                            // Personalizar mensaje de confirmación
                            let swalConfirmText = `¿Desea marcar/desmarcar la comida para <b>${colaborator.user.first_name}<b\>?`
                            if (this.userId == colaborator.user.id) {
                                swalConfirmText = `¿Desea marcar/desmarcar su comida?`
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
                                            scheduleSelected.breakfast_vegan = !scheduleSelected.breakfast_vegan
                                        } else if (footType === 'lunch') {
                                            scheduleSelected.lunch_vegan = !scheduleSelected.lunch_vegan
                                        } else { // dinner
                                            scheduleSelected.dinner_vegan = !scheduleSelected.dinner_vegan
                                        }
                                    } else {
                                        if (footType === 'breakfast') {
                                            scheduleSelected.breakfast = !scheduleSelected.breakfast
                                        } else if (footType === 'lunch') {
                                            scheduleSelected.lunch = !scheduleSelected.lunch
                                        } else { // dinner
                                            scheduleSelected.dinner = !scheduleSelected.dinner
                                        }
                                    }
                                    this.restaurantSocket.send(JSON.stringify(scheduleSelected))
                                }
                            })
                        } else {
                            // NOTE: Construir mensage de limite de comidas
                            let footId = footType === 'breakfast' ? 0 : footType === 'lunch' ? 1 : 2 
                            let foodName = this.accumulatedValues[footId]['name']
                            let foodLimitHour = this.accumulatedValues[footId]['limitHour']

                            Swal.fire({
                                title: '¡Ya Per!',
                                text: `Alguien está caído con Yeni ja, ja, ja (Solo se puede pedir ${foodName} hasta las ${foodLimitHour})`,
                                icon: 'warning',
                                confirmButtonText: 'Ok, acepto pelear con Yeni',
                                confirmButtonColor: '#000000',
                            })
                        }
                    } else {
                        Swal.fire({
                            title: '¡Com\' como é posible e egte suceso!',
                            text: 'Le va a tocar comer en la esquina ja, ja, ja ... Mentira, tal vez solo necesite un horario por defecto asociado a su usuario',
                            icon: 'warning',
                            confirmButtonText: 'Ok, iré por ayuda',
                            confirmButtonColor: '#4caf50',
                        })
                    }
                } else {
                    Swal.fire({
                        title: '¡Ojo con eso, manito!',
                        text: 'Solo puede marcar comidas para su usuario, excepto si tiene un perfil nivel dios XD',
                        icon: 'error',
                        confirmButtonText: 'Ok, acepto mi mortalidad',
                        confirmButtonColor: '#1976d2',
                    })
                }
            },
            setBreakfast(colaborator, vegan) {
                this.$_food_update(colaborator, 'breakfast', vegan)
            },
            setLunch(colaborator, vegan) {
                this.$_food_update(colaborator, 'lunch', vegan)
            },
            setDinner(colaborator, vegan) {
                this.$_food_update(colaborator, 'dinner', vegan)
            },

            // Metodos para enviar mensaje de comidas listas
            foodCaller(foodType) {
                // Traducir el tipo de comida y pasarlo a mayusculas
                let foodTypeTranslated = '¿La Comida está lista?'
                if (foodType === 'breakfast') {
                    foodTypeTranslated = '¿El Desayuno está listo?'
                } else if (foodType === 'lunch') {
                    foodTypeTranslated = '¿El Almuerzo está listo?'
                }

                Swal.fire({
                    title: foodTypeTranslated,
                    text: `Se va a enviar un mensaje por Dicord a todo el equipo`,
                    icon: 'warning',
                    showCancelButton: true,
                    confirmButtonColor: '#4caf50',
                    cancelButtonColor: '#999999',
                    confirmButtonText: '¡Sí, obvio!',
                    cancelButtonText: 'No, aún no',
                }).then(function (desicionObj) {

                    if (desicionObj.isConfirmed) {
                        let payload = {
                            "food_type": foodType
                        }
                        // Enviar mensaje por Discord
                        this.axiosInstance.post('/api/restaurant/food_caller/', payload).then(response => {
                            if (response.status == 201) {
                                Swal.fire({
                                    title: '¡Mensaje enviado!',
                                    text: `Se notificó a todo el equipo por Discord`,
                                    icon: 'success',
                                    confirmButtonText: 'Ok',
                                    confirmButtonColor: '#000000',
                                })
                            }
                        })
                    }
                })
            },
            getAccumulatedValues() {
                let dateTime = new Date()
                let dateISO = dateTime.toISOString()
                let date = dateISO.split('T')[0]

                this.axiosInstance.get(`/api/restaurant/accumulated_food_account/?date=${date}`).then(response => {
                    if (response.status == 200) {
                        this.accumulatedValues[0].total = response.data.total_b
                        this.accumulatedValues[0].totalVegan = response.data.total_bv
                        this.accumulatedValues[1].total = response.data.total_l
                        this.accumulatedValues[1].totalVegan = response.data.total_lv
                        this.accumulatedValues[2].total = response.data.total_d
                        this.accumulatedValues[2].totalVegan = response.data.total_dv
                    }
                })

                return this.accumulatedValues
            },
            updateColaboratorBalance(colaboratorObj) {
                const colabId = colaboratorObj.id;
                this.axiosInstance.get(`/api/colaborator/${colabId}/balance/`).then(response => {
                    this.colaboratorBalance = response.data.value
                }).catch((error) => {
                    console.error("Error al consultar el balance del colaborador", error);
                    this.colaboratorBalance = 0;
                })
            }
        },
        computed: {
            cartFiltered() {
                let cart = []
                this.cart.forEach(item => {
                    if (cart.find(e => e.id == item.id)) {

                    } else {
                        cart.push(item)
                    }
                })
                return cart
            },
            total() {
                let total = 0
                this.cart.forEach(e => {
                    total += e.value
                })
                return total
            },
            cpFilteredColaborators() {
                let colaboratorsFiltered = this.colaborators

                // Filtrar por Area
                if (this.selectedArea != globalAreaMockObj.id) {
                    colaboratorsFiltered = colaboratorsFiltered.filter(colaborator => {
                        // Validar que el Area este dentro de las areas del colaborador
                        let validation = colaborator.position.filter(position => {
                            return position.area_fk == this.areas[this.selectedArea].id
                        })

                        return validation.length > 0
                    })
                }

                // Filtrar por Sala
                if (this.selectedScheduleRoom != globalScheduleRoomMockObj.id) {
                    colaboratorsFiltered = colaboratorsFiltered.filter(e => {
                        return e.today.room.id == this.scheduleRooms[this.selectedScheduleRoom].id
                    })
                }

                return colaboratorsFiltered
            },
            cpMe() {
                if (this.userGroups.indexOf('admin') != -1) {
                    // Es necesario para el perfil de admin
                    return globalColaboratorMockObj
                } else {
                    // Es necesario para que en la precarga no salgan errores del objeto que aun no se ha consultado de la API
                    let colaborator = this.colaborators.find(e => this.userId == e.user.id)
                    return colaborator == undefined ? globalColaboratorMockObj : colaborator
                }
            },
        },
        watch: {
            selectedColaborator: function (colaboratorObj) { this.updateColaboratorBalance(colaboratorObj) },
            selectedSideItem: function (itemId) {
                // Si se selecciona el item 1 (Equipo), se pide toda las lista de colaboradores
                if (itemId === 1) {
                    this.requestColaboratorList(true)
                }
            }
        },
        filters: {
            currency(val) {
                return numeral(val / 100).format('0,0.00')
            },
        }

    });

});