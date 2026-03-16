import gspread
import json
from django.conf import settings


def get_spread_sheet_client_email():
    # Leer el client_email de las credenciales que maneja la aplicacion
    credentials_path = settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json'
    with open(credentials_path) as file:
        teamapp_spread_sheets_file = json.load(file)
    
    client_email = teamapp_spread_sheets_file['client_email']
    return client_email


def publish_preview_spread_sheet(df, spread_sheet_url_shared):
    """Mostrar horario en una spread sheet de google.

    Args:
        df (pandas.dataframe): dataframe a publicar en una Google Spread Sheet
        spread_sheet_url_shared (str): URL de la hoja en donde se va a escribir el dataframe.
    """
    
    # NOTE: La spread sheet se compartio previamente al correo que esta en el archivo
    # (settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json') sobre la llave 'client_email'

    # DOC: https://docs.gspread.org/en/latest/oauth2.html
    credentials_path = settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json'
    gc = gspread.service_account(filename=credentials_path)

    try:
        
        # DOC: https://docs.gspread.org/en/latest/user-guide.html#opening-a-spreadsheet
        sh = gc.open_by_url(spread_sheet_url_shared)
        worksheet = sh.sheet1
        google_response = worksheet.update([df.columns.values.tolist()] + df.values.tolist())
    except (gspread.exceptions.SpreadsheetNotFound, gspread.exceptions.APIError):
        client_email = get_spread_sheet_client_email()
        google_response = {
            'default_message': [
                f"spread sheet must be shared with {client_email}"
            ]
        }
    except gspread.exceptions.NoValidUrlKeyFound:
        google_response = {
            'default_message': [
                f"invalid spread sheet link"
            ]
        }

    return google_response
