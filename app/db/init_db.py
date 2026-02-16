from app.db.session import engine, Base
# Import all models to register them with Base (fail fast if a model is missing)
from app.models.user import User
from app.models.audit_log import AuditLog, ActionType
from app.models.permission import Permission
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.user_role import UserRole
from app.models.project import Project
from app.models.dataset import Dataset, DatasetSchema

def init_db():
    """Create all database tables"""
    # All models must be imported above for Base.metadata to include them
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

if __name__ == "__main__":
    init_db()