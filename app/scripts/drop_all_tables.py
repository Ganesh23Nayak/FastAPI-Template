"""
Script to drop all database tables.

WARNING: This will permanently delete all data in all tables!
Use with caution.

Usage:
    python -m app.scripts.drop_all_tables
"""

import sys
from pathlib import Path

# Add parent directory to path to allow imports
backend_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(backend_dir))

from app.db.session import engine, Base
# Import all models to ensure they're registered with Base
from app.models.user import User
from app.models.project import Project
from app.models.dataset import Dataset, DatasetSchema
from sqlalchemy import text


def drop_all_tables(confirm: bool = False):
    """
    Drop all database tables.
    
    Args:
        confirm: If True, skip confirmation prompt
    """
    if not confirm:
        print("=" * 60)
        print("WARNING: This will DROP ALL TABLES in the database!")
        print("All data will be permanently deleted!")
        print("=" * 60)
        response = input("Type 'DROP ALL TABLES' to confirm: ")
        
        if response != "DROP ALL TABLES":
            print("Operation cancelled.")
            return
    
    try:
        # Import all models to ensure they're registered with Base
        # This ensures all tables are included in metadata
        print("\nDropping all tables...")
        
        # Drop all tables
        Base.metadata.drop_all(bind=engine)
        
        print("✓ All tables dropped successfully!")
        
        # Optionally drop all sequences (PostgreSQL specific)
        # This is useful if you want a completely clean database
        try:
            with engine.begin() as connection:
                # Get all sequences
                result = connection.execute(text("""
                    SELECT sequence_name 
                    FROM information_schema.sequences 
                    WHERE sequence_schema = 'public'
                """))
                sequences = [row[0] for row in result]
                
                if sequences:
                    print(f"\nDropping {len(sequences)} sequences...")
                    for seq in sequences:
                        connection.execute(text(f"DROP SEQUENCE IF EXISTS {seq} CASCADE"))
                    print("✓ All sequences dropped successfully!")
        except Exception as e:
            print(f"Note: Could not drop sequences (this is okay): {e}")
            
    except Exception as e:
        print(f"Error dropping tables: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Drop all database tables")
    parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip confirmation prompt (use with caution!)"
    )
    
    args = parser.parse_args()
    drop_all_tables(confirm=args.yes)

