from typing import Dict, List, Optional, Union

import pandas as pd

def write_csv(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False)