class RandnotizError(Exception):
    """Gemeinsame Basis für fachliche Fehler von Randnotiz."""


class SeminarAlreadyExists(RandnotizError):
    pass


class DuplicatePDF(RandnotizError):
    pass


class SearchUnavailable(RandnotizError):
    pass
