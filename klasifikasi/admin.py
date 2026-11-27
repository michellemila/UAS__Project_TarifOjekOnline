import csv

from django.contrib import admin, messages
from django.http import HttpResponse
from django.utils.html import format_html

from .ml import ModelBelumSiap, prediksi
from .models import PengetahuanAsisten, PercakapanAsisten, Prediksi

admin.site.site_header = "TarifOjol Admin"
admin.site.site_title = "TarifOjol Admin"
admin.site.index_title = "Kelola database TarifOjol"

WARNA = {"Murah": "#10B981", "Sedang": "#F59E0B", "Mahal": "#F43F5E"}


@admin.register(Prediksi)
class PrediksiAdmin(admin.ModelAdmin):
    list_display = ("dibuat", "jarak_km", "rating_driver", "lencana", "yakin", "sumber")
    list_filter = ("kategori", "sumber", "dibuat")
    date_hierarchy = "dibuat"
    list_per_page = 30
    actions = ["hitung_ulang", "ekspor_csv"]

    @admin.display(description="Kategori", ordering="kategori")
    def lencana(self, obj):
        return format_html(
            '<b style="color:#fff;background:{};padding:2px 10px;border-radius:99px">{}</b>',
            WARNA.get(obj.kategori, "#64748B"), obj.kategori,
        )

    @admin.display(description="Keyakinan")
    def yakin(self, obj):
        return f"{obj.keyakinan:.0f}%"

    def get_fields(self, request, obj=None):
        if obj is None:  # tambah baru: cukup isi jarak & rating, sisanya dihitung model
            return ("jarak_km", "rating_driver")
        return ("jarak_km", "rating_driver", "kategori", "prob_murah", "prob_sedang", "prob_mahal", "sumber", "dibuat")

    def get_readonly_fields(self, request, obj=None):
        return ("kategori", "prob_murah", "prob_sedang", "prob_mahal", "sumber", "dibuat") if obj else ()

    def _isi_prediksi(self, request, obj):
        try:
            h = prediksi(obj.jarak_km, obj.rating_driver)
        except ModelBelumSiap as galat:
            self.message_user(request, str(galat), messages.ERROR)
            return False
        p = h["peluang"]
        obj.kategori, obj.prob_murah, obj.prob_sedang, obj.prob_mahal = h["kategori"], p["Murah"], p["Sedang"], p["Mahal"]
        return True

    def save_model(self, request, obj, form, change):
        if not change:
            obj.sumber = "admin"
            if not self._isi_prediksi(request, obj):
                return
        super().save_model(request, obj, form, change)

    @admin.action(description="Hitung ulang kategori dengan model saat ini")
    def hitung_ulang(self, request, queryset):
        n = 0
        for obj in queryset:
            if self._isi_prediksi(request, obj):
                obj.save()
                n += 1
        self.message_user(request, f"{n} data dihitung ulang.")

    @admin.action(description="Ekspor terpilih ke CSV")
    def ekspor_csv(self, request, queryset):
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="riwayat_prediksi.csv"'
        w = csv.writer(resp)
        w.writerow(["waktu", "jarak_km", "rating_driver", "kategori", "murah_%", "sedang_%", "mahal_%", "sumber"])
        for o in queryset:
            w.writerow([o.dibuat.isoformat(), o.jarak_km, o.rating_driver, o.kategori,
                        round(o.prob_murah, 1), round(o.prob_sedang, 1), round(o.prob_mahal, 1), o.sumber])
        return resp


@admin.register(PengetahuanAsisten)
class PengetahuanAsistenAdmin(admin.ModelAdmin):
    list_display = ("judul", "kata_kunci", "aktif", "urutan")
    list_editable = ("aktif", "urutan")
    list_filter = ("aktif",)
    search_fields = ("judul", "kata_kunci", "jawaban")


@admin.register(PercakapanAsisten)
class PercakapanAsistenAdmin(admin.ModelAdmin):
    list_display = ("dibuat", "ringkas", "sumber", "sesi")
    list_filter = ("sumber", "dibuat")
    search_fields = ("pesan", "jawaban")
    date_hierarchy = "dibuat"
    readonly_fields = ("sesi", "pesan", "jawaban", "sumber", "prediksi", "dibuat")

    @admin.display(description="Pertanyaan")
    def ringkas(self, obj):
        return obj.pesan[:70]

    def has_add_permission(self, request):
        return False
