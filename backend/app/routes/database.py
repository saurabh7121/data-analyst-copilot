from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from app.services.database_service import database_service
from app.schemas.health import DatabaseHealthResponse
from app.schemas.database import DatabaseConnectRequest, DatabaseSchemaResponse, TableDetail
from app.schemas.auth import UserPublic
from app.routes.auth import get_current_user
from typing import List

router = APIRouter(prefix="/api", tags=["Database & Schema"])

@router.get("/health/db", response_model=DatabaseHealthResponse)
async def check_database_health():
    """Database connectivity and table count check."""
    try:
        data = await database_service.check_connection()
        return DatabaseHealthResponse(
            status=data["status"],
            database=data["database"],
            tables_found=data["tables_found"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": "DATABASE_UNAVAILABLE",
                "message": f"Database connection failed: {str(e)}"
            }
        )

@router.get("/schema", response_model=DatabaseSchemaResponse)
async def get_full_schema(current_user: UserPublic = Depends(get_current_user)):
    """Retrieve complete database schema catalog (tables, columns, keys)."""
    try:
        data = await database_service.get_full_schema()
        return DatabaseSchemaResponse(**data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "SCHEMA_INSPECTION_FAILED",
                "message": f"Failed to inspect database schema: {str(e)}"
            }
        )

@router.get("/schema/tables", response_model=List[str])
async def list_tables(current_user: UserPublic = Depends(get_current_user)):
    """Retrieve list of approved analytical tables."""
    try:
        return await database_service.list_tables()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "TABLE_LIST_FAILED",
                "message": f"Failed to list tables: {str(e)}"
            }
        )

@router.get("/schema/tables/{table_name}", response_model=TableDetail)
async def get_table_details(table_name: str):
    """Retrieve individual table column and key definitions."""
    try:
        info = await database_service.get_table_info(table_name)
        if not info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error_code": "TABLE_NOT_FOUND",
                    "message": f"Table '{table_name}' does not exist or is not accessible."
                }
            )
        return TableDetail(**info)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "TABLE_INSPECTION_FAILED",
                "message": f"Failed to retrieve details for table '{table_name}': {str(e)}"
            }
        )


@router.delete("/schema/tables/{table_name}")
async def delete_table(table_name: str, current_user: UserPublic = Depends(get_current_user)):
    """Deletes a table from PostgreSQL."""
    try:
        return await database_service.delete_table(table_name)
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "DELETE_TABLE_FORBIDDEN", "message": str(ve)},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "DELETE_TABLE_FAILED", "message": f"Failed to delete table: {str(e)}"},
        )


@router.post("/database/connect")
async def connect_company_database(
    payload: DatabaseConnectRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    """Connects to a user-provided PostgreSQL database and discovers its schema."""
    try:
        return await database_service.connect_custom_database(
            payload.host, payload.port, payload.database, payload.username, payload.password
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": "DATABASE_CONNECTION_FAILED",
                "message": f"Could not connect to PostgreSQL database: {str(e)}",
            },
        )


@router.post("/database/reset")
async def reset_to_default_database(current_user: UserPublic = Depends(get_current_user)):
    """Resets back to the default demo analytics_db."""
    return await database_service.reset_to_default()


@router.post("/database/upload-csv")
async def upload_csv_dataset(
    file: UploadFile = File(...),
    table_name: str = Form(""),
    current_user: UserPublic = Depends(get_current_user),
):
    """Uploads a CSV file, creates a PostgreSQL table, and makes it queryable by the AI."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "INVALID_FILE_TYPE", "message": "Please upload a .csv file."},
        )
    raw_name = table_name.strip() or file.filename.rsplit(".", 1)[0]
    try:
        content = await file.read()
        return await database_service.upload_csv_table(raw_name, content)
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "CSV_UPLOAD_ERROR", "message": str(ve)},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "CSV_UPLOAD_FAILED", "message": f"Failed to import CSV: {str(e)}"},
        )
