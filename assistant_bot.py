from collections import UserDict
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Callable

# Декоратор для обробки типових помилок введення, що можуть виникнути при роботі з командами бота.
# Він ловить різні типи помилок і повертає зрозуміле повідомлення замість того, щоб дозволити програмі аварійно завершитися.
def input_error(func: Callable) -> Callable:
    """Декоратор для обробки типових помилок введення."""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e) or "Некоректний формат. Перевірте введення."
        except IndexError:
            return "Недостатньо аргументів. Перевірте формат команди."
        except KeyError as e:
            return f"Контакт '{e.args[0] if e.args else 'невідомий'}' не знайдено."
        except Exception as e:
            return f"Помилка: {str(e)}"
    return inner

# Базовий клас для полів, що зберігають значення та можуть мати специфічні перевірки або форматування.
#  У цьому випадку він просто зберігає рядок, але може бути розширений для інших типів даних.
class Field:
    def __init__(self, value: str):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)

# Ім'я без особливих перевірок, просто зберігаємо рядок (можна додати перевірку на порожній рядок, якщо потрібно)
class Name(Field):
    pass

# Телефон з перевіркою, що містить лише цифри та має довжину 10 символів (для українських номерів без коду країни)
class Phone(Field):
    def __init__(self, value: str):
        cleaned = ''.join(c for c in value if c.isdigit())
        if len(cleaned) != 10:
            raise ValueError("Номер телефону має містити рівно 10 цифр")
        super().__init__(cleaned)

# День народження з перевіркою формату ДД.ММ.РРРР та збереженням як рядка та об'єкта date для зручності обчислень
class Birthday(Field):
    def __init__(self, value: str):
        try:
            dt = datetime.strptime(value, "%d.%m.%Y")
            self.value = value
            self._date: date = dt.date()
        except ValueError:
            raise ValueError("Некоректний формат дати. Використовуйте ДД.ММ.РРРР")

# Запис, що містить ім'я, список телефонів та необов'язковий день народження контакту 
class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone: str) -> None:
        self.phones.append(Phone(phone))

    def remove_phone(self, phone: str) -> None:
        cleaned = ''.join(c for c in phone if c.isdigit())
        for i, p in enumerate(self.phones):
            if p.value == cleaned:
                self.phones.pop(i)
                return
        raise ValueError(f"Номер {phone} не знайдено")

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        # Спочатку перевіряємо, чи новий номер валідний
        Phone(new_phone)  # кине ValueError, якщо невалідний

        cleaned_old = ''.join(c for c in old_phone if c.isdigit())
        for i, p in enumerate(self.phones):
            if p.value == cleaned_old:
                self.phones.pop(i)
                self.phones.insert(i, Phone(new_phone))
                return
        raise ValueError(f"Старий номер {old_phone} не знайдено")

    def find_phone(self, phone: str) -> Optional[Phone]:
        cleaned = ''.join(c for c in phone if c.isdigit())
        for p in self.phones:
            if p.value == cleaned:
                return p
        return None

    def add_birthday(self, birthday: str) -> None:
        self.birthday = Birthday(birthday)

    def __str__(self) -> str:
        phones_str = "; ".join(p.value for p in self.phones) if self.phones else "немає"
        bday_str = f", день народження: {self.birthday}" if self.birthday else ""
        return f"Контакт: {self.name.value}, телефони: {phones_str}{bday_str}"

# Адресна книга, що зберігає записи та надає функції для роботи з ними 
# Вона успадковується від UserDict, що дозволяє використовувати її як словник для зберігання записів за іменем контакту.
class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Optional[Record]:
        return self.data.get(name)

    def delete(self, name: str) -> None:
        self.data.pop(name, None)

    def get_upcoming_birthdays(self) -> List[Dict[str, str]]:
        today = date.today()
        upcoming = []

        for record in self.data.values():
            if not record.birthday:
                continue

            bday_this_year = record.birthday._date.replace(year=today.year)

            if bday_this_year < today:
                bday_this_year = record.birthday._date.replace(year=today.year + 1)

            days_until = (bday_this_year - today).days
            if 0 <= days_until <= 7:
                congrat_date = bday_this_year
                wd = congrat_date.weekday()
                if wd == 5:    # субота
                    congrat_date += timedelta(days=2)
                elif wd == 6:  # неділя
                    congrat_date += timedelta(days=1)

                upcoming.append({
                    "name": record.name.value,
                    "birthday": congrat_date.strftime("%d.%m.%Y")
                })

        return sorted(upcoming, key=lambda x: datetime.strptime(x["birthday"], "%d.%m.%Y"))

    def __str__(self) -> str:
        if not self.data:
            return "Адресна книга порожня."
        lines = [str(record) for record in sorted(self.data.values(),
                                                  key=lambda r: r.name.value.lower())]
        return "\n".join(lines)


# Команди бота та їх обробники з декоратором для обробки помилок введення
@input_error
def add_contact(args: List[str], book: AddressBook) -> str:
    if not args:
        raise ValueError("Вкажіть хоча б ім'я")
    name = args[0]
    phones = args[1:]

    record = book.find(name)
    if record is None:
        record = Record(name)
        book.add_record(record)
        msg = "Контакт додано."
    else:
        msg = "Контакт оновлено."

    for phone in phones:
        record.add_phone(phone)

    return msg

# Команда для зміни номера телефону: change [ім'я] [старий] [новий] - вона змінює вказаний старий номер телефону на новий для існуючого контакту.
@input_error
def change_contact(args: List[str], book: AddressBook) -> str:
    if len(args) != 3:
        raise ValueError("Формат: change [ім'я] [старий] [новий]")
    name, old_p, new_p = args
    record = book.find(name)
    if not record:
        raise KeyError(name)
    record.edit_phone(old_p, new_p)
    return "Телефон змінено."

# Команда для показу номерів телефону контакту: phone [ім'я] - вона показує всі номери телефону для вказаного контакту. 
# Якщо контакт не знайдено, повертає помилку.
@input_error
def show_phone(args: List[str], book: AddressBook) -> str:
    if not args:
        raise ValueError("Вкажіть ім'я")
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError(name)
    return str(record)

# Команда для показу всіх контактів: all
@input_error
def show_all(_: List[str], book: AddressBook) -> str:
    return str(book)

# Команда для додавання дня народження: add-birthday [ім'я] [ДД.ММ.РРРР] - вона додає день народження до існуючого контакту. 
# Якщо контакт не знайдено, повертає помилку.
@input_error
def add_birthday(args: List[str], book: AddressBook) -> str:
    if len(args) != 2:
        raise ValueError("Формат: add-birthday [ім'я] [ДД.ММ.РРРР]")
    name, dt_str = args
    record = book.find(name)
    if not record:
        raise KeyError(name)
    record.add_birthday(dt_str)
    return "День народження додано."

# Команда для показу дня народження контакту: show-birthday [ім'я] - вона показує день народження для вказаного контакту. 
# Якщо контакт не знайдено або день народження не вказано, повертає відповідне
@input_error
def show_birthday(args: List[str], book: AddressBook) -> str:
    if not args:
        raise ValueError("Вкажіть ім'я")
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError(name)
    if not record.birthday:
        return f"У {name} не вказано день народження."
    return f"День народження {name}: {record.birthday.value}"

# Команда для показу найближчих днів народження: birthdays - вона показує список контактів, у яких день народження припадає на найближчі 7 днів.
@input_error
def birthdays(_: List[str], book: AddressBook) -> str:
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "На найближчі 7 днів немає днів народження."

    lines = ["Найближчі дні народження:"]
    for item in upcoming:
        lines.append(f"  {item['name']} → привітати {item['birthday']}")
    return "\n".join(lines)

# Функція для парсингу введення користувача, яка розділяє команду та аргументи. 
# Вона повертає кортеж з командою та списком аргументів.
def parse_input(user_input: str) -> tuple[str, List[str]]:
    parts = user_input.strip().split()
    if not parts:
        return "", []
    cmd = parts[0].lower()
    args = parts[1:]
    return cmd, args

# Головна функція, яка запускає бота та обробляє введення користувача. 
# Вона виводить інструкції та використовує словник для зв'язування команд з їх обробниками. Бот працює в циклі, приймаючи команди, поки користувач не вийде.
def main():
    book = AddressBook()
    print("Ласкаво просимо до бота-помічника!")
    print("Команди:")
    print("  add [ім'я] [телефон1] [телефон2] ...")
    print("  change [ім'я] [старий] [новий]")
    print("  phone [ім'я]")
    print("  all")
    print("  add-birthday [ім'я] [ДД.ММ.РРРР]")
    print("  show-birthday [ім'я]")
    print("  birthdays")
    print("  hello / close / exit")

    handlers: Dict[str, Callable] = {
        "hello": lambda _: "Чим можу допомогти?",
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

# Запуск бота
if __name__ == "__main__":
    main()