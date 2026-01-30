import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker("it_IT")

ROWS = 1_000_000
start_date = datetime(2024, 1, 1)
end_date = datetime(2025, 12, 31)
date_span = (end_date - start_date).days

data = {
    "name": [],
    "age": [],
    "grade": [],
    "address": [],
    "phone_number": [],
    "email": [],
    "enrollment_date": [],
}

for _ in range(ROWS):
    data["name"].append(f"{fake.first_name()} {fake.last_name()}")
    data["age"].append(random.randint(20, 35))
    data["grade"].append(random.randint(1, 12))
    data["address"].append(fake.street_address())
    data["phone_number"].append(fake.phone_number())
    data["email"].append(fake.email())
    data["enrollment_date"].append(
        (start_date + timedelta(days=random.randint(0, date_span))).strftime("%Y-%m-%d")
    )

df = pd.DataFrame(data)
df.to_csv("fake_data_1000k.csv", index=False)

print("✅ fake_data_1000k.csv created")
