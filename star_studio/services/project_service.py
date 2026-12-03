from star_engine.project import ProjectService


class ProjectServiceAdapter:
    def __init__(self) -> None:
        self.service = ProjectService()
