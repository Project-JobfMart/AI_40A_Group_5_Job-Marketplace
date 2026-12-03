from flask import request


class BaseController:
    """Shared controller helpers."""

    def get_form_data(self, *fields):
        """Read fields from the submitted form. Returns one value, or a tuple for several."""
        values = tuple(request.form.get(field, "") for field in fields)
        return values[0] if len(values) == 1 else values
