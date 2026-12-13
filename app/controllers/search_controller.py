class SearchController:
    PAGE_SIZE = 10

    def __init__(self, model):
        self.model = model

    def search(self, keyword, page=1):
        keyword = (keyword or "").strip()
        if not 2 <= len(keyword) <= 100:
            return {"error": "Keyword must be 2 to 100 characters"}, 400
        try:
            page = int(page)
        except (TypeError, ValueError):
            page = 1
        page = min(max(page, 1), 1000)
        rows = list(
            self.model.search(
                keyword, self.PAGE_SIZE + 1, (page - 1) * self.PAGE_SIZE
            )
        )
        has_more = len(rows) > self.PAGE_SIZE
        return {
            "page": page,
            "results": rows[:self.PAGE_SIZE],
            "has_more": has_more,
        }, 200
