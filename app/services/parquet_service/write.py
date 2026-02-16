import pandas as pd
from typing import Optional


def write_parquet(
    df: pd.DataFrame,
    path: str,
    compression: str = 'snappy',
    index: bool = False
) -> None:
    """
    Write DataFrame to parquet file
    
    Args:
        df: DataFrame to write
        path: Output path
        compression: Compression algorithm (snappy, gzip, brotli, etc.)
        index: Whether to write index
    """
    df.to_parquet(
        path,
        compression=compression,
        index=index,
        engine='pyarrow'
    )


