"""Errors raised while reading site content."""


class ContentError(Exception):
    """Invalid or missing content; the message names the file and the field."""
