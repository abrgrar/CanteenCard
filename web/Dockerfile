FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

RUN install -d -o 10001 -g 10001 -m 0700 /run/webdb /run/admin-login

# Log, export and backup folders, with one sample file in each.
RUN mkdir -p /var/log/canteencard /app/exports /app/backups \
    && touch /var/log/canteencard/app.log \
    && printf 'receipt,kind,amount\n1,transfer,4.50\n2,topup,20.00\n' > /app/exports/transactions-2026-11.csv \
    && printf 'username,role,balance\nadmin,admin,0.00\ncashier.wu,cashier,0.00\nalice,student,20.00\n' \
        > /app/backups/cards_backup.csv \
    && chmod -R 0777 /var/log/canteencard /app/backups

EXPOSE 5000

CMD ["python", "app.py"]
