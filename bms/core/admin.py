from django.contrib import admin
from .models import BusinessSettings

@admin.register(BusinessSettings)
class BusinessSettings(admin.ModelAdmin):
    list_display = [
        'name'
    ]

# Register your models here.
