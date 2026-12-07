from services.blynk_service import get_incubator_data

data = get_incubator_data()

print("===== BLYNK DATA =====")

if data is None:
    print("LOI: get_incubator_data() khong tra ve du lieu")
else:
    for pin, value in data.items():
        print(f"{pin}: {value}")