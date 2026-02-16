# Import all models to ensure they're registered with SQLAlchemy Base
# This is critical for relationship resolution
from .user import User
from .audit_log import AuditLog, ActionType
from .permission import Permission
from .role import Role
from .role_permission import RolePermission
from .user_role import UserRole

# Optional imports for models that may not exist
try:
    from .project import Project
except ImportError:
    Project = None

try:
    from .dataset import Dataset, DatasetSchema
except ImportError:
    Dataset = None
    DatasetSchema = None

try:
    from .scenario import Scenario
except ImportError:
    Scenario = None

try:
    from .project_config import ProjectConfig
except ImportError:
    ProjectConfig = None

try:
    from .scenario_result import (
        ScenarioResult,
        ScenarioResultSegment,
        ScenarioResultParameter,
        ScenarioTrendData,
    )
except ImportError:
    ScenarioResult = None
    ScenarioResultSegment = None
    ScenarioResultParameter = None
    ScenarioTrendData = None

try:
    from .model_run import (
        ModelRun,
        ModelRunStatus,
        ModelMetrics,
        ModelCoefficient,
        ModelChannelSummary,
        ModelRunFile,
        FileType,
    )
except ImportError:
    ModelRun = None
    ModelRunStatus = None
    ModelMetrics = None
    ModelCoefficient = None
    ModelChannelSummary = None
    ModelRunFile = None
    FileType = None

__all__ = [
    "User",
    "AuditLog",
    "ActionType",
    "Permission",
    "Role",
    "RolePermission",
    "UserRole",
]

# Add optional models to __all__ if they exist
if Project is not None:
    __all__.append("Project")
if Dataset is not None:
    __all__.extend(["Dataset", "DatasetSchema"])
if Scenario is not None:
    __all__.append("Scenario")
if ProjectConfig is not None:
    __all__.append("ProjectConfig")
if ScenarioResult is not None:
    __all__.extend([
        "ScenarioResult",
        "ScenarioResultSegment",
        "ScenarioResultParameter",
        "ScenarioTrendData",
    ])
if ModelRun is not None:
    __all__.extend([
        "ModelRun",
        "ModelRunStatus",
        "ModelMetrics",
        "ModelCoefficient",
        "ModelChannelSummary",
        "ModelRunFile",
        "FileType",
    ])

