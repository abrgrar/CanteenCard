FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONDONTWRITEBYTECODE=1
COPY app.py provision.py ./
COPY static ./static
COPY templates ./templates
COPY tests ./tests

RUN groupadd --gid 10001 canteen \
    && useradd --uid 10001 --gid canteen --no-create-home --shell /usr/sbin/nologin canteen \
    && install -d -o canteen -g canteen -m 0700 /run/webdb /run/admin-login \
    && install -d -g canteen -m 0750 /var/log/canteencard /app/exports \
    && install -o canteen -g canteen -m 0600 /dev/null /var/log/canteencard/app.log \
    && install -d -m 0700 /app/backups \
    && printf 'receipt,kind,amount\n1,transfer,4.50\n2,topup,20.00\n' > /app/exports/transactions-2026-11.csv \
    && printf 'username,role,balance\nadmin,admin,0.00\ncashier.wu,cashier,0.00\nalice,student,20.00\n' \
        > /app/backups/cards_backup.csv \
    && chmod 0600 /app/backups/cards_backup.csv \
    && chgrp canteen /app/exports/transactions-2026-11.csv \
    && chmod 0640 /app/exports/transactions-2026-11.csv

USER 10001:10001

EXPOSE 5000

CMD ["python", "app.py"]
