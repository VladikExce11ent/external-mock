from faker import Faker
import csv
import random

fake = Faker()

def generate_phone():
    """Генерирует номер телефона из 11 цифр (начинается с 7)"""
    return '7' + ''.join(str(random.randint(0, 9)) for _ in range(10))

def generate_user(i):
    # 5% пользователей с плохими данными
    if random.random() < 0.1:
        return {
            'username': fake.user_name() + str(i),
            'password': f"PassQwerty{i:04d}",
            'email': 'invalid-email',  # без @ → ошибка 400
            'phone': '123',            # короткий → ошибка 400
            'first_name': fake.first_name(),
            'last_name': fake.last_name()
        }
    else:
        return {
            'username': fake.user_name() + str(i),
            'password': f"PassQwerty{i:04d}",
            'email': fake.email(),
            'phone': generate_phone(),
            'first_name': fake.first_name(),
            'last_name': fake.last_name()
        }

# Генерация пользователей
users = [generate_user(i) for i in range(2000)]

# Сохранение в CSV
with open('users.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['username', 'password', 'email', 'phone', 'first_name', 'last_name'])
    writer.writeheader()
    writer.writerows(users)

print("Создан файл users.csv")
print(f"Всего пользователей: {len(users)}")
print(f"   - Валидных: ~{len(users) - int(len(users) * 0.1)}")
print(f"   - Невалидных: ~{int(len(users) * 0.1)}")