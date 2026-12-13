import argparse
import importlib.util
import json
import os
import traceback
from datetime import datetime


def load_module_from_path(module_path):
    abs_path = os.path.abspath(module_path)
    if not os.path.isfile(abs_path):
        raise FileNotFoundError(f"Файл модуля не найден: {abs_path}")

    module_name = os.path.splitext(os.path.basename(abs_path))[0]
    spec = importlib.util.spec_from_file_location(module_name, abs_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Не удалось загрузить спецификацию модуля: {abs_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_tests(module_path, tests_path):
    with open(tests_path, "r", encoding="utf-8") as f:
        test_spec = json.load(f)

    module = load_module_from_path(module_path)
    tests = test_spec.get("tests", [])
    results = []

    for idx, case in enumerate(tests, start=1):
        test_name = case.get("name", f"Тест #{idx}")
        func_name = case.get("function")
        args = case.get("args", [])
        kwargs = case.get("kwargs", {})
        expected = case.get("expected")

        entry = {
            "index": idx,
            "name": test_name,
            "function": func_name,
            "args": args,
            "kwargs": kwargs,
            "expected": expected,
            "actual": None,
            "status": "FAIL",
            "details": "",
        }

        if not func_name or not hasattr(module, func_name):
            entry["status"] = "ERROR"
            entry["details"] = f"Функция '{func_name}' не найдена в модуле."
            results.append(entry)
            continue

        func = getattr(module, func_name)
        if not callable(func):
            entry["status"] = "ERROR"
            entry["details"] = f"Объект '{func_name}' не является функцией."
            results.append(entry)
            continue

        try:
            actual = func(*args, **kwargs)
            entry["actual"] = actual
            if actual == expected:
                entry["status"] = "PASS"
                entry["details"] = "Фактический результат совпадает с ожидаемым."
            else:
                entry["status"] = "FAIL"
                entry["details"] = f"Ожидалось: {expected!r}, получено: {actual!r}."
        except Exception as exc:
            entry["status"] = "ERROR"
            entry["details"] = f"Исключение {type(exc).__name__}: {exc}\n{traceback.format_exc().strip()}"

        results.append(entry)

    return results


def build_report(module_path, tests_path, results):
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    errored = sum(1 for r in results if r["status"] == "ERROR")

    lines = [
        "# Отчёт о результатах тестирования",
        f"- Дата и время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- Тестируемый модуль: `{os.path.abspath(module_path)}`",
        f"- Файл тестов: `{os.path.abspath(tests_path)}`",
        f"- Всего тестов: **{total}** | Успешно: **{passed}** | Не пройдено: **{failed}** | Ошибки выполнения: **{errored}**",
        "",
        "## Детали по тестам",
        "",
    ]

    for r in results:
        lines.append(f"### {r['index']}. {r['name']} — **{r['status']}**")
        lines.append(f"- Функция: `{r['function']}`")
        lines.append(f"- Аргументы: `args={r['args']}`, `kwargs={r['kwargs']}`")
        lines.append(f"- Ожидаемый результат: `{r['expected']!r}`")
        lines.append(f"- Фактический результат: `{r['actual']!r}`")
        lines.append(f"- Комментарий: {r['details']}")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Тестовый драйвер для проверки программных модулей.")
    parser.add_argument("--module", default="sample_module.py", help="Путь к файлу тестируемого модуля")
    parser.add_argument("--tests", default="tests.json", help="Путь к JSON-файлу с тестами")
    parser.add_argument("--report", default="test_report.md", help="Путь к файлу отчёта")
    args = parser.parse_args()

    results = run_tests(args.module, args.tests)
    report_text = build_report(args.module, args.tests, results)

    with open(args.report, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(report_text)
    print(f"\nОтчёт сохранён в файл: {os.path.abspath(args.report)}")


if __name__ == "__main__":
    main()
