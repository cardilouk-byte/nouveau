from django import forms
from .models import Carnet, PageCarnet


class CarnetCouvertureForm(forms.ModelForm):
    class Meta:
        model = Carnet
        fields = ["titre_couverture", "sous_titre", "phrase_couverture",
                  "devise_impression", "photo_couverture", "classe", "annee"]


class PageCarnetForm(forms.ModelForm):
    class Meta:
        model = PageCarnet
        fields = ["type_page", "numero", "titre", "contenu"]
