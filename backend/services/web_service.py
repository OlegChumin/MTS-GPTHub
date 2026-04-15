import re
from urllib.parse import quote_plus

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

    async def search_text(self, query: str) -> str:
        cleaned_query = self._clean_search_query(query)
        search_url = f"https://duckduckgo.com/html/?q={quote_plus(cleaned_query)}"

        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(search_url, headers={"User-Agent": "TraceDriven-GPTHub/0.1"})
                response.raise_for_status()
        except httpx.HTTPError as exc:
            return f"Не удалось выполнить интернет-поиск по запросу `{cleaned_query}`: {exc}"

        soup = BeautifulSoup(response.text, "html.parser")
        results: list[str] = []
        for result in soup.select(".result")[:5]:
            title_node = result.select_one(".result__title")
            snippet_node = result.select_one(".result__snippet")
            link_node = result.select_one(".result__url")
            title = title_node.get_text(" ", strip=True) if title_node else ""
            snippet = snippet_node.get_text(" ", strip=True) if snippet_node else ""
            link = link_node.get_text(" ", strip=True) if link_node else ""
            item = "\n".join(part for part in [title, snippet, link] if part)
            if item:
                results.append(item)

        if not results:
            return f"Интернет-поиск по запросу `{cleaned_query}` не вернул читаемых результатов."

        return "Результаты интернет-поиска:\n\n" + "\n\n".join(results)

    def _clean_search_query(self, query: str) -> str:
        cleaned = (query or "").strip()
        prefixes = ("найди", "поищи", "поиск", "загугли", "search", "find", "look up")
        for prefix in prefixes:
            if cleaned.lower().startswith(prefix + " "):
                return cleaned[len(prefix) :].strip()
        return cleaned.replace("в интернете", "").strip() or cleaned


web_service = WebService()
