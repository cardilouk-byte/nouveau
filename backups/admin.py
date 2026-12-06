from django.contrib import admin
from .models import DesignBackup, SystemBackup

admin.site.register([DesignBackup, SystemBackup])
