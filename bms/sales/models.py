from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from inventory.models import Product
import uuid
from django.conf import settings

class Sale(models.Model):
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('mobile_money', 'Mobile Money'),
        ('bank_transfer', 'Bank Transfer'),
    )
    
    STATUS_CHOICES = (
        ('completed', 'Completed'),
        ('refunded', 'Refunded'),
        ('pending', 'Pending'),
    )
    
    number = models.CharField(max_length=20, unique=True, default=uuid.uuid4)
    cashier = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='sales', null=True, blank=True)
    customer_name = models.CharField(max_length=255, blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    change = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Sale #{self.number}"

    def save(self, *args, **kwargs):
        # Calculate change if paid amount is provided
        if self.paid and self.total:
            self.change = max(0, self.paid - self.total)
        super().save(*args, **kwargs)

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

    def save(self, *args, **kwargs):
        # Calculate line total before saving
        discount_amount = (self.unit_price * self.quantity) * (self.discount_pct / 100)
        taxable_amount = (self.unit_price * self.quantity) - discount_amount
        tax_amount = taxable_amount * (self.tax_pct / 100)
        self.line_total = taxable_amount + tax_amount
        super().save(*args, **kwargs)