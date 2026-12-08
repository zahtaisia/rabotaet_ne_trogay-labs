"""Хранилище студентов на основе CSV-файла (ЛР9).

Все функции принимают путь к CSV первым аргументом и работают по схеме
«загрузить -> изменить -> сохранить». Состояние (путь к файлу) передаётся явно.
"""

import csv
from pathlib import Path

from src.lab08.models import STUDENT_FIELDS, student_from_dict, validate_student

HEADER = list(STUDENT_FIELDS)


def ensure_storage(path):
    """Создать файл хранилища, если его ещё нет.

    Создаёт недостающие каталоги и записывает единственную строку-заголовок
    fio,birthdate,group,gpa. Существующий файл не изменяется.

    Args:
        path: путь к CSV-файлу (str или Path).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=HEADER).writeheader()


def load_students(path):
    """Прочитать всех студентов из CSV-файла.

    Каждая строка преобразуется функцией student_from_dict из ЛР8
    (gpa из строки становится float, затем идёт валидация).

    Args:
        path: путь к CSV-файлу.

    Returns:
        list[dict]: список записей студентов.

    Raises:
        ValueError: если заголовок отсутствует, не совпадает с ожидаемым,
            в файле есть лишние колонки или строка не проходит валидацию.
    """
    ensure_storage(path)
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or list(reader.fieldnames) != HEADER:
            raise ValueError(
                f"Неверный заголовок CSV: ожидалось {','.join(HEADER)}"
            )
        return [student_from_dict(row) for row in reader]


def save_students(path, students):
    """Перезаписать файл хранилища целиком, безопасно.

    Данные сначала пишутся во временный файл рядом с оригиналом,
    затем временный файл атомарно заменяет оригинал. Если запись
    прервётся, исходный файл останется нетронутым.

    Args:
        path: путь к CSV-файлу.
        students: список словарей-студентов для записи.
    """
    ensure_storage(path)
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(students)
    tmp.replace(path)


def add_student(path, student):
    """Добавить студента в конец хранилища.

    Запись сначала приводится к валидному виду (gpa-строка станет float)
    и проверяется validate_student. Невалидная запись не сохраняется.
    Студент с уже существующим ФИО не добавляется.

    Args:
        path: путь к CSV-файлу.
        student: словарь с ключами fio, birthdate, group, gpa.

    Raises:
        ValueError: если запись не проходит валидацию
            или студент с таким ФИО уже есть.
    """
    rec = student_from_dict(student)
    validate_student(rec)
    students = load_students(path)
    if any(s["fio"] == rec["fio"] for s in students):
        raise ValueError(f"студент с ФИО {rec['fio']!r} уже есть в базе")
    students.append(rec)
    save_students(path, students)


def list_students(path, sort_by=None):
    """Получить всех студентов, при необходимости отсортированных.

    Args:
        path: путь к CSV-файлу.
        sort_by: None (порядок в файле), "fio" (по алфавиту)
            или "gpa" (от большего к меньшему).

    Returns:
        list[dict]: список студентов.

    Raises:
        ValueError: если sort_by имеет неизвестное значение.
    """
    students = load_students(path)
    if sort_by is None:
        return students
    if sort_by == "fio":
        return sorted(students, key=lambda s: s["fio"])
    if sort_by == "gpa":
        return sorted(students, key=lambda s: s["gpa"], reverse=True)
    raise ValueError(
        f"sort_by: ожидалось None, 'fio' или 'gpa', получено {sort_by!r}"
    )

def find_students(path, substr):
    """Найти студентов, у которых substr входит в ФИО (без учёта регистра).

    Сравнение через casefold(), он корректнее lower() для разных языков.

    Args:
        path: путь к CSV-файлу.
        substr: искомая подстрока.

    Returns:
        list[dict]: подходящие записи (пустой список, если никого нет).
    """
    needle = substr.casefold()
    return [s for s in load_students(path) if needle in s["fio"].casefold()]

def remove_student(path, fio):
    """Удалить всех студентов с указанным ФИО.

    Args:
        path: путь к CSV-файлу.
        fio: ФИО (точное совпадение).

    Returns:
        int: сколько записей удалено.
    """
    students = load_students(path)
    kept = [s for s in students if s["fio"] != fio]
    removed = len(students) - len(kept)
    if removed:
        save_students(path, kept)
    return removed


def update_student(path, fio, **fields):
    """Обновить поля первой записи с указанным ФИО.

    Результат обновления валидируется; при ошибке файл не меняется.
    Переименование в уже занятое ФИО запрещено.

    Args:
        path: путь к CSV-файлу.
        fio: ФИО студента, которого нужно обновить.
        **fields: новые значения полей (fio, birthdate, group, gpa).

    Returns:
        bool: True, если запись найдена и обновлена, иначе False.

    Raises:
        KeyError: если переданы неизвестные поля (до чтения файла).
        ValueError: если обновлённая запись не проходит валидацию
            или новое ФИО уже занято.
    """
    unknown = [k for k in fields if k not in HEADER]
    if unknown:
        raise KeyError(f"неизвестные поля {unknown}, допустимые: {HEADER}")
    students = load_students(path)
    new_fio = fields.get("fio")
    if new_fio is not None and new_fio != fio:
        if any(s["fio"] == new_fio for s in students):
            raise ValueError(f"студент с ФИО {new_fio!r} уже есть в базе")
    for i, s in enumerate(students):
        if s["fio"] == fio:
            new = dict(s)
            new.update(fields)
            students[i] = student_from_dict(new)  # включает валидацию
            save_students(path, students)
            return True
    return False


def stats(path):
    """Собрать статистику по студентам.

    Args:
        path: путь к CSV-файлу.

    Returns:
        dict: словарь вида
            {
                "count": общее число студентов,
                "min_gpa": минимальный gpa,
                "max_gpa": максимальный gpa,
                "avg_gpa": средний gpa (округлён до 2 знаков),
                "groups": {группа: число студентов},
                "top_5_students": [{"fio": ..., "gpa": ...}, ...],
            }
        Если студентов нет, min_gpa, max_gpa и avg_gpa равны None.
    """
    students = load_students(path)
    if not students:
        return {
            "count": 0,
            "min_gpa": None,
            "max_gpa": None,
            "avg_gpa": None,
            "groups": {},
            "top_5_students": [],
        }

    gpas = [s["gpa"] for s in students]
    groups = {}
    for s in students:
        groups[s["group"]] = groups.get(s["group"], 0) + 1

    best = sorted(students, key=lambda s: s["gpa"], reverse=True)[:5]
    return {
        "count": len(students),
        "min_gpa": min(gpas),
        "max_gpa": max(gpas),
        "avg_gpa": round(sum(gpas) / len(gpas), 2),
        "groups": groups,
        "top_5_students": [{"fio": s["fio"], "gpa": s["gpa"]} for s in best],
    }