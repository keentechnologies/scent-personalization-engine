import os

import httpx

from app.core.config import settings


class NimbusPostClient:

    def __init__(self):

        self.base_url = "https://api.nimbuspost.com/v1"

        self.email = os.getenv("NIMBUS_EMAIL")

        self.password = os.getenv("NIMBUS_PASSWORD")

        self.origin_pincode = settings.NIMBUS_ORIGIN_PINCODE

        self.token = None

    async def authenticate(self):

        url = f"{self.base_url}/users/login"

        payload = {
            "email": self.email,
            "password": self.password,
        }

        async with httpx.AsyncClient() as client:

            response = await client.post(
                url,
                json=payload,
                timeout=30.0,
            )

        response.raise_for_status()

        data = response.json()

        token = data.get("data")

        if not token:
            raise Exception(
                "NimbusPost authentication failed",
            )

        self.token = token

        return {
            "success": True,
            "token": self.token,
        }

    async def check_serviceability(
        self,
        pincode: str,
    ):

        if not self.token:
            await self.authenticate()

        url = (
            f"{self.base_url}/courier/serviceability"
        )

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

        payload = {
            "origin": self.origin_pincode,
            "destination": pincode,
            "payment_type": "prepaid",
            "weight": 500,
            "length": 10,
            "breadth": 10,
            "height": 10,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers,
                timeout=30.0,
            )

            # Re-authenticate once if cached token expired
            if response.status_code == 401:
                await self.authenticate()
                headers["Authorization"] = f"Bearer {self.token}"
                response = await client.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=30.0,
                )

        # NimbusPost may return 400/404 JSON for invalid or unserviceable pincodes
        if response.status_code in (400, 404):
            try:
                return response.json()
            except Exception:
                return {"status": False, "data": [], "message": "Invalid pincode"}

        response.raise_for_status()

        data = response.json()

        return data