from collections import UserDict
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable
import re
# Декоратор для обробки типових помилок введення користувача. 
# Він ловить різні винятки, які можуть виникнути при обробці команд, 
# і повертає зрозумілі повідомлення для користувача замість того, щоб дозволити програмі аварійно завершитися.
def input_error(func: Callable) -> Callable:
    """Обробляє типові помилки введення користувача."""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e) or "Некоректний ввід. Перевірте формат команди."
        except IndexError:
            return "Недостатньо аргументів. Перевірте формат команди."
        except KeyError as e:
            return f"Контакт '{e.args[0]}' не знайдено."
        except Exception as e:
            return f"Сталася помилка: {str(e)}"
    return inner
# Базовий клас для полів контакту. 
# Він зберігає значення поля та забезпечує базову функціональність, таку як перетворення в рядок та порівняння.
class Field:
    def __init__(self, value: str):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)

    def __eq__(self, other) -> bool:
        if isinstance(other, Field):
            return self.value == other.value
        return False
class Name(Field):
    pass
# Клас для телефонного номера. 
# Він очищує введене значення, залишаючи лише цифри, і перевіряє, що їх рівно 10 (для українських номерів без коду країни).
class Phone(Field):
    def __init__(self, value: str):
        cleaned = re.sub(r'\D', '', value)
        if len(cleaned) != 10:
            raise ValueError("Номер телефону має містити рівно 10 цифр")
        super().__init__(cleaned)
# Клас для дня народження. 
# Він перевіряє, що введене значення відповідає формату DD.MM.YYYY, 
# і зберігає його як строку та як об'єкт дати для подальших обчислень.
class Birthday(Field):
    def __init__(self, value: str):
        try:
            # Перевіряємо формат DD.MM.YYYY
            dt = datetime.strptime(value, "%d.%m.%Y")
            self.value = value
            self._date = dt.date()
        except ValueError:
            raise ValueError("Некоректний формат дати. Використовуйте DD.MM.YYYY")
# Клас для запису контакту. Він містить ім'я, список телефонів та необов'язковий день народження. 
# Він також надає методи для додавання, видалення та редагування телефонів, а також для додавання дня народження.
class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone: str) -> None:
        self.phones.append(Phone(phone))

    def remove_phone(self, phone: str) -> None:
        target = Phone(phone)
        if target in self.phones:
            self.phones.remove(target)
        else:
            raise ValueError(f"Номер {phone} не знайдено")

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        target = Phone(old_phone)
        if target not in self.phones:
            raise ValueError(f"Старий номер {old_phone} не знайдено")
        self.phones.remove(target)
        self.add_phone(new_phone)

    def find_phone(self, phone: str) -> Optional[Phone]:
        target = Phone(phone)
        try:
            return next(p for p in self.phones if p == target)
        except StopIteration:
            return None

    def add_birthday(self, birthday: str) -> None:
        """Додає або змінює дату народження."""
        self.birthday = Birthday(birthday)

    def __str__(self) -> str:
        phones = "; ".join(str(p) for p in self.phones) if self.phones else "немає"
        bday = f", день народження: {self.birthday}" if self.birthday else ""
        return f"Контакт: {self.name.value}, телефони: {phones}{bday}"
# Клас для адресної книги, який успадковується від UserDict. 
# Він зберігає записи контактів та надає методи для додавання, пошуку, 
# видалення контактів, а також для отримання списку найближчих днів народження. 
# Він також реалізує метод __str__ для зручного виведення всієї адресної книги у вигляді рядка.
class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Optional[Record]:
        return self.data.get(name)

    def delete(self, name: str) -> None:
        if name in self.data:
            del self.data[name]
        else:
            raise KeyError(f"Контакт '{name}' не знайдено")

    def get_upcoming_birthdays(self) -> List[Dict[str, str]]:
        """
        Повертає список контактів, яких потрібно привітати протягом наступних 7 днів.
        Якщо день народження припадає на вихідний — переносить привітання на понеділок.
        """
        today = datetime.today().date()
        upcoming = []

        for record in self.data.values():
            if not record.birthday:
                continue

            bday = record.birthday._date
            this_year_bday = bday.replace(year=today.year)

            # Якщо день народження вже минув цього року — дивимося на наступний
            if this_year_bday < today:
                this_year_bday = bday.replace(year=today.year + 1)

            delta = (this_year_bday - today).days

            if 0 <= delta <= 7:
                congrat_date = this_year_bday

                # Якщо субота → переносимо на понеділок (+2 дні)
                # Якщо неділя → переносимо на понеділок (+1 день)
                weekday = congrat_date.weekday()
                if weekday == 5:  # субота
                    congrat_date += timedelta(days=2)
                elif weekday == 6:  # неділя
                    congrat_date += timedelta(days=1)

                upcoming.append({
                    "name": record.name.value,
                    "birthday": congrat_date.strftime("%d.%m.%Y")
                })

        return sorted(upcoming, key=lambda x: datetime.strptime(x["birthday"], "%d.%m.%Y"))

    def __str__(self) -> str:
        if not self.data:
            return "Адресна книга порожня."
        lines = ["Контакти в адресній книзі:"]
        for record in sorted(self.data.values(), key=lambda r: r.name.value.lower()):
            lines.append(f"  {record}")
        return "\n".join(lines)
# Функція для додавання нового контакту або оновлення існуючого.
@input_error
def add_contact(args: List[str], book: AddressBook) -> str:
    if len(args) < 1:
        raise ValueError("Вкажіть ім'я контакту")
    name = args[0]
    phones = args[1:] if len(args) > 1 else []

    record = book.find(name)
    message = "Контакт оновлено."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Контакт додано."

    for phone in phones:
        record.add_phone(phone)

    return message
# Функція для зміни номера телефону у існуючому контакті. Вона перевіряє, чи існує контакт та старий номер, і замінює його на новий.
@input_error
def change_contact(args: List[str], book: AddressBook) -> str:
    if len(args) != 3:
        raise ValueError("Формат: change [ім'я] [старий телефон] [новий телефон]")
    name, old_phone, new_phone = args
    record = book.find(name)
    if not record:
        raise KeyError(name)
    record.edit_phone(old_phone, new_phone)
    return "Телефон оновлено."
# Функція для виведення інформації про конкретний контакт. Вона перевіряє, чи існує контакт, 
# і формує рядок з його інформацією для виведення користувачу.
@input_error
def show_phone(args: List[str], book: AddressBook) -> str:
    if len(args) != 1:
        raise ValueError("Формат: phone [ім'я]")
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError(name)
    return str(record)
# Функція для виведення всіх контактів у адресній книзі. Вона формує рядок з інформацією про всі контакти та їх телефони, а також дні народження, якщо вони вказані.
@input_error
def show_all(_: List[str], book: AddressBook) -> str:
    return str(book)
# Функція для додавання дня народження до контакту. Вона перевіряє, чи існує контакт, та додає або змінює його день народження.
@input_error
def add_birthday(args: List[str], book: AddressBook) -> str:
    if len(args) != 2:
        raise ValueError("Формат: add-birthday [ім'я] [DD.MM.YYYY]")
    name, date_str = args
    record = book.find(name)
    if not record:
        raise KeyError(name)
    record.add_birthday(date_str)
    return "День народження додано."
# Функція для виведення дня народження конкретного контакту. Вона перевіряє, чи існує контакт та чи має він вказаний день народження, і формує відповідне повідомлення для користувача.
@input_error
def show_birthday(args: List[str], book: AddressBook) -> str:
    if len(args) != 1:
        raise ValueError("Формат: show-birthday [ім'я]")
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError(name)
    if not record.birthday:
        return f"У {name} не вказано день народження."
    return f"День народження {name}: {record.birthday}"
# Функція для виведення найближчих днів народження. Вона отримує список контактів з днями народження, які припадають на наступні 7 днів, та формує відповідне повідомлення для користувача.
@input_error
def birthdays(_: List[str], book: AddressBook) -> str:
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "На найближчий тиждень немає днів народження."

    lines = ["Найближчі дні народження (7 днів):"]
    for item in upcoming:
        lines.append(f"  {item['name']} — привітати {item['birthday']}")
    return "\n".join(lines)
# Допоміжна функція для розбору введеної користувачем команди та її аргументів.
def parse_input(user_input: str) -> tuple[str, List[str]]:
    parts = user_input.strip().split()
    if not parts:
        return "", []
    command = parts[0].lower()
    args = parts[1:]
    return command, args
# Основна функція для запуску бота-помічника
# Вона ініціалізує адресну книгу, виводить інструкції для користувача та обробляє введені команди у циклі.
# Користувач може вводити команди для додавання контактів, зміни телефонів, перегляду інформації та керування днями народження.
def main():
    book = AddressBook()
    print("Ласкаво просимо до бота-помічника!")
    print("Доступні команди:")
    print("  add [ім'я] [телефон] ...")
    print("  change [ім'я] [старий] [новий]")
    print("  phone [ім'я]")
    print("  all")
    print("  add-birthday [ім'я] [DD.MM.YYYY]")
    print("  show-birthday [ім'я]")
    print("  birthdays")
    print("  hello / close / exit")

    handlers: Dict[str, Callable] = {
        "hello": lambda _: "How can I help you?",
        "add": add_contact,
        "change": change_contact,
        "phone": show_phone,
        "all": show_all,
        "add-birthday": add_birthday,
        "show-birthday": show_birthday,
        "birthdays": birthdays,
    }

    while True:
        user_input = input("Введіть команду: ").strip()
        if not user_input:
            continue

        command, args = parse_input(user_input)

        if command in ("close", "exit"):
            print("До побачення!")
            break

        handler = handlers.get(command)
        if handler:
            print(handler(args, book))
        else:
            print("Невідома команда. Спробуйте ще раз.")


if __name__ == "__main__":
    main()