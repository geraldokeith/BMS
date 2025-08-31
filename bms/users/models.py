
from django.db import models
from django.contrib.auth.models import AbstractUser

class CustomUser(AbstractUser):
    user_name = models.CharField(max_length=40, null=True)
    def __str__(self):
        return f"{self.get_full_name()}"
 