from django.core.management.base import BaseCommand

from klasifikasi.assistant import DEFAULT_PENGETAHUAN
from klasifikasi.models import PengetahuanAsisten


class Command(BaseCommand):
    help = "Salin pengetahuan bawaan asisten AI ke database supaya bisa diedit di Django admin."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Timpa isi entri bawaan yang sudah ada.")

    def handle(self, *args, **opsi):
        baru = 0
        for urut, (judul, kunci, jawaban) in enumerate(DEFAULT_PENGETAHUAN, start=1):
            obj, dibuat = PengetahuanAsisten.objects.get_or_create(
                judul=judul, defaults={"kata_kunci": kunci, "jawaban": jawaban, "urutan": urut * 10},
            )
            if dibuat:
                baru += 1
            elif opsi["reset"]:
                obj.kata_kunci, obj.jawaban = kunci, jawaban
                obj.save()
        self.stdout.write(self.style.SUCCESS(f"Selesai. {baru} entri baru ditambahkan."))
