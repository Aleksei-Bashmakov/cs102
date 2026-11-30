"""Обработка заказов продуктового онлайн-магазина.

Модуль читает файл заказов, валидирует их, сохраняет невалидные
и сортирует валидные по стране и приоритету доставки.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

PHONE_PATTERN = re.compile(r"\+[0-9]-[0-9]{3}-[0-9]{3}-[0-9]{2}-[0-9]{2}")
PRIORITY_ORDER = {"MAX": 0, "MIDDLE": 1, "LOW": 2}
UNKNOWN_PRIORITY_RANK = len(PRIORITY_ORDER)
RUSSIA_NAMES = frozenset({"россия", "российская федерация"})

FIELDS_COUNT = 6
ADDRESS_PARTS_COUNT = 4

ADDRESS_ERROR = 1
PHONE_ERROR = 2
NO_DATA = "no data"

ValidationError = tuple[int, str]


@dataclass(frozen=True)
class Order:
    """Заказ продуктового магазина."""

    number: str
    products: str
    full_name: str
    address: str
    phone: str
    priority: str

    @classmethod
    def from_line(cls, line: str) -> Order:
        """Создаёт заказ из строки файла (поля разделены точкой с запятой).

        Raises:
            ValueError: если в строке не 6 полей.
        """
        parts = [part.strip() for part in line.split(";")]
        if len(parts) != FIELDS_COUNT:
            raise ValueError(
                f"Ожидалось {FIELDS_COUNT} полей, получено {len(parts)}: {line!r}"
            )
        return cls(*parts)

    def get_errors(self) -> list[ValidationError]:
        """Возвращает список ошибок валидации в виде (тип ошибки, значение)."""
        errors: list[ValidationError] = []

        phone = self.phone.strip()
        if not phone:
            errors.append((PHONE_ERROR, NO_DATA))
        elif not PHONE_PATTERN.fullmatch(phone):
            errors.append((PHONE_ERROR, phone))

        address = self.address.strip()
        if not address:
            errors.append((ADDRESS_ERROR, NO_DATA))
        elif not self._has_valid_address_structure():
            errors.append((ADDRESS_ERROR, address))

        return errors

    def is_valid(self) -> bool:
        """Проверяет, что в заказе нет ошибок."""
        return not self.get_errors()

    def get_country(self) -> str:
        """Возвращает страну из адреса (пустая строка, если адреса нет)."""
        parts = self._address_parts()
        return parts[0] if parts else ""

    def get_address_without_country(self) -> str:
        """Возвращает адрес в формате «Регион. Город. Улица»."""
        return ". ".join(self._address_parts()[1:])

    def get_aggregated_products(self) -> str:
        """Агрегирует продукты с подсчётом количества.

        Порядок первого появления продукта сохраняется,
        количество 1 не выводится.
        """
        items = [item.strip() for item in self.products.split(",") if item.strip()]
        counts = Counter(items)
        return ", ".join(
            f"{name} x{count}" if count > 1 else name
            for name, count in counts.items()
        )

    def get_sort_key(self) -> tuple[int, str, int]:
        """Ключ сортировки: Россия первой, дальше страны по алфавиту, затем приоритет."""
        country = self.get_country().lower()
        is_russia = country in RUSSIA_NAMES
        priority_rank = PRIORITY_ORDER.get(self.priority.strip(), UNKNOWN_PRIORITY_RANK)
        if is_russia:
            return (0, "", priority_rank)
        return (1, country, priority_rank)

    def to_output_line(self) -> str:
        """Формирует строку для файла order_country.txt."""
        return ";".join(
            [
                self.number,
                self.get_aggregated_products(),
                self.full_name,
                self.get_address_without_country(),
                self.phone,
                self.priority,
            ]
        )

    def _address_parts(self) -> list[str]:
        """Делит адрес на страну, регион, город и улицу.

        Делим по «. » не больше чем на 4 части, поэтому точки внутри
        улицы («ул. Пушкина») ничего не ломают.
        """
        address = self.address.strip()
        if not address:
            return []
        return [part.strip() for part in address.split(". ", ADDRESS_PARTS_COUNT - 1)]

    def _has_valid_address_structure(self) -> bool:
        """Проверяет, что в адресе ровно 4 непустые части."""
        parts = self._address_parts()
        return len(parts) == ADDRESS_PARTS_COUNT and all(parts)


def write_lines(path: str | Path, lines: list[str]) -> None:
    """Записывает строки в файл (пустой список даёт пустой файл)."""
    text = "\n".join(lines) + ("\n" if lines else "")
    Path(path).write_text(text, encoding="utf-8")


class OrderProcessor:
    """Процессор заказов: чтение, валидация, сохранение."""

    def __init__(self, input_path: str | Path) -> None:
        self.input_path = Path(input_path)
        self.orders: list[Order] = []

    def load(self) -> None:
        """Загружает заказы из файла, пропуская пустые и битые строки."""
        self.orders.clear()
        with self.input_path.open(encoding="utf-8") as file:
            for raw_line in file:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    self.orders.append(Order.from_line(line))
                except ValueError:
                    continue

    def get_invalid_lines(self) -> list[str]:
        """Возвращает строки для non_valid_orders.txt."""
        return [
            f"{order.number};{error_type};{value}"
            for order in self.orders
            for error_type, value in order.get_errors()
        ]

    def get_valid_sorted_orders(self) -> list[Order]:
        """Возвращает валидные заказы, отсортированные по стране и приоритету."""
        valid = [order for order in self.orders if order.is_valid()]
        return sorted(valid, key=Order.get_sort_key)

    def process(
        self,
        valid_output: str | Path = "order_country.txt",
        invalid_output: str | Path = "non_valid_orders.txt",
    ) -> None:
        """Обрабатывает заказы и сохраняет результаты в файлы."""
        self.load()
        write_lines(invalid_output, self.get_invalid_lines())
        write_lines(
            valid_output,
            [order.to_output_line() for order in self.get_valid_sorted_orders()],
        )


def main() -> None:
    """Точка входа."""
    OrderProcessor("orders.txt").process()


if __name__ == "__main__":
    main()
