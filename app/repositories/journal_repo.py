import json
from app.database import fetch_one, fetch_all, execute, fetch_val

async def get_teacher_subjects(teacher_id: int):
    query = """
        SELECT s.id, s.name, s.credits
        FROM subjects s
        JOIN teacher_subjects ts ON ts.subject_id = s.id
        WHERE ts.teacher_id = $1
        ORDER BY s.name
    """
    return await fetch_all(query, teacher_id)

async def get_groups_by_subject(subject_id: int, teacher_id: int = None):
    if teacher_id:
        check = "SELECT 1 FROM teacher_subjects WHERE teacher_id = $1 AND subject_id = $2"
        if not await fetch_one(check, teacher_id, subject_id):
            return None
    query = """
        SELECT g.id AS group_id, g.name AS group_name, gs.id AS group_subject_id, gs.semester
        FROM group_subjects gs
        JOIN groups g ON g.id = gs.group_id
        WHERE gs.subject_id = $1
        ORDER BY g.name
    """
    return await fetch_all(query, subject_id)

async def get_journals_for_teacher(teacher_id: int):
    query = """
        SELECT gs.id AS group_subject_id, g.name AS group_name, s.name AS subject_name, gs.semester
        FROM group_subjects gs
        JOIN groups g ON g.id = gs.group_id
        JOIN subjects s ON s.id = gs.subject_id
        JOIN teacher_subjects ts ON ts.subject_id = s.id
        WHERE ts.teacher_id = $1
        ORDER BY s.name, g.name
    """
    return await fetch_all(query, teacher_id)

async def get_journal_by_group_subject_id(group_subject_id: int, teacher_id: int = None):
    if teacher_id:
        check_query = """
            SELECT 1 FROM group_subjects gs
            JOIN teacher_subjects ts ON ts.subject_id = gs.subject_id
            WHERE gs.id = $1 AND ts.teacher_id = $2
        """
        if not await fetch_one(check_query, group_subject_id, teacher_id):
            return None
    
    
    query = """
        SELECT 
            j.columns_config,
            json_agg(
                json_build_object(
                    'student_id', s.id,
                    'name', s.full_name,
                    'record_id', jr.id,
                    'values', jr.values
                ) ORDER BY s.full_name
            ) AS students
        FROM journals j
        LEFT JOIN journal_records jr ON jr.journal_id = j.id
        LEFT JOIN students s ON s.id = jr.student_id
        WHERE j.group_subject_id = $1
        GROUP BY j.id
    """
    result = await fetch_one(query, group_subject_id)
    if not result:
        return None
    
    # Преобразуем JSONB в Python-объекты
    columns_config = result["columns_config"]
    students = result["students"]
    
    # Если это строка JSON - парсим
    if isinstance(columns_config, str):
        columns_config = json.loads(columns_config)
    if isinstance(students, str):
        students = json.loads(students)
    if students is None:
        students = []
    
    return {
        "columns_config": columns_config,
        "students": students
    }

async def add_column_to_journal(group_subject_id: int, new_column: dict):
    query = """
        UPDATE journals
        SET columns_config = columns_config || $2::jsonb
        WHERE group_subject_id = $1
        RETURNING columns_config
    """
    result = await fetch_val(query, group_subject_id, json.dumps([new_column]))
    if isinstance(result, str):
        result = json.loads(result)
    return result

async def remove_column_from_journal(group_subject_id: int, column_key: str):
    row = await fetch_one("SELECT columns_config FROM journals WHERE group_subject_id = $1", group_subject_id)
    if not row:
        return None
    config = row["columns_config"]
    if isinstance(config, str):
        config = json.loads(config)
    new_config = [col for col in config if col.get("key") != column_key]
    query = """
        UPDATE journals
        SET columns_config = $2::jsonb
        WHERE group_subject_id = $1
        RETURNING columns_config
    """
    result = await fetch_val(query, group_subject_id, json.dumps(new_config))
    if isinstance(result, str):
        result = json.loads(result)
    return result

async def remove_column_from_records(journal_id: int, column_key: str):
    query = """
        UPDATE journal_records
        SET values = values - $2
        WHERE journal_id = $1
    """
    await execute(query, journal_id, column_key)

async def update_cell(record_id: int, field_key: str, value):
    value_json = json.dumps(value)
    query = """
        UPDATE journal_records
        SET values = jsonb_set(values, $2::text[], $3::jsonb)
        WHERE id = $1
        RETURNING values
    """
    return await fetch_val(query, record_id, [field_key], value_json)

async def get_journal_id_by_group_subject(group_subject_id: int):
    return await fetch_val("SELECT id FROM journals WHERE group_subject_id = $1", group_subject_id)

async def get_student_record_id(journal_id: int, student_id: int):
    return await fetch_val("SELECT id FROM journal_records WHERE journal_id = $1 AND student_id = $2", journal_id, student_id)

async def create_journal_record(journal_id: int, student_id: int):
    query = """
        INSERT INTO journal_records (journal_id, student_id, values)
        VALUES ($1, $2, '{}'::jsonb)
        ON CONFLICT (journal_id, student_id) DO NOTHING
        RETURNING id
    """
    return await fetch_val(query, journal_id, student_id)

async def create_journal(group_subject_id: int, columns_config=None):
    if columns_config is None:
        columns_config = []
    query = """
        INSERT INTO journals (group_subject_id, columns_config)
        VALUES ($1, $2::jsonb)
        ON CONFLICT (group_subject_id) DO NOTHING
        RETURNING id
    """
    return await fetch_val(query, group_subject_id, json.dumps(columns_config))

async def get_students_by_group(group_id: int):
    query = "SELECT id FROM students WHERE group_id = $1"
    return await fetch_all(query, group_id) 

async def create_subject(name: str, credits: int = 3):
    query = """
        INSERT INTO subjects (name, credits)
        VALUES ($1, $2)
        RETURNING id, name, credits
    """
    return await fetch_one(query, name, credits)

async def assign_subject_to_teacher(subject_id: int, teacher_id: int):
    query = """
        INSERT INTO teacher_subjects (teacher_id, subject_id)
        VALUES ($1, $2)
        ON CONFLICT (teacher_id, subject_id) DO NOTHING
        RETURNING id
    """
    return await fetch_val(query, teacher_id, subject_id)

async def get_subject_by_name(name: str):
    query = "SELECT id, name, credits FROM subjects WHERE name = $1"
    return await fetch_one(query, name) 

async def create_group_subject(group_id: int, subject_id: int, semester: int = 7):
    query = """
        INSERT INTO group_subjects (group_id, subject_id, semester)
        VALUES ($1, $2, $3)
        ON CONFLICT (group_id, subject_id) DO NOTHING
        RETURNING id
    """
    return await fetch_val(query, group_id, subject_id, semester)

async def get_groups_all():
    query = "SELECT id, name, course FROM groups ORDER BY name"
    return await fetch_all(query) 

async def get_all_groups_with_students():
    query = """
        SELECT 
            g.id, 
            g.name, 
            g.course,
            COALESCE(
                json_agg(
                    json_build_object(
                        'id', s.id,
                        'full_name', s.full_name
                    ) ORDER BY s.full_name
                ) FILTER (WHERE s.id IS NOT NULL),
                '[]'::json
            ) AS students
        FROM groups g
        LEFT JOIN students s ON s.group_id = g.id
        GROUP BY g.id
        ORDER BY g.name
    """
    rows = await fetch_all(query)
    result = []
    for row in rows:
        students = row.get("students", [])
        # Если это строка JSON, парсим
        if isinstance(students, str):
            import json
            students = json.loads(students)
        result.append({
            "id": row["id"],
            "name": row["name"],
            "course": row["course"],
            "students": students or []
        })
    return result
# async def get_all_groups_with_students():
#     query = """
#         SELECT 
#             g.id, 
#             g.name, 
#             g.course,
#             json_agg(
#                 json_build_object(
#                     'id', s.id,
#                     'full_name', s.full_name
#                 ) ORDER BY s.full_name
#             ) AS students
#         FROM groups g
#         LEFT JOIN students s ON s.group_id = g.id
#         GROUP BY g.id
#         ORDER BY g.name
#     """
#     rows = await fetch_all(query)
#     result = []
#     for row in rows:
#         students = row.get("students")
#         # Преобразуем JSON-строку в список, если это строка
#         if isinstance(students, str):
#             import json
#             students = json.loads(students) if students != "null" else []
#         elif students is None:
#             students = []
#         result.append({
#             "id": row["id"],
#             "name": row["name"],
#             "course": row["course"],
#             "students": students
#         })
#     return result

async def create_group_with_students(name: str, course: int, student_ids: list[int] | None = None):
    # Создаём группу без старосты
    query = """
        INSERT INTO groups (name, course)
        VALUES ($1, $2)
        RETURNING id, name, course
    """
    group = await fetch_one(query, name, course)
    if not group:
        return None
    
    # Если есть студенты для добавления
    if student_ids:
        for student_id in student_ids:
            await execute(
                "UPDATE students SET group_id = $1 WHERE id = $2",
                group["id"], student_id
            )
    
    return dict(group)
# Остальные функции (create_student, get_students_not_in_group, get_students_by_ids) оставляем как есть

async def create_student(full_name: str, group_id: int):
    query = """
        INSERT INTO students (full_name, group_id)
        VALUES ($1, $2)
        RETURNING id, full_name, group_id
    """
    return await fetch_one(query, full_name, group_id)

async def get_students_by_ids(student_ids: list[int]):
    if not student_ids:
        return []
    placeholders = ','.join([f'${i+1}' for i in range(len(student_ids))])
    query = f"""
        SELECT id, full_name, group_id
        FROM students
        WHERE id IN ({placeholders})
        ORDER BY full_name
    """
    return await fetch_all(query, *student_ids)

async def get_students_not_in_group():
    query = """
        SELECT id, full_name, group_id
        FROM students
        WHERE group_id IS NULL
        ORDER BY full_name
    """
    return await fetch_all(query) 

async def delete_group(group_id: int):
    # Сначала удаляем все журналы, связанные с группой (ON DELETE CASCADE отработает)
    # Но сначала удаляем записи журналов, потом журналы, потом группу
    await execute("DELETE FROM journal_records WHERE journal_id IN (SELECT id FROM journals WHERE group_subject_id IN (SELECT id FROM group_subjects WHERE group_id = $1))", group_id)
    await execute("DELETE FROM journals WHERE group_subject_id IN (SELECT id FROM group_subjects WHERE group_id = $1)", group_id)
    await execute("DELETE FROM group_subjects WHERE group_id = $1", group_id)
    await execute("DELETE FROM students WHERE group_id = $1", group_id)
    await execute("DELETE FROM groups WHERE id = $1", group_id)
    return True