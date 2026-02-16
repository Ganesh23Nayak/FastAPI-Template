from .auth import (
    LoginRequest,
    LoginResponse,
    SignupRequest,
    SignupResponse
)
from .permission import (
    PermissionCreate,
    PermissionUpdate,
    PermissionResponse,
    PermissionListResponse,
    PermissionCategoryResponse,
)
from .role import (
    RoleCreate,
    RoleUpdate,
    RoleResponse,
    RoleListResponse,
    RolePermissionAssign,
    UserRoleAssign,
    UserRoleResponse,
    UserRolesResponse,
    UserPermissionsResponse,
)

# Optional imports for schemas that may not exist
try:
    from .project import (
        ProjectCreate,
        ProjectUpdate,
        ProjectResponse,
        ProjectListResponse,
        ProjectWithDatasetResponse,
    )
except ImportError:
    pass

_DATASET_NAMES: list[str] = []
try:
    from .dataset import (
        DatasetCreate,
        DatasetResponse,
    )
    _DATASET_NAMES = ["DatasetCreate", "DatasetResponse"]
    # Resolve forward ref in ProjectWithDatasetResponse
    try:
        from .project import _resolve_project_with_dataset_response
        _resolve_project_with_dataset_response()
    except ImportError:
        pass
except ImportError:
    pass

_SCENARIO_NAMES: list[str] = []
try:
    from .scenario import (
        ScenarioBase,
        ScenarioCreate,
        ScenarioUpdate,
        ScenarioResponse,
        ScenarioListResponse,
    )
    _SCENARIO_NAMES = [
        "ScenarioBase",
        "ScenarioCreate",
        "ScenarioUpdate",
        "ScenarioResponse",
        "ScenarioListResponse",
    ]
except ImportError:
    pass

_SCENARIO_RESULT_NAMES: list[str] = []
try:
    from .scenario_result import (
        ScenarioResultBase,
        ScenarioResultCreate,
        ScenarioResultUpdate,
        ScenarioResultResponse,
        ScenarioResultListResponse,
        ScenarioResultSegmentBase,
        ScenarioResultSegmentCreate,
        ScenarioResultSegmentResponse,
        ScenarioResultParameterBase,
        ScenarioResultParameterCreate,
        ScenarioResultParameterResponse,
        ScenarioTrendDataBase,
        ScenarioTrendDataCreate,
        ScenarioTrendDataResponse,
    )
    _SCENARIO_RESULT_NAMES = [
        "ScenarioResultBase",
        "ScenarioResultCreate",
        "ScenarioResultUpdate",
        "ScenarioResultResponse",
        "ScenarioResultListResponse",
        "ScenarioResultSegmentBase",
        "ScenarioResultSegmentCreate",
        "ScenarioResultSegmentResponse",
        "ScenarioResultParameterBase",
        "ScenarioResultParameterCreate",
        "ScenarioResultParameterResponse",
        "ScenarioTrendDataBase",
        "ScenarioTrendDataCreate",
        "ScenarioTrendDataResponse",
    ]
except ImportError:
    pass

__all__ = [
    # Auth
    "LoginRequest",
    "LoginResponse",
    "SignupRequest",
    "SignupResponse",
    # Permission
    "PermissionCreate",
    "PermissionUpdate",
    "PermissionResponse",
    "PermissionListResponse",
    "PermissionCategoryResponse",
    # Role
    "RoleCreate",
    "RoleUpdate",
    "RoleResponse",
    "RoleListResponse",
    "RolePermissionAssign",
    "UserRoleAssign",
    "UserRoleResponse",
    "UserRolesResponse",
    "UserPermissionsResponse",
] + _DATASET_NAMES + _SCENARIO_NAMES + _SCENARIO_RESULT_NAMES

