from django.contrib import admin
from .models import Ecole, AnneeAcademique, Classe, Carnet, PageCarnet

admin.site.register([Ecole, AnneeAcademique, Classe, Carnet, PageCarnet])
