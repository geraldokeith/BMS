'''
from .models import BusinessSettings

def business_settings(request):
    try:
        settings = BusinessSettings.objects.first()
        if not settings:
            settings = BusinessSettings.objects.create(name="Business Management System")
    except:
        settings = {"name": "Business Management System"}
    
    return {'business_settings': settings}
'''

from .models import BusinessSettings

def business_settings(request):
    try:
        settings = BusinessSettings.objects.first()
        if not settings:
            settings = BusinessSettings.objects.create(name="Business Management System")
    except:
        settings = {
            "name": "Business Management System",
            "currency": "UGX",
            "currency_symbol": "UGX",
            "tax_rate": 0
        }
    
    return {'business_settings': settings}