var globalAreaMockObj = {
    id : 0,
    name: "Equipo completo",
    mock: true, // Variable to identify object like a mock
}

var globalScheduleRoomMockObj = {
    id: 0,
    name: "Todas las salas",
    picture: "/static_main/dashboard/img/default_room.png",
    capacity: 1,
    available: true,
    mock: true, // Variable to identify object like a mock
}

var globalScheduleDayMockObj = {
    id: 0,
    day: (new Date()).toJSON().split("T")[0],
    room: globalScheduleRoomMockObj,
    breakfast: false,
    breakfast_vegan: false,
    lunch: false,
    lunch_vegan: false,
    dinner: false,
    dinner_vegan: false,
    mock: true, // Variable to identify object like a mock
}

var globalColaboratorMockObj = {
    "id": -1,
    "user": {
        "id": -1,
        "first_name": "Nombre",
        "last_name": "",
        "email": "correo@colaboratec.co"
    },
    "public_key": "0x0",
    "balance": 0,  // Balance inicial en 0
    "company": null,
    "position": [
        {
            "id": 5,
            "name": "Default",
            "area": "1",
            "area_fk": 1
        }
    ],
    "place": {
        "id": 1,
        "department": {
            "id": 1,
            "country": {
                "id": 1,
                "name": "Colombia"
            },
            "name": "Antioquia",
            "postal_code": "050032"
        },
        "name": "Medellín",
        "postal_code": "050032"
    },
    "phone": null,
    "profile_picture": "/static_main/dashboard/img/default.jpg",
    "lead": true,
    "monday": true,
    "tuesday": true,
    "wednesday": true,
    "thursday": true,
    "friday": true,
    "saturday": true,
    "sunday": true,
    "rooms": [
        1
    ],
    "schedule": {
        "id": -1,
        "monday": {...globalScheduleDayMockObj},
        "tuesday": {...globalScheduleDayMockObj},
        "wednesday": {...globalScheduleDayMockObj},
        "thursday": {...globalScheduleDayMockObj},
        "friday": {...globalScheduleDayMockObj},
        "saturday": {...globalScheduleDayMockObj},
        "sunday": null,
        "first_day_of_week": "2023-02-20",
        "colaborator": -1
    },
    "today": {...globalScheduleDayMockObj},
}

var globalDoorMockObj = [
    {
        "id": "1-2-3-4-5",
        "name": "Puerta por defecto",
        "picture": "/media/door/solenium_bUqPoYL.jpeg",
        "company": {
            "id": 1,
            "name": "Company",
            "logo": "/media/company_logo/solenium.png"
        }
    }
]
