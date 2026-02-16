import pandas as pd
from typing import Optional


def read_parquet(path: str, columns: Optional[list] = None) -> pd.DataFrame:
    """
    Read parquet file
    
    Args:
        path: Path to parquet file
        columns: Optional list of columns to read
        
    Returns:
        DataFrame
    """
    if columns:
        return pd.read_parquet(path, columns=columns)
    return pd.read_parquet(path)


def get_header(df: pd.DataFrame) -> list[str]:
    """
    Get column headers from DataFrame
    
    Args:
        df: DataFrame
        
    Returns:
        List of column names
    """
    return df.columns.tolist()


