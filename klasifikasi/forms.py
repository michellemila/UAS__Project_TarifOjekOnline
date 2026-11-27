from django import forms

PESAN = {
    "required": "Isi kolom ini dulu.",
    "invalid": "Masukkan angka, contoh 8.5 (pakai titik).",
}


class PrediksiForm(forms.Form):
    jarak_km = forms.FloatField(
        label="Jarak perjalanan",
        min_value=0.5,
        max_value=600,
        initial=8,
        widget=forms.NumberInput(attrs={"step": "0.1", "inputmode": "decimal", "id": "id_jarak_km"}),
        error_messages={**PESAN, "min_value": "Jarak minimal 0,5 km.", "max_value": "Jarak maksimal 600 km."},
    )
    rating_driver = forms.FloatField(
        label="Rating driver",
        min_value=1,
        max_value=5,
        initial=4.5,
        widget=forms.NumberInput(attrs={"step": "0.1", "inputmode": "decimal", "id": "id_rating_driver"}),
        error_messages={**PESAN, "min_value": "Rating minimal 1.", "max_value": "Rating maksimal 5."},
    )
