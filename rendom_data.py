import json
import random
from datetime import datetime, timedelta

data = []

start_date = datetime(2026, 2, 1)
end_date = datetime(2026, 3, 31)

date_range = (end_date - start_date).days

for i in range(500):
    random_days = random.randint(0, date_range)
    random_time = timedelta(
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59)
    )

    random_datetime = start_date + timedelta(days=random_days) + random_time

    record = {
        "name": f"User {i+1}",
        "email": f"user{i+1}@example.com",
        "rating": random.randint(1, 5),
        "feedback": random.choice([
            "This is very good service",
            "Excellent experience",
            "Average service",
            "Could be better",
            "Highly recommended"
        ]),
        "submitted_at": random_datetime.strftime("%Y-%m-%d %I:%M %p")
    }

    data.append(record)

# Save file
with open("data.json", "w") as f:
    json.dump(data, f, indent=2)

print("✅ 500 records (Feb + March random dates) generated in data.json")