import hmac
import hashlib
from urllib.parse import urlencode
from collections import OrderedDict
from django.conf import settings
import requests

class FlowService:
    def __init__(self):
        self.api_key = settings.FLOW_API_KEY
        self.secret_key = settings.FLOW_SECRET_KEY
        self.endpoint = settings.FLOW_URL

    def make_signature(self, params):
        """Crea la firma HMAC-SHA256 requerida por Flow."""
        # 1. Ordenar parámetros alfabéticamente
        sorted_params = OrderedDict(sorted(params.items()))
        # 2. Concatenar key=value sin separadores (&)
        to_sign = "".join([f"{k}{v}" for k, v in sorted_params.items()])
        # 3. Firmar
        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            to_sign.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature

    def create_order(self, commerce_order, subject, amount, email, optional=None):
        """
        Crea una orden de pago en Flow.
        CORREGIDO: Ahora acepta 'optional' para enviar el username.
        """
        url = f"{self.endpoint}/payment/create"
        
        # URLs de retorno
        base_url = "http://127.0.0.1:8000" 
        
        params = {
            "apiKey": self.api_key,
            "commerceOrder": commerce_order,
            "subject": subject,
            "currency": "CLP",
            "amount": amount,
            "email": email,
            "paymentMethod": 9, # 9 = Todos los medios de pago
            "urlConfirmation": f"{base_url}/flow/confirmacion/",
            "urlReturn": f"{base_url}/flow/retorno/",
        }

        # --- AQUÍ ESTABA EL FALTANTE ---
        if optional:
            params["optional"] = optional
        # -------------------------------
        
        # Agregar firma
        params["s"] = self.make_signature(params)
        
        # Enviar petición POST a Flow
        response = requests.post(url, data=params)
        return response.json()

    def get_status(self, token):
        """Consulta el estado del pago usando el token."""
        url = f"{self.endpoint}/payment/getStatus"
        params = {
            "apiKey": self.api_key,
            "token": token
        }
        params["s"] = self.make_signature(params)
        response = requests.get(url, params=params)
        return response.json()