import hmac
import hashlib
from collections import OrderedDict
from django.conf import settings
import requests

class FlowService:
    def __init__(self):
        self.api_key = settings.FLOW_API_KEY
        self.secret_key = settings.FLOW_SECRET_KEY
        self.endpoint = settings.FLOW_URL

    def make_signature(self, params):
        """Genera la firma HMAC-SHA256 para autenticar con Flow"""
        sorted_params = OrderedDict(sorted(params.items()))
        to_sign = "".join([f"{k}{v}" for k, v in sorted_params.items()])
        return hmac.new(
            self.secret_key.encode('utf-8'),
            to_sign.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def create_order(self, commerce_order, subject, amount, email, optional=None):
        """Inicia la transacción en Flow"""
        url = f"{self.endpoint}/payment/create"
        base_url = "http://127.0.0.1:8000"  # CAMBIAR EN PRODUCCIÓN
        
        params = {
            "apiKey": self.api_key,
            "commerceOrder": commerce_order,
            "subject": subject,
            "currency": "CLP",
            "amount": amount,
            "email": email,
            "paymentMethod": 9,
            "urlConfirmation": f"{base_url}/flow/confirmacion/",
            "urlReturn": f"{base_url}/flow/retorno/",
        }
        if optional:
            params["optional"] = optional
        
        params["s"] = self.make_signature(params)
        response = requests.post(url, data=params)
        return response.json()

    def get_status(self, token):
        """Consulta el estado de un pago por su token"""
        url = f"{self.endpoint}/payment/getStatus"
        params = {
            "apiKey": self.api_key,
            "token": token
        }
        params["s"] = self.make_signature(params)
        response = requests.get(url, params=params)
        return response.json()