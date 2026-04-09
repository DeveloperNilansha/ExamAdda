from django.db import models
from django.utils import timezone
from datetime import timedelta
import random
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _

class EmailOTP(models.Model):
    email = models.EmailField()
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    @staticmethod
    def generate_code():
        return str(random.randint(100000, 999999))

    @staticmethod
    def create_otp(email: str):
        code = EmailOTP.generate_code()
        return EmailOTP.objects.create(
            email=email,
            code=code,
            expires_at=timezone.now() + timedelta(minutes=10)
        )

    def is_valid(self, code: str):
        return (not self.is_used) and (self.code == code) and (self.expires_at >= timezone.now())
