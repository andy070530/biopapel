import requests

# Cambia esta URL si tu Flask corre en otro puerto
API_URL = 'http://localhost:5000/guardar'

# Ejemplo de cómo enviar datos desde Python (puedes usar esto como referencia o para pruebas)
def enviar_datos(datos):
    r = requests.post(API_URL, json=datos)
    print(r.json())

if __name__ == '__main__':
    ejemplo = {
        'proceso': 'PRODUCCIÓN CORRUGADORA',
        'descripcion': 'Ejemplo',
        'consecuencia': 'Ejemplo',
        # ... agrega todos los campos que usas en tu formulario ...
    }
    enviar_datos(ejemplo)
