# models/db.py
from datetime import datetime

def pydantic_from_row(model, row):
    row_dict = dict(row)
    for field_name, field_type in model.__annotations__.items():
        if field_name in row_dict:
            value = row_dict[field_name]
            # Convert datetime fields from string
            if field_type is datetime and isinstance(value, str):
                row_dict[field_name] = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
            # Convert int to bool fields
            if field_type is bool and isinstance(value, int):
                row_dict[field_name] = bool(value)
    return model(**row_dict)
