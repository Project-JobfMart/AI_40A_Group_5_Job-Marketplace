"""Skill controller - User Story 8: Skills Management (AAKASH BARAL).

Each action returns ``(ok, message)`` so the route can flash it and redirect.
Skills that do not belong to the logged-in user are reported as 404.
"""
import re
import sqlite3

import pymysql
from flask import abort, session

from app.controllers.base_controller import BaseController
from app.models.skill import Skill

# Up to 50 characters: letters, numbers, spaces and . + # / & ( ) -
NAME_PATTERN = re.compile(r"^\w[\w .+#/&()\-]{0,49}$")
NAME_RULE = (
    "Skill names can be up to 50 characters and may use letters, numbers, "
    "spaces and . + # / & ( ) -"
)
_INTEGRITY_ERRORS = (sqlite3.IntegrityError, pymysql.err.IntegrityError)


def clean_name(raw):
    """Trim and collapse repeated whitespace."""
    return " ".join((raw or "").split())


class SkillController(BaseController):
    def _user_id(self):
        return session["user_id"]

    def list_skills(self):
        return Skill.list_for_user(self._user_id())

    @staticmethod
    def _validate(name, level):
        if not name:
            return "Enter a skill name."
        if not NAME_PATTERN.match(name):
            return NAME_RULE
        if level not in Skill.LEVELS:
            return "Choose a proficiency level."
        return None

    def _read_form(self):
        name, level = self.get_form_data("name", "level")
        return clean_name(name), (level or "").strip().lower()

    def add(self):
        user_id = self._user_id()
        name, level = self._read_form()

        error = self._validate(name, level)
        if error:
            return False, error
        if Skill.count_for_user(user_id) >= Skill.MAX_PER_USER:
            return False, f"You can keep up to {Skill.MAX_PER_USER} skills."
        if Skill.name_taken(user_id, name.casefold()):
            return False, f'"{name}" is already in your skills.'
        try:
            Skill.create(user_id, name, level)
        except _INTEGRITY_ERRORS:
            return False, f'"{name}" is already in your skills.'
        return True, f'Added "{name}".'

    def edit(self, skill_id):
        user_id = self._user_id()
        if Skill.find_for_user(user_id, skill_id) is None:
            abort(404)
        name, level = self._read_form()

        error = self._validate(name, level)
        if error:
            return False, error
        if Skill.name_taken(user_id, name.casefold(), exclude_id=skill_id):
            return False, f'"{name}" is already in your skills.'
        try:
            Skill.update(user_id, skill_id, name, level)
        except _INTEGRITY_ERRORS:
            return False, f'"{name}" is already in your skills.'
        return True, f'Updated "{name}".'

    def delete(self, skill_id):
        user_id = self._user_id()
        skill = Skill.find_for_user(user_id, skill_id)
        if skill is None:
            abort(404)
        Skill.delete(user_id, skill_id)
        return True, f'Removed "{skill["name"]}".'
