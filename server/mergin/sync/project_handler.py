from .models import ProjectRole, ProjectUser, Project
from .interfaces import AbstractProjectHandler
from .permissions import ProjectPermissions
from typing import List
from ..auth.models import User


class ProjectHandler(AbstractProjectHandler):
    def get_push_permission(self, changes: dict):
        return ProjectPermissions.Upload

    def get_email_receivers(self, project: Project) -> List[User]:
        return (
            User.query.join(ProjectUser, ProjectUser.user_id == User.id)
            .filter(
                ProjectUser.project_id == project.id,
                ProjectUser.role == ProjectRole.OWNER.value,
                User.active,
                User.verified_email,
                User.receive_notifications,
            )
            .all()
        )

    @staticmethod
    def get_projects_by_uuids(uuids: List[str]) -> [Project]:
        """Gets non-deleted projects"""
        return (
            Project.query.filter(Project.id.in_(uuids))
            .filter(Project.storage_params.isnot(None))
            .filter(Project.removed_at.is_(None))
            .all()
        )
