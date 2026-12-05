from datetime import date

import requests


URL = "http://localhost:8000"
CURRENT_DAY_URL = URL + "/models/dayData/currentDay/"

first_response = requests.get(CURRENT_DAY_URL, timeout=10)

assert first_response.status_code == 200, (
    "Could not retrieve the current day's data. "
    f"Status: {first_response.status_code}; response: {first_response.text}"
)

first_day = first_response.json()

required_fields = {"id", "date", "phrase"}
assert required_fields.issubset(first_day.keys()), (
    "The current-day response is missing required fields. "
    f"Received: {list(first_day.keys())}"
)

assert first_day["id"] is not None, "The DayData response has no ID."
assert first_day["date"] == date.today().isoformat(), (
    "The API did not return today's DayData record. "
    f"Received date: {first_day['date']}"
)
assert isinstance(first_day["phrase"], str) and first_day["phrase"].strip(), (
    "The current day's phrase is missing or empty."
)

print("Current day's data was retrieved successfully.")
print("Phrase:", first_day["phrase"])

second_response = requests.get(CURRENT_DAY_URL, timeout=10)

assert second_response.status_code == 200, (
    "The second current-day request failed. "
    f"Status: {second_response.status_code}; response: {second_response.text}"
)

second_day = second_response.json()

assert second_day["id"] == first_day["id"], (
    "The second request returned a different DayData record."
)
assert second_day["date"] == first_day["date"], (
    "The date changed between consecutive current-day requests."
)
assert second_day["phrase"] == first_day["phrase"], (
    "The phrase changed between consecutive current-day requests."
)

print("Repeated request returned the same saved daily phrase.")
print("DayData Component Test Passed!")
