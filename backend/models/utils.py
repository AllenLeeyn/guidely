# models/db.py
from datetime import datetime
from typing import Callable, Any
from sqlite3 import IntegrityError, Error, Connection

def pydantic_from_row(model, row):
    """
    Converts a sqlite3.Row object into a Pydantic model instance.
    Handles type conversions for common SQLite/Pydantic mismatches (datetime and bool).
    """
    if not row:
        return None
    row_dict = dict(row)

    for field_name, field_type in model.__annotations__.items():
        if field_name in row_dict:
            value = row_dict[field_name]
            if value is None:
                continue

            if field_type is datetime and isinstance(value, str):
                try:
                    row_dict[field_name] = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    pass
                
            if field_type is bool and isinstance(value, int):
                row_dict[field_name] = bool(value)

    return model(**row_dict)

def db_transaction(func: Callable) -> Callable:
    """
    Decorator that wraps a database-modifying method.
    It automatically commits on success and rolls back and re-raises 
    the exception on failure.
    """
    def wrapper(self, *args, **kwargs) -> Any:
        # 'self' must be the instance of UserDB or similar class
        conn: Connection = self.conn
        
        try:
            # Execute the actual DB modification logic
            result = func(self, *args, **kwargs)
            
            # If execution succeeds, commit the transaction
            conn.commit()
            return result
            
        except IntegrityError as e:
            # Specific handling for constraint violations
            conn.rollback()
            raise e
            
        except Error as e:
            # Catch all other DB-API errors (OperationalError, ProgrammingError, etc.)
            conn.rollback()
            raise e
            
    return wrapper

def db_read(func: Callable) -> Callable:
    """
    Decorator for database-reading methods (SELECT).
    It ensures any underlying sqlite3.Error is caught and re-raised,
    allowing the caller (route) to handle it consistently, without
    performing any commit or rollback.
    """
    def wrapper(self, *args, **kwargs) -> Any:
        # Note: No commit or rollback is necessary for read operations.
        try:
            return func(self, *args, **kwargs)
        except Error as e:
            # Catch all DB-API errors and re-raise them.
            raise e
            
    return wrapper