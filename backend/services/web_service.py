import re

import httpx
from bs4 import BeautifulSoup


class WebService:
    async def fetch_text(self, url: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "TraceDriven-GPTHub/0.1"})
                response.raise_for_status()
        except httpx.HTTPError as exc:
            return f"Не удалось загрузить страницу {url}: {exc}"

        content_type = response.headers.get("content-type", "")
        if "html" not in content_type:
            return response.text[:8000]

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        text = soup.get_text(" ")
        return re.sub(r"\s+", " ", text).strip()[:12000]


web_service = WebService()
