from typing import Dict, Any, Optional, List
from sqlalchemy.orm import InstanceState
from datetime import datetime
import uuid


def get_entity_dict(entity: Any, exclude_fields: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Convert SQLAlchemy entity to dictionary, excluding relationships and internal fields.
    
    Args:
        entity: SQLAlchemy model instance
        exclude_fields: List of field names to exclude (e.g., ['password', 'secret'])
    
    Returns:
        Dictionary of entity attributes
    """
    if exclude_fields is None:
        exclude_fields = []
    
    # Default fields to always exclude
    default_exclude = ['_sa_instance_state', 'password', 'secret_key']
    exclude_fields.extend(default_exclude)
    
    result = {}
    for key, value in entity.__dict__.items():
        if key not in exclude_fields and not isinstance(value, InstanceState):
            # Handle datetime serialization
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            # Handle UUID serialization
            elif isinstance(value, uuid.UUID):
                result[key] = str(value)
            # Handle Enum serialization
            elif hasattr(value, 'value'):  # Enum
                result[key] = value.value
            # Handle None
            elif value is None:
                result[key] = None
            # Handle basic types (int, float, bool, str)
            elif isinstance(value, (int, float, bool, str)):
                result[key] = value
            # Handle lists/dicts (for JSON fields)
            elif isinstance(value, (list, dict)):
                result[key] = value
            # For other types, convert to string
            else:
                result[key] = str(value)
    
    return result


def get_changed_fields(old_dict: Dict[str, Any], new_dict: Dict[str, Any]) -> List[str]:
    """
    Get list of field names that changed between old and new dicts.
    
    Args:
        old_dict: Dictionary of old values
        new_dict: Dictionary of new values
    
    Returns:
        List of field names that changed
    """
    changed = []
    all_keys = set(old_dict.keys()) | set(new_dict.keys())
    
    for key in all_keys:
        old_val = old_dict.get(key)
        new_val = new_dict.get(key)
        
        # Compare values (handling None cases)
        if old_val != new_val:
            changed.append(key)
    
    return changed