# Hetzner Server Manager

🚀 Швидке управління серверами Hetzner Cloud через снапшоти

## Концепція

Якщо вам потрібен сервер не постійно, а час від часу (наприклад, для тестування, розробки чи демо), платити за постійно працюючий сервер невигідно. 

**Рішення:**
1. 📝 Налаштуйте сервер один раз з усіма потрібними програмами
2. 📸 Створіть снапшот (повну копію диска)
3. 🗑️ Видаліть сервер
4. 💰 Платіть тільки за зберігання снапшота (~€0.0119/GB/місяць)
5. ⚡ Коли потрібен сервер - піднімайте його за 30 секунд з того ж снапшота
6. 🔒 Зберігайте ті ж IP адреси (через Primary IP)
7. 🔄 Повторюйте процес скільки завгодно

**Економія:** Замість €5.11/міс за постійно працюючий cpx11, ви платите:
- ~€0.02/міс за снапшот (1.5 GB)
- ~€0.01/міс за Primary IP
- ~€0.007/год коли сервер працює

Якщо використовуєте сервер 10 годин на місяць = **€0.10/міс замість €5.11/міс** 💸

## Можливості

- ✅ Створення сервера з снапшота за 30 секунд
- ✅ Використання збережених Primary IP адрес
- ✅ Вибір локації (Ashburn, Nuremberg, Helsinki, тощо)
- ✅ Автоматичне очікування готовності сервера
- ✅ Створення нових снапшотів
- ✅ Видалення серверів
- ✅ Інтерактивний та CLI режими
- ✅ Керування через параметри командного рядка

## Швидкий старт

### 1. Встановлення

```bash
git clone <repository>
cd hetzner-api
pip install -r requirements.txt
```

### 2. Налаштування

Створіть файл `.env`:

```bash
HETZNER_API_TOKEN=ваш_токен_з_hetzner_cloud_console
```

Отримати токен: [Hetzner Cloud Console](https://console.hetzner.cloud/) → Security → API Tokens

### 3. Використання

#### Перегляд ресурсів

```bash
# Список снапшотів
python create_server_from_snapshot.py --list-snapshots

# Список серверів
python create_server_from_snapshot.py --list-servers

# Primary IP адреси
python create_server_from_snapshot.py --list-ips

# Доступні локації
python create_server_from_snapshot.py --list-locations
```

#### Створення сервера

**Інтерактивний режим** (з питаннями):
```bash
python create_server_from_snapshot.py
```

**CLI режим** (автоматично):
```bash
# Базове створення
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name my-server \
  --location ash \
  --type cpx11 \
  --yes

# З використанням Primary IP (щоб зберегти ту ж IP адресу)
# Спочатку дізнайтеся ID ваших Primary IP:
# python create_server_from_snapshot.py --list-ips
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name vpn-server \
  --location ash \
  --ipv4 PRIMARY_IPV4_ID \
  --ipv6 PRIMARY_IPV6_ID \
  --yes
```

#### Управління серверами

```bash
# Створити снапшот
python create_server_from_snapshot.py --create-snapshot SERVER_ID --snapshot-name "backup-DATE"

# Вимкнути сервер
python create_server_from_snapshot.py --poweroff SERVER_ID

# Видалити сервер
python create_server_from_snapshot.py --delete SERVER_ID --yes
```

### Швидкий запуск однією командою

**Підготовка (один раз):**
```bash
# 1. Дізнайтеся ID вашого снапшота
python create_server_from_snapshot.py --list-snapshots

# 2. Дізнайтеся ID ваших Primary IP (якщо хочете зберегти IP адресу)
python create_server_from_snapshot.py --list-ips
# Запишіть ID з виводу, наприклад: ID: PRIMARY_IPV4_ID для IPv4
```

**Створити сервер:**
```bash
# З Primary IP (зберігає ту ж IP адресу)
python create_server_from_snapshot.py \
--snapshot SNAPSHOT_ID \
--name vpn-server \
--location ash \
--ipv4 PRIMARY_IPV4_ID \
--ipv6 PRIMARY_IPV6_ID \
--type cpx11 \
--yes

# Або без Primary IP (отримає нову IP адресу)
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name vpn-server \
  --location ash \
  --yes

# Після завершення з'явиться IP для підключення:
# ssh root@EXAMPLE_IP
```

**🚀 Найшвидший спосіб (режим шаблону):**
```bash
# Створити за назвою снапшота (автоматично використає вільні Primary IP)
python create_server_from_snapshot.py --template TEMPLATE_NAME --yes

# Видалити (автоматично використає збережений ID)
python create_server_from_snapshot.py --delete --yes
```

**Видалити сервер:**
```bash
# Без ID - використає збережений з останнього створення
python create_server_from_snapshot.py --delete --yes

# Або за конкретним ID
python create_server_from_snapshot.py --delete SERVER_ID --yes

# Подивитися всі сервери
python create_server_from_snapshot.py --list-servers
```

**Повний цикл (bash скрипт):**
```bash
#!/bin/bash
# Створити сервер
SERVER_OUTPUT=$(python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name temp-server \
  --ipv4 PRIMARY_IPV4_ID \
  --yes 2>&1)

# Витягти ID та IP
SERVER_ID=$(echo "$SERVER_OUTPUT" | grep "ID:" | grep -o '[0-9]*' | head -1)
SERVER_IP=$(echo "$SERVER_OUTPUT" | grep "IPv4:" | awk '{print $2}')

echo "Сервер створено: ID=$SERVER_ID, IP=$SERVER_IP"

# Працювати з сервером
ssh root@$SERVER_IP "echo 'Hello from server'"

# Видалити після роботи
python create_server_from_snapshot.py --delete $SERVER_ID --yes
```

## Робочий процес (Workflow)

### Початкова підготовка

1. **Створіть сервер через веб-інтерфейс Hetzner**
   - Оберіть потрібну ОС (Ubuntu, Debian, тощо)
   - Встановіть програми, налаштуйте конфігурацію
   - Налаштуйте Primary IP (щоб зберегти адресу)

2. **Створіть снапшот**
   ```bash
   python create_server_from_snapshot.py --create-snapshot SERVER_ID --snapshot-name "production-ready"
   ```

3. **Видаліть сервер**
   ```bash
   python create_server_from_snapshot.py --delete SERVER_ID --yes
   ```

### Щоденне використання

**Швидкий старт:**
```bash
# Підняти сервер (30 секунд) - одна команда
python create_server_from_snapshot.py --snapshot 336629902 --name my-server --ipv4 107882190 --ipv6 107882191 --yes
python create_server_from_snapshot.py --snapshot SNAPSHOT_ID --name my-server --ipv4 PRIMARY_IPV4_ID --ipv6 PRIMARY_IPV6_ID --yes

# Після роботи - видалити (замініть SERVER_ID на фактичний ID з виводу вище)
python create_server_from_snapshot.py --delete SERVER_ID --yes
```

**Детальний процес:**
```bash
# 1. Підняти сервер
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name temp-server \
  --ipv4 PRIMARY_IPV4_ID \
  --ipv6 PRIMARY_IPV6_ID \
  --yes

# 2. Працювати з сервером (IP буде показано у виводі)
ssh root@EXAMPLE_IP

# 3. Після роботи - видалити
python create_server_from_snapshot.py --delete SERVER_ID --yes
```

## Параметри командного рядка

```
Створення сервера:
  --snapshot, -s ID        ID або назва снапшоту
  --name, -n NAME         Назва нового сервера
  --type, -t TYPE         Тип сервера (за замовчуванням: cpx11)
  --location, -l LOC      Локація (за замовчуванням: ash)
  --ipv4 ID               ID Primary IPv4 (опціонально, для збереження IP)
  --ipv6 ID               ID Primary IPv6 (опціонально, для збереження IP)

Перегляд:
  --list-servers          Список серверів
  --list-snapshots        Список снапшотів
  --list-ips              Primary IP адреси (для отримання ID)
  --list-locations        Доступні локації

Управління:
  --delete ID             Видалити сервер
  --create-snapshot ID    Створити снапшот
  --snapshot-name NAME    Назва снапшоту
  --poweroff ID           Вимкнути сервер

Опції:
  --yes, -y               Підтвердити автоматично
```

## Типи серверів

⚠️ **Примітка:** Старі типи cx11, cx21, cx31 застаріли. Використовуйте cpx-серію.

| Тип   | vCPU | RAM   | Диск    | Ціна/год  | Ціна/міс |
|-------|------|-------|---------|-----------|----------|
| cpx11 | 2    | 2 GB  | 40 GB   | €0.0069   | €5.11    |
| cpx21 | 3    | 4 GB  | 80 GB   | €0.0139   | €10.27   |
| cpx31 | 4    | 8 GB  | 160 GB  | €0.0278   | €20.54   |
| cpx41 | 8    | 16 GB | 240 GB  | €0.0556   | €41.08   |
| cpx51 | 16   | 32 GB | 360 GB  | €0.1111   | €82.16   |

## Локації

| Код  | Місто         | Країна  | Network Zone |
|------|---------------|---------|--------------|
| ash  | Ashburn       | USA     | us-east      |
| hil  | Hillsboro     | USA     | us-west      |
| nbg1 | Nuremberg     | Germany | eu-central   |
| fsn1 | Falkenstein   | Germany | eu-central   |
| hel1 | Helsinki      | Finland | eu-central   |

## Використання як Python модуль

```python
from create_server_from_snapshot import HetznerServerManager
import os

# Завантажити токен
os.environ['HETZNER_API_TOKEN'] = 'your_token'

manager = HetznerServerManager(os.getenv('HETZNER_API_TOKEN'))

# Створити сервер
result = manager.create_server_from_snapshot(
  snapshot_id=SNAPSHOT_ID,
    server_name="my-server",
    server_type="cpx11",
    location="ash",
  primary_ipv4_id=PRIMARY_IPV4_ID,
  primary_ipv6_id=PRIMARY_IPV6_ID
)

server_id = result["server"]["id"]

# Очікувати готовності
server = manager.wait_for_server(server_id)
print(f"IP: {server['public_net']['ipv4']['ip']}")

# Видалити після використання
manager.delete_server(server_id)
```

## FAQ

**Q: Як дізнатися ID Primary IP?**  
A: Запустіть `python create_server_from_snapshot.py --list-ips`. У виводі буде показано всі Primary IP з їх ID. Наприклад: `EXAMPLE_IP - Ashburn, VA 🟢 Вільний (ID: PRIMARY_IPV4_ID)`. Використовуйте цей ID у параметрі `--ipv4 PRIMARY_IPV4_ID`.

**Q: Навіщо потрібні Primary IP?**  
A: Primary IP дозволяють зберігати ту ж IP адресу при кожному створенні сервера. Без них кожен новий сервер отримує випадкову IP адресу. Це важливо для DNS, VPN, та інших сервісів де IP має бути незмінною.

**Q: Скільки коштує зберігання снапшота?**  
A: €0.0119/GB/місяць. Снапшот 1.5 GB ≈ €0.02/міс

**Q: Чи зберігаються дані при видаленні сервера?**  
A: Так, якщо є снапшот. Сервер видаляється, але снапшот залишається.

**Q: Чи можна використовувати ту ж IP адресу?**  
A: Так, через Primary IP. Створіть Primary IP один раз і використовуйте при кожному створенні сервера.

**Q: Скільки часу займає підняття сервера?**  
A: 20-40 секунд від запуску команди до готовності.

**Q: Чи можна автоматизувати процес?**  
A: Так, використовуйте CLI параметри з `--yes` для автоматичного підтвердження.

**Q: Помилка "server type X is deprecated"?**  
A: Використовуйте нові типи серверів серії CPX (cpx11, cpx21, тощо). Старі типи CX застаріли з грудня 2025.

## Безпека

⚠️ **Важливо:**
- Не комітьте файл `.env` у Git (він в `.gitignore`)
- API токен дає повний доступ до вашого акаунту Hetzner
- Root пароль показується тільки один раз при створенні сервера
- Використовуйте SSH ключі замість паролів

## Ліцензія

MIT
