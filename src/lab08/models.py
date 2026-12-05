from datetime import date

STUDENT_FIELDS = ("fio", "birthdate", "group", "gpa")

#вспомогательные функции проверки отдельных полей вызываются внутри validate_student

def _check_str(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}: ожидается непустая строка, получено {value!r}")
 

def _check_birthdate(value):
    if not isinstance(value, str):
        raise ValueError(f"birthdate: ожидается строка YYYY-MM-DD, получено {value!r}")
    # fromisoformat в Python 3.11+ принимает и "20070514", поэтому:
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise ValueError(f"birthdate: {value!r} не соответствует формату YYYY-MM-DD")
    try:
        d = date.fromisoformat(value)
    except ValueError as e:
        raise ValueError(f"birthdate: {value!r} — такой даты не существует ({e})") from None
    if d > date.today():
        raise ValueError(f"birthdate: {value!r} находится в будущем")


def _check_gpa(value):
    # bool — подкласс int, поэтому отсекаем его отдельно:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"gpa: ожидается число, получено {value!r}")
    if not (0 <= value <= 5):
        raise ValueError(f"gpa: {value} вне диапазона 0..5")


#основная функция проверки записи студента, вызывает вспомогательные функции для отдельных полей

def validate_student(rec):
    if not isinstance(rec, dict):
        raise ValueError(f"запись должна быть словарём, получено {type(rec).__name__}")
    keys = set(rec)
    expected = set(STUDENT_FIELDS)
    if keys != expected:
        missing = sorted(expected - keys)
        extra = sorted(keys - expected)
        raise ValueError(f"неверный набор ключей: нет {missing}, лишние {extra}")
    _check_str("fio", rec["fio"])
    _check_birthdate(rec["birthdate"])
    _check_str("group", rec["group"])
    _check_gpa(rec["gpa"])


def make_student(fio, birthdate, group, gpa):
    rec = {"fio": fio, "birthdate": birthdate, "group": group, "gpa": gpa}
    validate_student(rec)          # вся логика проверок
    rec["gpa"] = float(gpa)        # int ок, но храним флоат, чтоб потом при сравнении не вылетел фолс
    return rec


def student_age(rec, today=None):
    b = date.fromisoformat(rec["birthdate"])
    today = today or date.today()
    # вычитаем 1, если день рождения в этом году ещё не наступил
    return today.year - b.year - ((today.month, today.day) < (b.month, b.day))


def _years_word(n):
    if 11 <= n % 100 <= 14:
        return "лет"
    last = n % 10
    if last == 1:
        return "год"
    if 2 <= last <= 4:
        return "года"
    return "лет"


def format_student(rec):
    parts = rec["fio"].split()
    initials = "".join(p[0] + "." for p in parts[1:])
    short = f"{parts[0]} {initials}".strip()
    age = student_age(rec)
    return f"{short} ({rec['group']}), {age} {_years_word(age)}, GPA {rec['gpa']:.2f}"


def student_to_dict(rec):
    validate_student(rec)
    return {k: rec[k] for k in STUDENT_FIELDS}   # новый словарь, не тот же объект


def student_from_dict(d):
    """Создать запись студента из словаря.

    Если gpa пришёл строкой (например, из CSV), он приводится к float
    до валидации. Числовой gpa (например, из JSON) остаётся как есть.

    Args:
        d: словарь с ключами fio, birthdate, group, gpa.

    Returns:
        dict: валидная запись студента.

    Raises:
        ValueError: если d не словарь, в нём нет нужных ключей,
            gpa нельзя преобразовать в число или запись не проходит
            валидацию.
    """
    if not isinstance(d, dict):
        raise ValueError(f"ожидался словарь, получено {type(d).__name__}")
    missing = [k for k in STUDENT_FIELDS if k not in d]
    if missing:
        raise ValueError(f"в записи нет ключей: {missing}")
    gpa = d["gpa"]
    if isinstance(gpa, str):  # из CSV все значения приходят строками
        try:
            gpa = float(gpa)
        except ValueError:
            raise ValueError(f"gpa: ожидается число, получено {gpa!r}")
    # берём ровно нужные ключи
    return make_student(d["fio"], d["birthdate"], d["group"], gpa)


#★ дополнительное задание

def update_student(rec, **fields):
    validate_student(rec)
    unknown = [k for k in fields if k not in STUDENT_FIELDS]
    if unknown:
        raise KeyError(f"неизвестные поля: {unknown}")
    new = dict(rec)            # копия: исходная запись не трогается
    new.update(fields)
    validate_student(new)      # неверное значение -> ValueError
    new["gpa"] = float(new["gpa"])
    return new


#ручная проверка

if __name__ == "__main__":
    # --- этап 1 ---
    print(make_student("Иванов Иван Иванович", "2007-05-14", "БИВТ-26-6-1", 4))

    for args in [
        ("Иванов Иван", "2003-02-30", "БИВТ-26-6-1", 4.3),
        ("Иванов Иван", "2007-05-14", "БИВТ-26-6-1", 7),
    ]:
        try:
            make_student(*args)
        except ValueError as e:
            print("ValueError:", e)

    # --- этап 2 ---
    s = make_student("Иванов Иван Иванович", "2007-09-20", "БИВТ-26-6-1", 4.3)
    print(student_age(s, date(2026, 9, 19)))   # 18
    print(student_age(s, date(2026, 9, 20)))   # 19
    print(format_student(s))
    c = student_to_dict(s)
    print(c == s, c is s)                      # True False
    print(student_from_dict({"fio": "Петров Пётр", "birthdate": "2005-01-01", "group": "Б-1", "gpa": 5}))

    # --- ★ update_student ---
    s1 = make_student("Иванов Иван Иванович", "2007-05-14", "БИВТ-26-6-1", 4.3)
    s2 = update_student(s1, gpa=4.8)
    print(s1["gpa"], s2["gpa"], s1 is s2)      # 4.3 4.8 False
    for kwargs in [{"email": "a@b.c"}, {"gpa": 9}]:
        try:
            update_student(s1, **kwargs)
        except (KeyError, ValueError) as e:
            print(type(e).__name__, e)