from django.core.management.base import BaseCommand

from myapp.models import FieldRanking, University, UniversityField


class Command(BaseCommand):
    help = "Seeds clean academic fields and public university reference data."

    def handle(self, *args, **options):
        fields = [
            ("engineering", "Muhandislik", "Texnologiya", "Dasturiy ta'minot, qurilish, mexanika va muhandislik yo'nalishlari."),
            ("medicine", "Tibbiyot", "Tibbiyot", "Umumiy tibbiyot, stomatologiya, farmatsiya va sog'liqni saqlash."),
            ("business", "Biznes va iqtisodiyot", "Ijtimoiy fanlar", "Iqtisod, moliya, menejment va biznes."),
            ("law-humanities", "Huquq va gumanitar fanlar", "Ijtimoiy fanlar", "Huquq, tarix, tilshunoslik va siyosat."),
            ("natural-sciences", "Tabiiy fanlar", "Fan", "Matematika, fizika, kimyo, biologiya va atrof-muhit fanlari."),
        ]
        field_objects = {}
        for code, name, category, description in fields:
            field_objects[code], _ = UniversityField.objects.update_or_create(
                code=code,
                defaults={"name": name, "category": category, "description": description},
            )

        universities = [
            ("mit", "Massachusetts Institute of Technology", "AQSh", "Cambridge", "abroad", "Dunyo bo'yicha yetakchi", 62516, 3.9, 7.5, False, "MIT uchun moliyaviy yordam ko'pchilik hujjatlashmagan talabalar uchun mavjud.", 1540, 100, "Sehr darajasi", 7.5, 0.67, 1150, ["Computer Science", "Engineering", "Economics"], "Xususiy", 1861, "/images/universities/mit.jpg"),
            ("stanford", "Stanford University", "AQSh", "Stanford", "abroad", "Dunyo bo'yicha yetakchi", 62568, 3.9, 7.5, False, "Ehtiyojga asoslangan grantlar mavjud.", 1500, 100, "Sehr darajasi", 7.5, 4.1, 1700, ["Computer Science", "Medicine", "Business"], "Xususiy", 1885, "/images/universities/stanford.jpg"),
            ("harvard", "Harvard University", "AQSh", "Cambridge", "abroad", "Dunyo bo'yicha yetakchi", 59076, 3.9, 7.5, False, "Ehtiyojga qarab to'liq moliyaviy yordam.", 1500, 100, "Sehr darajasi", 7.5, 3.4, 1650, ["Law", "Medicine", "Economics"], "Xususiy", 1636, "/images/universities/harvard.jpg"),
            ("oxford", "University of Oxford", "Buyuk Britaniya", "Oxford", "abroad", "Dunyo bo'yicha yetakchi", 44290, 3.8, 7.5, True, "Reach Oxford, Weidenfeld-Hoffmann va Rhodes stipendiyalari.", 0, 100, "Sehr darajasi", 7.5, 17.5, 3350, ["Engineering", "Medicine", "Law"], "Jamoat", 1096, "/images/universities/oxford.jpg"),
            ("eth-zurich", "ETH Zurich", "Shveytsariya", "Zurich", "abroad", "Dunyo bo'yicha yetakchi", 1460, 3.8, 7.0, True, "Ko'pchilik magistratura dasturlarida milliy stipendiyalar mavjud.", 1400, 100, "Sehr darajasi", 7.0, 27.0, 4200, ["Engineering", "Computer Science", "Natural Sciences"], "Jamoat", 1855, "/images/universities/eth-zurich.jpg"),
            ("nus", "National University of Singapore", "Singapur", "Singapore", "abroad", "Dunyo bo'yicha yetakchi", 18000, 3.7, 6.5, True, "Merit va Global Merit stipendiyalari.", 1400, 0, "", 6.5, 5.0, 13000, ["Engineering", "Business", "Computing"], "Jamoat", 1905, "/images/universities/nus.jpg"),
            ("kaist", "KAIST", "Koreya Respublikasi", "Daejeon", "abroad", "Dunyo bo'yicha yetakchi", 8000, 3.7, 6.5, True, "Xalqaro talabalar uchun grant va stipendiya imkoniyatlari.", 1300, 90, "Sehr darajasi", 6.5, 20.0, 1200, ["Engineering", "Computer Science", "Science"], "Jamoat", 1971, "/images/universities/kaist.jpg"),
            ("wiut", "Westminster International University in Tashkent", "O'zbekiston", "Toshkent", "uz", "O'zbekistonda yetakchi", 6200, 3.0, 6.0, True, "Akademik merit grantlari va ichki yordam dasturlari.", 0, 80, "C1", 6.0, 25.0, 1800, ["Business", "Economics", "Law"], "Xususiy", 2002, "/images/universities/wiut.jpg"),
            ("inha-tashkent", "Inha University in Tashkent", "O'zbekiston", "Toshkent", "uz", "O'zbekistonda yetakchi", 5500, 3.0, 5.5, True, "Akademik va ijtimoiy ehtiyoj grantlari.", 0, 70, "B2", 5.5, 35.0, 2200, ["Engineering", "Computer Science", "Business"], "Xususiy", 2014, "/images/universities/inha-tashkent.jpg"),
            ("tuit", "Toshkent axborot texnologiyalari universiteti", "O'zbekiston", "Toshkent", "uz", "Milliy yetakchi", 2600, 2.5, 5.5, True, "Davlat grantlari va qisman stipendiyalar.", 0, 60, "B1", 5.5, 55.0, 5000, ["Computer Science", "Telecommunications", "Software Engineering"], "Davlat", 1955, "/images/universities/tuit.jpg"),
            ("tdiu", "Toshkent davlat iqtisodiyot universiteti", "O'zbekiston", "Toshkent", "uz", "Milliy yetakchi", 2300, 2.5, 5.5, True, "Davlat ta'lim grantlari.", 0, 60, "B1", 5.5, 50.0, 4200, ["Economics", "Finance", "Accounting"], "Davlat", 1931, "/images/universities/tdiu.jpg"),
            ("tdyui", "Toshkent davlat yuridik universiteti", "O'zbekiston", "Toshkent", "uz", "Milliy yetakchi", 2200, 2.5, 5.5, True, "Davlat grantlari.", 0, 60, "B1", 5.5, 45.0, 3000, ["Law", "Criminal Justice", "International Law"], "Davlat", 1918, "/images/universities/tdyui.jpg"),
            ("tma", "Toshkent tibbiyot akademiyasi", "O'zbekiston", "Toshkent", "uz", "Milliy yetakchi", 2400, 3.0, 5.5, True, "Davlat grantlari va imtiyozli to'lovlar.", 0, 60, "B1", 5.5, 35.0, 3500, ["General Medicine", "Dentistry", "Pharmacy"], "Davlat", 1919, "/images/universities/tma.jpg"),
            ("tdtu", "Toshkent davlat texnika universiteti", "O'zbekiston", "Toshkent", "uz", "Milliy yetakchi", 2400, 2.5, 5.5, True, "Davlat grantlari.", 0, 60, "B1", 5.5, 50.0, 4000, ["Mechanical Engineering", "Civil Engineering", "Energy"], "Davlat", 1926, "/images/universities/tdtu.jpg"),
        ]

        for item in universities:
            code, name, country, city, region, tier, tuition, gpa, ielts, scholarship, grant_details, sat, toefl, cefr, dummy, acceptance, intake, programs, ownership, founded, image = item
            uni, _ = University.objects.update_or_create(
                code=code,
                defaults={
                    "name": name, "country": country, "city": city, "region": region,
                    "ranking_tier": tier, "tuition_usd": tuition, "min_gpa": gpa,
                    "ielts_min": ielts, "scholarship_available": scholarship,
                    "scholarship_details": grant_details, "sat_min": sat,
                    "toefl_min": toefl, "cefr_min": cefr, "acceptance_rate": acceptance,
                    "annual_intake": intake, "programs": programs, "ownership": ownership,
                    "founded_year": founded, "campus_image": image,
                    "website": "",
                    "description": "",
                },
            )

        rankings = {
            "mit": ("engineering", 1), "stanford": ("engineering", 2), "harvard": ("business", 3),
            "oxford": ("law-humanities", 4), "eth-zurich": ("natural-sciences", 5),
            "nus": ("engineering", 6), "kaist": ("engineering", 7), "wiut": ("business", 1),
            "inha-tashkent": ("engineering", 2), "tuit": ("engineering", 3),
            "tdiu": ("business", 2), "tdyui": ("law-humanities", 1),
            "tma": ("medicine", 1), "tdtu": ("engineering", 4),
        }
        for university_code, (field_code, rank) in rankings.items():
            uni = University.objects.filter(code=university_code).first()
            field = field_objects.get(field_code)
            if uni and field:
                FieldRanking.objects.update_or_create(
                    university=uni,
                    field=field,
                    defaults={"rank": rank, "source": "Yo'lchi reference ranking", "year": 2026},
                )

        self.stdout.write(self.style.SUCCESS("Seeded 5 fields and 14 public universities."))
