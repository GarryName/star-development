from star_engine.errors import EngineError


class ScriptError(EngineError):
    """A STAR script failure annotated with its source file and location."""
