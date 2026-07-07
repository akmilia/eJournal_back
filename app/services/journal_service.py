from fastapi import HTTPException, status
from app.repositories import journal_repo
import uuid

async def get_journals_for_teacher(teacher_id: int):
    rows = await journal_repo.get_journals_for_teacher(teacher_id)
    return [dict(row) for row in rows]

async def get_full_journal(group_subject_id: int, teacher_id: int):
    journal_data = await journal_repo.get_journal_by_group_subject_id(group_subject_id, teacher_id)
    if journal_data is None:
        # Попробуем создать журнал, если его нет
        # Получим group_subject, чтобы узнать group_id
        gs = await journal_repo.fetch_one(
            "SELECT group_id FROM group_subjects WHERE id = $1", group_subject_id
        )
        if not gs:
            raise HTTPException(status_code=404, detail="Группа-предмет не найдены")
        # Создаём журнал с пустым конфигом
        journal_id = await journal_repo.create_journal(group_subject_id)
        if not journal_id:
            # возможно уже существует, попробуем ещё раз получить
            journal_data = await journal_repo.get_journal_by_group_subject_id(group_subject_id, teacher_id)
            if not journal_data:
                raise HTTPException(status_code=500, detail="Не удалось создать журнал")
        else:
            # Создаём записи для всех студентов группы
            students = await journal_repo.get_students_by_group(gs["group_id"])
            for student in students:
                await journal_repo.create_journal_record(journal_id, student["id"])
            # Повторно получаем журнал
            journal_data = await journal_repo.get_journal_by_group_subject_id(group_subject_id, teacher_id)
    return journal_data

async def add_column(group_subject_id: int, teacher_id: int, title: str, col_type: str, max_score: float = None):
    check = await journal_repo.get_journal_by_group_subject_id(group_subject_id, teacher_id)
    if check is None:
        raise HTTPException(status_code=403, detail="Нет доступа к этому журналу")
    key = "col_" + uuid.uuid4().hex[:8]
    new_col = {
        "key": key,
        "title": title,
        "type": col_type,
        "max_score": max_score
    }
    new_config = await journal_repo.add_column_to_journal(group_subject_id, new_col)
    return new_config

async def remove_column(group_subject_id: int, teacher_id: int, column_key: str):
    journal_data = await journal_repo.get_journal_by_group_subject_id(group_subject_id, teacher_id)
    if journal_data is None:
        raise HTTPException(status_code=403, detail="Нет доступа")
    new_config = await journal_repo.remove_column_from_journal(group_subject_id, column_key)
    if new_config is None:
        raise HTTPException(status_code=404, detail="Журнал не найден")
    journal_id = await journal_repo.get_journal_id_by_group_subject(group_subject_id)
    if journal_id:
        await journal_repo.remove_column_from_records(journal_id, column_key)
    return new_config

async def update_cell(record_id: int, teacher_id: int, field_key: str, value):
    # Получаем group_subject_id через record
    from app.database import fetch_one
    row = await fetch_one(
        "SELECT j.group_subject_id FROM journal_records jr JOIN journals j ON jr.journal_id = j.id WHERE jr.id = $1",
        record_id
    )
    if not row:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    group_subject_id = row["group_subject_id"]
    journal_data = await journal_repo.get_journal_by_group_subject_id(group_subject_id, teacher_id)
    if journal_data is None:
        raise HTTPException(status_code=403, detail="Нет доступа")
    config = journal_data["columns_config"]
    col_info = next((col for col in config if col.get("key") == field_key), None)
    if not col_info:
        raise HTTPException(status_code=400, detail="Колонка не найдена")
    # Валидация
    if col_info["type"] == "number":
        if not isinstance(value, (int, float)):
            raise HTTPException(status_code=400, detail="Значение должно быть числом")
        if "max_score" in col_info and col_info["max_score"] is not None:
            if value > col_info["max_score"]:
                raise HTTPException(status_code=400, detail=f"Значение не может превышать {col_info['max_score']}")
    elif col_info["type"] == "bool":
        if not isinstance(value, bool):
            raise HTTPException(status_code=400, detail="Значение должно быть булевым")
    new_values = await journal_repo.update_cell(record_id, field_key, value)
    return new_values 

async def create_subject_for_teacher(teacher_id: int, name: str, credits: int = 3):
    # Проверяем, существует ли уже такой предмет
    existing = await journal_repo.get_subject_by_name(name)
    if existing:
        # Если предмет существует, проверяем, привязан ли он к преподавателю
        check = await journal_repo.fetch_one(
            "SELECT 1 FROM teacher_subjects WHERE teacher_id = $1 AND subject_id = $2",
            teacher_id, existing["id"]
        )
        if check:
            raise HTTPException(status_code=400, detail="Этот предмет уже привязан к вам")
        # Привязываем существующий предмет к преподавателю
        await journal_repo.assign_subject_to_teacher(existing["id"], teacher_id)
        return dict(existing)
    
    # Создаём новый предмет
    subject = await journal_repo.create_subject(name, credits)
    if not subject:
        raise HTTPException(status_code=500, detail="Ошибка при создании предмета")
    
    # Привязываем предмет к преподавателю
    await journal_repo.assign_subject_to_teacher(subject["id"], teacher_id)
    return dict(subject)