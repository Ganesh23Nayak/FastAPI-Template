"""
Pydantic schemas for Snowflake API: credentials and list responses.
Credentials are never stored; used only per request.
"""
from typing import List

from pydantic import BaseModel, Field


class SnowflakeCredentials(BaseModel):
    """Snowflake connection parameters (sent in request only, never stored)."""

    account: str = Field(..., description="Snowflake account identifier")
    user: str = Field(..., description="Snowflake user")
    password: str = Field(..., description="Snowflake password")
    warehouse: str = Field(..., description="Warehouse name")
    database: str = Field(..., description="Database name")

    model_config = {"extra": "forbid"}


class SnowflakeSchemasRequest(SnowflakeCredentials):
    """Request body for listing schemas in a database."""

    pass


class SnowflakeTablesRequest(SnowflakeCredentials):
    """Request body for listing tables in a schema."""

    schema_name: str = Field(..., description="Schema name to list tables from")


class SnowflakeCreateProjectRequest(SnowflakeCredentials):
    """Request body for creating a project from a Snowflake table."""

    schema_name: str = Field(..., description="Schema containing the table")
    table_name: str = Field(..., description="Table to export (SELECT * FROM ...)")
    project_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Name for the new project",
    )


class SnowflakeSchemasResponse(BaseModel):
    """Response: list of schema names."""

    schemas: List[str] = Field(..., description="Schema names in the database")


class SnowflakeTablesResponse(BaseModel):
    """Response: list of table names."""

    tables: List[str] = Field(..., description="Table names in the schema")
