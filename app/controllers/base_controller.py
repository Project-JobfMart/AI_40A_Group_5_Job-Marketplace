"""
=============================================================
OOP Concept: INHERITANCE (Base Controller)
=============================================================
- BaseController holds helpers that EVERY controller needs.
- AuthController, CandidateController, ... INHERIT them
  for free instead of rewriting them.
=============================================================
"""
from flask import flash, redirect, request, session, url_for

import config


class BaseController:
    def get_form_data(self, *fields):
        """Return the stripped form values for the given field names (as a tuple)."""
        return tuple(request.form.get(field, "").strip() for field in fields)

    def is_logged_in(self):
        return "user_id" in session

    def get_current_user_id(self):
        return session.get("user_id")

    def get_current_role(self):
        return session.get("role")

    def flash_and_redirect(self, message, category, endpoint, **values):
        flash(message, category)
        return redirect(url_for(endpoint, **values))

    def build_link(self, endpoint, **values):
        """Full link for emails. Uses config.BASE_URL when it is set."""
        if config.BASE_URL:
            return config.BASE_URL.rstrip("/") + url_for(endpoint, **values)
        return url_for(endpoint, _external=True, **values)
