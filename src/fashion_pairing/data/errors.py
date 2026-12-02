"""Errors raised when local project data does not meet its contract."""


class DataValidationError(ValueError):
    """One or more actionable data contract violations."""

    def __init__(self, source: str, issues: list[str]) -> None:
        self.source = source
        self.issues = issues
        details = "\n".join(f"- {issue}" for issue in issues)
        super().__init__(f"Invalid data in {source}:\n{details}")
