"""Модульные тесты для обработки заказов."""

from pathlib import Path

import pytest

from src.lab5.orders import Order, OrderProcessor, main

VALID_FIELDS = {
    "number": "12345",
    "products": "Молоко, Хлеб",
    "full_name": "Иванов Иван",
    "address": "Россия. Москва. Москва. Пушкина",
    "phone": "+7-999-123-45-67",
    "priority": "MAX",
}

SAMPLE_ORDERS = "\n".join(
    [
        "31987;Сыр, Колбаса, Сыр, Макароны, Колбаса;Петрова Анна;"
        "Россия. Ленинградская область. Санкт-Петербург. набережная реки Фонтанки;"
        "+7-921-456-78-90;MIDDLE",
        "87459;Молоко, Яблоки, Хлеб, Яблоки, Молоко;Иванов Иван Иванович;"
        "Россия. Московская область. Москва. улица Пушкина;"
        "+7-912-345-67-89;MAX",
        "31987;Сыр, Колбаса, Макароны, Сыр, Колбаса;Петрова Анна Сергеевна;"
        "Франция. Иль-де-Франс. Париж. Шанз-Элизе;+3-214-020-50-50;MIDDLE",
        "56342;Хлеб, Молоко, Хлеб, Молоко;Смирнова Мария Леонидовна;"
        "Германия. Бавария. Мюнхен. Мариенплац;+4-989-234-56;LOW",
        "48276;Яблоки, Макароны, Яблоки;Алексеев Алексей Алексеевич;"
        "Италия. Лацио. Рим. Колизей;+3-061-234-56-78;MAX",
        "65829;Сок, Вода, Сок, Вода;Белова Екатерина Михайловна;"
        "Испания. Каталония. Барселона. Рамбла;+34-93-1234-567;LOW",
        "72901;Чай, Кофе, Чай, Кофе;Михайлов Сергей Петрович;"
        "Великобритания. Англия. Лондон. Бейкер-стрит;+4-207-946-09-58;LOW",
        "84756;Печенье, Сыр, Печенье, Сыр;Васильева Анна Владимировна;"
        "Япония. Шибуя. Шибуя-кроссинг;+8-131-234-5678;MAX",
        "90385;Макароны, Сыр, Макароны, Сыр;Николаев Николай;;"
        "+1-416-123-45-67;LOW",
    ]
)

EXPECTED_INVALID = "\n".join(
    [
        "56342;2;+4-989-234-56",
        "65829;2;+34-93-1234-567",
        "84756;2;+8-131-234-5678",
        "84756;1;Япония. Шибуя. Шибуя-кроссинг",
        "90385;1;no data",
    ]
)

EXPECTED_VALID = "\n".join(
    [
        "87459;Молоко x2, Яблоки x2, Хлеб;Иванов Иван Иванович;"
        "Московская область. Москва. улица Пушкина;+7-912-345-67-89;MAX",
        "31987;Сыр x2, Колбаса x2, Макароны;Петрова Анна;"
        "Ленинградская область. Санкт-Петербург. набережная реки Фонтанки;"
        "+7-921-456-78-90;MIDDLE",
        "72901;Чай x2, Кофе x2;Михайлов Сергей Петрович;"
        "Англия. Лондон. Бейкер-стрит;+4-207-946-09-58;LOW",
        "48276;Яблоки x2, Макароны;Алексеев Алексей Алексеевич;"
        "Лацио. Рим. Колизей;+3-061-234-56-78;MAX",
        "31987;Сыр x2, Колбаса x2, Макароны;Петрова Анна Сергеевна;"
        "Иль-де-Франс. Париж. Шанз-Элизе;+3-214-020-50-50;MIDDLE",
    ]
)


def make_order(**overrides: str) -> Order:
    """Создаёт валидный заказ, подменяя нужные поля."""
    return Order(**{**VALID_FIELDS, **overrides})


def make_line(number: str, country: str, priority: str) -> str:
    """Создаёт валидную строку файла заказов для заданной страны и приоритета."""
    return (
        f"{number};Молоко;Иванов Иван;{country}. Область. Город. Улица;"
        f"+7-999-123-45-67;{priority}"
    )


def run_processor(tmp_path: Path, content: str) -> tuple[list[str], list[str]]:
    """Запускает обработку и возвращает строки валидного и невалидного файлов."""
    input_file = tmp_path / "orders.txt"
    valid_file = tmp_path / "order_country.txt"
    invalid_file = tmp_path / "non_valid_orders.txt"
    input_file.write_text(content, encoding="utf-8")

    OrderProcessor(input_file).process(valid_file, invalid_file)

    valid = valid_file.read_text(encoding="utf-8").splitlines()
    invalid = invalid_file.read_text(encoding="utf-8").splitlines()
    return valid, invalid


class TestOrderCreation:
    """Тесты создания заказа из строки."""

    def test_from_line(self) -> None:
        """Строка файла разбирается в поля заказа."""
        line = ";".join(VALID_FIELDS.values())
        assert Order.from_line(line) == make_order()

    def test_from_line_strips_spaces(self) -> None:
        """Пробелы вокруг полей убираются."""
        line = " ; ".join(VALID_FIELDS.values())
        assert Order.from_line(line) == make_order()

    @pytest.mark.parametrize("line", ["", "1;2;3", "1;2;3;4;5;6;7"])
    def test_from_line_wrong_fields_count(self, line: str) -> None:
        """Неверное число полей — ValueError."""
        with pytest.raises(ValueError):
            Order.from_line(line)


class TestOrderValidation:
    """Тесты валидации заказа."""

    def test_valid_order(self) -> None:
        """Валидный заказ не имеет ошибок."""
        order = make_order()
        assert order.is_valid()
        assert order.get_errors() == []

    def test_empty_address(self) -> None:
        """Пустой адрес — ошибка 1 с 'no data'."""
        assert make_order(address="").get_errors() == [(1, "no data")]

    def test_whitespace_address(self) -> None:
        """Адрес из одних пробелов считается пустым."""
        assert make_order(address="   ").get_errors() == [(1, "no data")]

    @pytest.mark.parametrize(
        "address",
        [
            "Япония. Шибуя. Шибуя-кроссинг",
            "Россия. Москва",
            "Россия",
            "Россия. . Москва. Пушкина",
            "Россия.Москва.Москва.Пушкина",
        ],
    )
    def test_invalid_address_structure(self, address: str) -> None:
        """Адрес не из 4 непустых частей — ошибка 1 с самим адресом."""
        assert make_order(address=address).get_errors() == [(1, address)]

    def test_address_with_dot_in_street(self) -> None:
        """Точка внутри названия улицы не делает адрес невалидным."""
        order = make_order(address="Россия. Московская область. Москва. ул. Пушкина")
        assert order.is_valid()
        assert order.get_address_without_country() == (
            "Московская область. Москва. ул. Пушкина"
        )

    def test_empty_phone(self) -> None:
        """Пустой телефон — ошибка 2 с 'no data'."""
        assert make_order(phone="").get_errors() == [(2, "no data")]

    @pytest.mark.parametrize(
        "phone",
        [
            "+7-999-123-4567",
            "89991234567",
            "+7-999-123-45-6a",
            "+7-999-123-45-67-1",
            "7-999-123-45-67",
            "+٧-999-123-45-67",
        ],
    )
    def test_invalid_phone_format(self, phone: str) -> None:
        """Телефон не по шаблону — ошибка 2 с самим телефоном."""
        assert make_order(phone=phone).get_errors() == [(2, phone)]

    def test_multiple_errors(self) -> None:
        """Несколько ошибок в одном заказе возвращаются все."""
        errors = make_order(address="", phone="+invalid").get_errors()
        assert len(errors) == 2
        assert (1, "no data") in errors
        assert (2, "+invalid") in errors


class TestProductAggregation:
    """Тесты агрегации продуктов."""

    def test_aggregation_with_counts(self) -> None:
        """Продукты с повторениями агрегируются правильно."""
        order = make_order(products="Молоко, Яблоки, Хлеб, Яблоки, Молоко")
        assert order.get_aggregated_products() == "Молоко x2, Яблоки x2, Хлеб"

    def test_aggregation_preserves_order(self) -> None:
        """Порядок первого появления сохраняется."""
        order = make_order(products="Сыр, Колбаса, Сыр, Макароны, Колбаса")
        assert order.get_aggregated_products() == "Сыр x2, Колбаса x2, Макароны"

    def test_single_items(self) -> None:
        """Уникальные продукты выводятся без xN."""
        order = make_order(products="Молоко, Хлеб, Сыр")
        assert order.get_aggregated_products() == "Молоко, Хлеб, Сыр"

    def test_same_product_many_times(self) -> None:
        """Один продукт несколько раз сворачивается в одну позицию."""
        assert make_order(products="Сыр, Сыр, Сыр").get_aggregated_products() == "Сыр x3"

    def test_empty_products(self) -> None:
        """Пустой набор продуктов даёт пустую строку."""
        assert make_order(products="").get_aggregated_products() == ""


class TestAddressParts:
    """Тесты разбора адреса."""

    def test_address_without_country(self) -> None:
        """Адрес без страны форматируется правильно."""
        order = make_order(
            address="Россия. Московская область. Москва. улица Пушкина"
        )
        assert order.get_address_without_country() == (
            "Московская область. Москва. улица Пушкина"
        )

    def test_country_extraction(self) -> None:
        """Страна извлекается корректно."""
        order = make_order(address="Франция. Иль-де-Франс. Париж. Шанз-Элизе")
        assert order.get_country() == "Франция"

    def test_empty_address_parts(self) -> None:
        """Для пустого адреса страна и адрес без страны пустые."""
        order = make_order(address="")
        assert order.get_country() == ""
        assert order.get_address_without_country() == ""


class TestSortKey:
    """Тесты ключа сортировки."""

    def test_russia_before_other_countries(self) -> None:
        """Россия идёт раньше любой другой страны."""
        russia = make_order(address="Россия. Область. Город. Улица")
        austria = make_order(address="Австрия. Область. Город. Улица")
        assert russia.get_sort_key() < austria.get_sort_key()

    def test_russia_names_are_equal(self) -> None:
        """«Россия» и «Российская Федерация» сортируются как одна страна."""
        short = make_order(address="Россия. Область. Город. Улица", priority="LOW")
        full = make_order(
            address="Российская Федерация. Область. Город. Улица", priority="LOW"
        )
        assert short.get_sort_key() == full.get_sort_key()

    def test_priority_order(self) -> None:
        """Приоритеты упорядочены от MAX до LOW."""
        keys = [make_order(priority=p).get_sort_key() for p in ("MAX", "MIDDLE", "LOW")]
        assert keys == sorted(keys)

    def test_unknown_priority_goes_last(self) -> None:
        """Неизвестный приоритет уходит после LOW."""
        low = make_order(priority="LOW").get_sort_key()
        unknown = make_order(priority="WTF").get_sort_key()
        assert unknown > low


class TestOrderProcessor:
    """Тесты процессора заказов."""

    def test_full_processing(self, tmp_path: Path) -> None:
        """Полный цикл обработки соответствует примеру из задания."""
        valid, invalid = run_processor(tmp_path, SAMPLE_ORDERS)
        assert "\n".join(invalid) == EXPECTED_INVALID
        assert "\n".join(valid) == EXPECTED_VALID

    def test_priority_sorting_inside_country(self, tmp_path: Path) -> None:
        """Внутри каждой страны заказы идут от MAX до LOW."""
        content = "\n".join(
            [
                make_line("1", "Франция", "LOW"),
                make_line("2", "Франция", "MAX"),
                make_line("3", "Германия", "MIDDLE"),
                make_line("4", "Германия", "LOW"),
                make_line("5", "Россия", "LOW"),
                make_line("6", "Россия", "MAX"),
            ]
        )
        valid, _ = run_processor(tmp_path, content)
        assert [line.split(";")[0] for line in valid] == ["6", "5", "3", "4", "2", "1"]

    def test_both_russia_names_are_mixed(self, tmp_path: Path) -> None:
        """«Россия» и «Российская Федерация» сортируются вместе по приоритету."""
        content = "\n".join(
            [
                make_line("1", "Россия", "LOW"),
                make_line("2", "Австрия", "MAX"),
                make_line("3", "Российская Федерация", "MAX"),
                make_line("4", "Россия", "MIDDLE"),
            ]
        )
        valid, _ = run_processor(tmp_path, content)
        assert [line.split(";")[0] for line in valid] == ["3", "4", "1", "2"]

    def test_blank_and_broken_lines_are_skipped(self, tmp_path: Path) -> None:
        """Пустые строки и строки с неверным числом колонок пропускаются."""
        content = "\n".join(["", "битая;строка", make_line("1", "Россия", "MAX"), ""])
        valid, invalid = run_processor(tmp_path, content)
        assert len(valid) == 1
        assert invalid == []

    def test_no_invalid_orders(self, tmp_path: Path) -> None:
        """Без ошибок файл невалидных заказов создаётся пустым."""
        _, invalid = run_processor(tmp_path, make_line("1", "Россия", "MAX"))
        assert invalid == []
        assert (tmp_path / "non_valid_orders.txt").read_text(encoding="utf-8") == ""

    def test_empty_input(self, tmp_path: Path) -> None:
        """Пустой входной файл даёт два пустых файла."""
        valid, invalid = run_processor(tmp_path, "")
        assert valid == []
        assert invalid == []

    def test_reload_does_not_duplicate_orders(self, tmp_path: Path) -> None:
        """Повторная загрузка не накапливает заказы."""
        input_file = tmp_path / "orders.txt"
        input_file.write_text(make_line("1", "Россия", "MAX"), encoding="utf-8")
        processor = OrderProcessor(input_file)
        processor.load()
        processor.load()
        assert len(processor.orders) == 1


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """main читает orders.txt из текущей папки и создаёт оба файла."""
    (tmp_path / "orders.txt").write_text(SAMPLE_ORDERS, encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    main()

    valid = (tmp_path / "order_country.txt").read_text(encoding="utf-8").strip()
    invalid = (tmp_path / "non_valid_orders.txt").read_text(encoding="utf-8").strip()
    assert valid == EXPECTED_VALID
    assert invalid == EXPECTED_INVALID
