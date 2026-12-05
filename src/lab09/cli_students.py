"""Консольная утилита для работы с хранилищем студентов (ЛР9).

Подкоманды: add, list, find, remove, update, stats.
Общий параметр --db задаёт путь к CSV-файлу (указывается ДО подкоманды).

Пример запуска:
    python -m src.lab09.cli_students list --sort gpa
"""

import argparse

from src.lab08.models import format_student
from src.lab09.group import (
    add_student,
    find_students,
    list_students,
    remove_student,
    stats,
    update_student,
)

DEFAULT_DB = "data/lab09/students.csv"


def eprint(message):
    """Напечатать сообщение в stderr (дескриптор 2) без модуля sys.

    Args:
        message: текст сообщения.
    """
    with open(2, "w", encoding="utf-8", closefd=False) as err:
        print(message, file=err)


def build_parser():
    """Создать парсер аргументов с подкомандами.

    Returns:
        argparse.ArgumentParser: готовый парсер.
    """
    parser = argparse.ArgumentParser(
        prog="cli_students",
        description="CRUD над студентами в CSV-файле",
    )
    parser.add_argument(
        "--db", default=DEFAULT_DB, help=f"путь к CSV (по умолчанию {DEFAULT_DB})"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="добавить студента")
    p_add.add_argument("--fio", required=True)
    p_add.add_argument("--birthdate", required=True, help="YYYY-MM-DD")
    p_add.add_argument("--group", required=True)
    p_add.add_argument("--gpa", required=True)

    p_list = sub.add_parser("list", help="вывести всех студентов")
    p_list.add_argument("--sort", choices=["fio", "gpa"], default=None)

    p_find = sub.add_parser("find", help="поиск по подстроке в ФИО")
    p_find.add_argument("--q", required=True, help="искомая подстрока")

    p_remove = sub.add_parser("remove", help="удалить студентов по ФИО")
    p_remove.add_argument("--fio", required=True)

    p_update = sub.add_parser("update", help="обновить поля студента")
    p_update.add_argument("--fio", required=True)
    p_update.add_argument("--gpa")
    p_update.add_argument("--group")
    p_update.add_argument("--birthdate")

    sub.add_parser("stats", help="статистика по студентам")

    return parser


def print_students(students):
    """Напечатать студентов по одному на строку через format_student.

    Args:
        students: список словарей-студентов.
    """
    for s in students:
        print(format_student(s))


def print_stats(result):
    """Напечатать статистику по студентам в виде текста.

    Args:
        result: словарь, возвращённый функцией stats.
    """
    print(f"Всего студентов: {result['count']}")
    print(
        f"GPA: min {result['min_gpa']}, max {result['max_gpa']}, "
        f"avg {result['avg_gpa']}"
    )
    print("Группы:")
    for group, count in result["groups"].items():
        print(f"  {group}: {count}")
    print("Топ-5 по GPA:")
    for i, s in enumerate(result["top_5_students"], start=1):
        print(f"  {i}. {s['fio']} ({s['gpa']})")


def run(args):
    """Выполнить выбранную подкоманду.

    Args:
        args: результат parser.parse_args().

    Returns:
        int: код возврата (0 — успех, 1 — запись не найдена).

    Raises:
        ValueError: при ошибке валидации данных.
        KeyError: при неизвестном поле обновления.
    """
    if args.cmd == "add":
        add_student(
            args.db,
            {
                "fio": args.fio,
                "birthdate": args.birthdate,
                "group": args.group,
                "gpa": args.gpa,
            },
        )
        print(f"Добавлен: {args.fio}")
    elif args.cmd == "list":
        print_students(list_students(args.db, sort_by=args.sort))
    elif args.cmd == "find":
        print_students(find_students(args.db, args.q))
    elif args.cmd == "remove":
        print(f"Удалено записей: {remove_student(args.db, args.fio)}")
    elif args.cmd == "update":
        fields = {
            k: v
            for k, v in (
                ("gpa", args.gpa),
                ("group", args.group),
                ("birthdate", args.birthdate),
            )
            if v is not None
        }
        if not fields:
            raise ValueError(
                "update: укажите хотя бы одно из --gpa, --group, --birthdate"
            )
        if update_student(args.db, args.fio, **fields):
            print(f"Обновлён: {args.fio}")
        else:
            eprint(f"Студент не найден: {args.fio}")
            return 1
    elif args.cmd == "stats":
        print_stats(stats(args.db))
    return 0


def main():
    """Точка входа: разобрать аргументы и выполнить команду.

    Ошибки валидации печатаются в stderr, код возврата 1.

    Returns:
        int: код возврата процесса.
    """
    args = build_parser().parse_args()
    try:
        return run(args)
    except (ValueError, KeyError) as e:
        msg = e.args[0] if e.args else e
        eprint(f"Ошибка: {msg}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())