class SearchController:
    PAGE_SIZE = 10

    def __init__(self, model):
        self.model = model

    def search(self, keyword, page=1):
        keyword = (keyword or "").strip()
        if not 2 <= len(keyword) <= 100:
            return {"error": "Keyword must be 2 to 100 characters"}, 400
        page = min(max(page, 1), 1000)
        results = self.model.search(
            keyword, self.PAGE_SIZE, (page - 1) * self.PAGE_SIZE
        )
        return {"page": page, "results": list(results)}, 200
