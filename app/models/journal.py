from pydantic import BaseModel
from typing import List, Optional, Any, Dict

class ColumnConfig(BaseModel):
    key: str
    title: str
    type: str  # "number", "bool", "text"
    max_score: Optional[float] = None

class JournalResponse(BaseModel):
    group_subject_id: int
    columns_config: List[ColumnConfig]
    students: List[Dict[str, Any]]  # список объектов с student_id, name, values

class AddColumnRequest(BaseModel):
    title: str
    type: str  # "number", "bool", "text"
    max_score: Optional[float] = None

class UpdateCellRequest(BaseModel):
    field: str  # ключ колонки
    value: Any

class JournalListItem(BaseModel):
    group_subject_id: int
    group_name: str
    subject_name: str
    semester: int