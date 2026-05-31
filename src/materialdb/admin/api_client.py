from collections.abc import Mapping
from typing import Any

import httpx

from materialdb.api.core.config import get_settings


class ApiClientError(RuntimeError):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API request failed with {status_code}: {detail}")


class MaterialDbClient:
    """Thin HTTP client used by the NiceGUI admin UI."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url or get_settings().admin_api_base_url

    def list_categories(self) -> list[dict[str, Any]]:
        return self._request("GET", "/material-categories")

    def create_category(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/material-categories", json=dict(payload))

    def update_category(self, category_id: int, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/material-categories/{category_id}", json=dict(payload))

    def list_forms(self) -> list[dict[str, Any]]:
        return self._request("GET", "/material-forms")

    def create_form(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/material-forms", json=dict(payload))

    def list_materials(self) -> list[dict[str, Any]]:
        return self._request("GET", "/materials")

    def create_material(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/materials", json=dict(payload))

    def list_variants(self) -> list[dict[str, Any]]:
        return self._request("GET", "/material-variants")

    def create_variant(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/material-variants", json=dict(payload))

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = {
            "X-Dev-User": "local-admin-ui",
            "X-Dev-Groups": "material-db-admin",
        }
        with httpx.Client(base_url=self.base_url, timeout=10.0, headers=headers) as client:
            response = client.request(method, path, **kwargs)

        if response.is_success:
            return response.json()

        detail = response.text
        try:
            detail = response.json().get("detail", detail)
        except ValueError:
            pass
        raise ApiClientError(response.status_code, str(detail))
