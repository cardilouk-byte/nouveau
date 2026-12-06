from django.contrib import admin
from .models import FraisAnnee, Paiement

admin.site.register([FraisAnnee, Paiement])
