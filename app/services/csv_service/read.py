import pandas as pd
from typing import Optional, List

def read_csv(path: str, usecols: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Read CSV file with optional column selection
    
    Args:
        path: Path to CSV file
        usecols: Optional list of column names to read (reads all if None)
        
    Returns:
        DataFrame
    """
    if usecols:
        return pd.read_csv(path, usecols=usecols)
    return pd.read_csv(path)

def get_header(df: pd.DataFrame) -> list[str]:
    return df.columns.tolist()