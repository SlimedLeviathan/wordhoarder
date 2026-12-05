from datetime import datetime
from types import SimpleNamespace

from django.test import TestCase
from rest_framework.test import APIClient

from .models import DayData


class DailyPhraseComponentTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        # The currentDay action currently falls through to IsAuthenticated in
        # DayDataViewSet.get_permissions(), so authenticate this test client.
        self.client.force_authenticate(
            user=SimpleNamespace(is_authenticated=True, pk=1)
        )
        self.url = "/models/dayData/currentDay/"
        self.today = datetime.now().date()

    def test_current_day_generates_and_saves_phrase(self):
        """A first request generates a phrase and persists today's DayData."""
        self.assertFalse(DayData.objects.filter(date=self.today).exists())

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(DayData.objects.filter(date=self.today).count(), 1)

        saved_day = DayData.objects.get(date=self.today)
        self.assertTrue(saved_day.phrase.strip())

        # The API response should be the serialized database record.
        self.assertEqual(response.data["id"], saved_day.id)
        self.assertEqual(response.data["date"], self.today.isoformat())
        self.assertEqual(response.data["phrase"], saved_day.phrase)

    def test_repeated_request_reuses_existing_daily_phrase(self):
        """A second request on the same day must not create another phrase."""
        first_response = self.client.get(self.url)

        self.assertEqual(first_response.status_code, 200)
        first_phrase = first_response.data["phrase"]
        first_day_id = first_response.data["id"]

        second_response = self.client.get(self.url)

        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(second_response.data["id"], first_day_id)
        self.assertEqual(second_response.data["phrase"], first_phrase)
        self.assertEqual(DayData.objects.filter(date=self.today).count(), 1)
