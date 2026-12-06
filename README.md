# SMART SCHOOL ARCHIVE

Platfom jesyon, achiv ak analiz lekòl ann Ayiti (Django).

## Modil ki genyen kounye a
- **core** : Tablo bò (dashboard) ak statistik
- **eleves** : Dossye elèv yo
- **carnet** : Carnet scolaire dijital — kouvèti 3D, paj modifyab, enpresyon PDF, QR code verifikasyon

## Enstalasyon

    pip install -r requirements.txt
    python manage.py makemigrations
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

## Lops
- Kouvèti carnet la totalman modifyab (tit, deviz, logo, koulè, foto)
- Chak paj se yon objè: ajoute / modifye / efase / reòdone
- PDF ak WeasyPrint: sa w wè se sa k soti
- QR code pou verifye otantisite chak carnet
