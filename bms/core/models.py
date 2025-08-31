   

# Create your models here.
from django.db import models
from django.conf import settings

class BusinessSettings(models.Model):
    name = models.CharField(max_length=255, default="My Business")
    logo = models.ImageField(upload_to='business/', blank=True, null=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    currency = models.CharField(max_length=10, default='$')
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    receipt_header = models.TextField(blank=True)
    receipt_footer = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Business Settings"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        if not self.pk and BusinessSettings.objects.exists():
            # Update the existing instance
            existing = BusinessSettings.objects.first()
            existing.name = self.name
            existing.logo = self.logo
            existing.address = self.address
            existing.phone = self.phone
            existing.email = self.email
            existing.currency = self.currency
            existing.tax_rate = self.tax_rate
            existing.receipt_header = self.receipt_header
            existing.receipt_footer = self.receipt_footer
            existing.save()
            return existing
        return super().save(*args, **kwargs)
    

    # core/models.py - Add this below your BusinessSettings model
from django.contrib.auth.models import User

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Administrator'),
        ('manager', 'Manager'),
        ('cashier', 'Cashier'),
        ('staff', 'Staff'),
    )
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='cashier')
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    @property
    def full_name(self):
        return f"{self.user.first_name} {self.user.last_name}".strip()