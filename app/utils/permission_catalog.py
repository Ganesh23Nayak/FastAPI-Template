"""
Permission catalog: categories and permission names in one place.
Use for API listing (e.g. /permissions/categories), seeding, and docs.
"""
from typing import Dict, List

from app.utils.permissions import Permission, get_permission_categories as _get_categories


def get_permission_categories() -> Dict[str, List[str]]:
    """Get permissions grouped by category (e.g. Basic Operations, Administration)."""
    return _get_categories()


def get_all_catalog_permission_names() -> List[str]:
    """All permission names that appear in the catalog (for bulk DB fetch)."""
    categories = _get_categories()
    return [name for names in categories.values() for name in names]


def get_category_names() -> List[str]:
    """List of category names in the catalog."""
    return list(_get_categories().keys())
