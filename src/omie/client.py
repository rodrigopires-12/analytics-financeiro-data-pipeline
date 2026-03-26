from __future__ import annotations

import json
import time
from typing import Any, Callable, Dict, Optional

import requests

from omie.config import BASE_URL, MAX_RETRIES, REQUEST_TIMEOUT

LogFn = Callable[[str], None]


class OmieHttpClient:
    """Cliente HTTP único para a API Omie (retry, 429, 425)."""

    def __init__(
        self,
        log: LogFn,
        base_url: str = BASE_URL,
        timeout: int = REQUEST_TIMEOUT,
        max_retries: int = MAX_RETRIES,
    ) -> None:
        self._log = log
        self._base_url = base_url.rstrip("/") + "/"
        self._timeout = timeout
        self._max_retries = max_retries

    def request_json(
        self, endpoint: str, payload: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        url = f"{self._base_url}{endpoint.lstrip('/')}"
        headers = {"Content-Type": "application/json"}

        for attempt in range(self._max_retries):
            try:
                start = time.time()
                response = requests.post(
                    url, json=payload, headers=headers, timeout=self._timeout
                )
                duration = time.time() - start

                if response.status_code == 429:
                    wait = (attempt + 1) * 5
                    self._log(
                        f"Rate limit atingido. Aguardando {wait}s antes de tentar novamente."
                    )
                    time.sleep(wait)
                    continue
                if response.status_code == 425:
                    self._log(
                        "API temporariamente bloqueada. Aguardando 30 minutos antes de tentar novamente."
                    )
                    time.sleep(1800)
                    continue

                response.raise_for_status()
                self._log(f"Requisição concluída em {duration:.2f}s para {endpoint}")
                return response.json()

            except requests.exceptions.HTTPError:
                self._log(
                    f"Erro HTTP {response.status_code} em {endpoint} (tentativa {attempt + 1}/{self._max_retries})"
                )
                try:
                    print(
                        "Resposta do servidor:",
                        json.dumps(response.json(), indent=2, ensure_ascii=False),
                    )
                except Exception:
                    print("Resposta bruta:", response.text)
                wait = 2**attempt
                self._log(f"Tentando novamente em {wait}s...")
                time.sleep(wait)

            except requests.exceptions.RequestException as e:
                self._log(
                    f"Erro na tentativa {attempt + 1}/{self._max_retries}: {e}"
                )
                time.sleep(2**attempt)

        self._log(f"Falha após {self._max_retries} tentativas para {endpoint}")
        return None
