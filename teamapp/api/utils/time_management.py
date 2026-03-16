import datetime as dt


def get_first_day_of_week(date_time):
    # Obtener la primera fecha de la semana
    dayofweek = int(date_time.strftime("%w")) # %w trae el numero de la semana emprezano en 0=domingo 6=sabado
    return date_time - dt.timedelta(days=(dayofweek - 1) % 7) # La semana empieza desde el lunes


def get_day_name_of_week(now_date):
    # Obtener nombre del día de la semana de una fecha dada
    day_of_name_list = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    day_name_of_week = day_of_name_list[now_date.weekday()]
    return day_name_of_week
