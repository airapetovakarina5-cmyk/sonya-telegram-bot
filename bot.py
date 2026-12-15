
import os
import pandas as pd
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = "@interioriki"
FILE = "контент-план_обновленный.xlsx"

def publish_posts():
    df = pd.read_excel(FILE, sheet_name="контент-план")
    df["Дата и время"] = pd.to_datetime(df["Дата и время"])

    now = datetime.now(ZoneInfo("Europe/Tallinn")).replace(tzinfo=None)

    due = df[
        (df["Статус"] == "Запланировано") &
        (df["Дата и время"] <= now)
    ]

    if due.empty:
        print("Пока нет публикаций по расписанию.")
        return

    for index in due.index:
        post = df.loc[index]
        message = str(post["Текст поста"])

        if not message.strip() or message == "nan":
            print("Пропуск: пустой текст", post["ID"])
            continue

        try:
            response = requests.post(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                data={
                    "chat_id": CHANNEL,
                    "text": message
                },
                timeout=30
            )
            result = response.json()

            if not result.get("ok"):
                raise RuntimeError(result.get("description", "Ошибка Telegram"))

            message_id = result["result"]["message_id"]

            df.at[index, "Статус"] = "Опубликовано"
            df.at[index, "Ссылка на пост"] = (
                f"https://t.me/interioriki/{message_id}"
            )
            df.at[index, "Ошибка"] = ""

            df.to_excel(FILE, sheet_name="контент-план", index=False)

            print("Опубликовано:", post["ID"])

        except Exception as error:
            df.at[index, "Попытки"] = int(
                df.at[index, "Попытки"]
                if pd.notna(df.at[index, "Попытки"]) else 0
            ) + 1
            df.at[index, "Ошибка"] = str(error)
            df.to_excel(FILE, sheet_name="контент-план", index=False)
            print("Ошибка публикации:", error)

if __name__ == "__main__":
    publish_posts()
