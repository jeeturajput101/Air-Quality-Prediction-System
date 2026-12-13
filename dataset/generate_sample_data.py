"""Generate the bundled SAMPLE air-quality dataset.

IMPORTANT: this is synthetically generated demonstration data that mimics
realistic pollutant ranges — it is NOT live sensor data and NOT a real
monitoring feed. Replace with a real public dataset (e.g. UCI Air Quality,
CPCB, or a Kaggle air-pollution CSV) for research use.

Run:  python dataset/generate_sample_data.py
Output: dataset/air_quality.csv  (~130k daily rows, ~180 cities, 2 years)

Cities: all state/UT capitals plus major cities of every Indian state,
grouped below with per-state baseline pollution profiles. North-Indian
inland cities get higher PM baselines; coastal/North-Eastern/Hill cities
get lower ones, matching broad real-world patterns.
"""

import zlib

import numpy as np
import pandas as pd

# Pollution profile keys: pm25, pm10, no2, so2, co, o3, temp, hum
STATES = {
    # --- High pollution belt ---
    "Delhi":        dict(pm25=95,  pm10=180, no2=55, so2=18, co=2.4, o3=45, temp=26, hum=55,
                         cities=["New Delhi"]),
    "Uttar Pradesh":dict(pm25=85,  pm10=160, no2=50, so2=20, co=2.2, o3=42, temp=27, hum=60,
                         cities=["Lucknow","Kanpur","Varanasi","Agra","Prayagraj","Ghaziabad",
                                 "Noida","Meerut","Bareilly","Aligarh","Moradabad","Jhansi",
                                 "Gorakhpur","Saharanpur","Firozabad","Muzaffarnagar"]),
    "Bihar":        dict(pm25=90,  pm10=170, no2=48, so2=24, co=2.3, o3=38, temp=27, hum=62,
                         cities=["Patna","Gaya","Bhagalpur","Muzaffarpur","Darbhanga","Purnia"]),
    "Jharkhand":    dict(pm25=80,  pm10=150, no2=45, so2=20, co=2.0, o3=45, temp=26, hum=65,
                         cities=["Ranchi","Jamshedpur","Dhanbad","Bokaro","Hazaribagh"]),
    "West Bengal":  dict(pm25=75,  pm10=140, no2=45, so2=22, co=2.1, o3=42, temp=27, hum=68,
                         cities=["Kolkata","Howrah","Siliguri","Durgapur","Asansol","Malda","Kharagpur"]),
    "Odisha":       dict(pm25=70,  pm10=130, no2=42, so2=25, co=1.9, o3=44, temp=28, hum=66,
                         cities=["Bhubaneswar","Cuttack","Rourkela","Berhampur","Sambalpur","Puri"]),
    "Punjab":       dict(pm25=75,  pm10=140, no2=48, so2=16, co=2.2, o3=48, temp=26, hum=55,
                         cities=["Ludhiana","Amritsar","Jalandhar","Patiala","Bathinda","Mohali"]),
    "Haryana":      dict(pm25=80,  pm10=150, no2=50, so2=17, co=2.2, o3=46, temp=27, hum=52,
                         cities=["Gurugram","Faridabad","Panipat","Ambala","Hisar","Rohtak","Karnal"]),
    "Rajasthan":    dict(pm25=70,  pm10=140, no2=40, so2=15, co=1.8, o3=52, temp=29, hum=45,
                         cities=["Jaipur","Jodhpur","Udaipur","Kota","Ajmer","Bikaner","Jaisalmer","Bhilwara"]),
    "Madhya Pradesh":dict(pm25=65, pm10=120, no2=38, so2=14, co=1.6, o3=50, temp=27, hum=55,
                         cities=["Bhopal","Indore","Gwalior","Jabalpur","Ujjain","Sagar","Rewa","Satna"]),
    "Chhattisgarh": dict(pm25=60,  pm10=115, no2=36, so2=13, co=1.5, o3=52, temp=27, hum=60,
                         cities=["Raipur","Bhilai","Bilaspur","Korba","Durg","Rajnandgaon"]),
    "Gujarat":      dict(pm25=55,  pm10=105, no2=35, so2=12, co=1.5, o3=55, temp=29, hum=55,
                         cities=["Ahmedabad","Surat","Vadodara","Rajkot","Bhavnagar","Jamnagar",
                                 "Gandhinagar","Junagadh","Anand","Bharuch","Mehsana","Bhuj"]),
    "Maharashtra":  dict(pm25=55,  pm10=110, no2=38, so2=14, co=1.6, o3=50, temp=28, hum=58,
                         cities=["Mumbai","Pune","Nagpur","Nashik","Thane","Aurangabad","Solapur",
                                 "Kolhapur","Amravati","Nanded","Jalgaon","Akola","Latur","Dhule",
                                 "Ahmednagar","Ichalkaranji","Bhiwandi","Panvel","Satara","Wardha"]),
    # --- Moderate / coastal / southern belt ---
    "Karnataka":    dict(pm25=45,  pm10=85,  no2=30, so2=10, co=1.3, o3=55, temp=26, hum=62,
                         cities=["Bengaluru","Mysuru","Mangaluru","Hubballi","Belagavi","Kalaburagi",
                                 "Vijayapura","Shivamogga","Davanagere","Ballari","Udupi","Raichur"]),
    "Telangana":    dict(pm25=50,  pm10=95,  no2=34, so2=11, co=1.4, o3=53, temp=28, hum=55,
                         cities=["Hyderabad","Warangal","Nizamabad","Karimnagar","Khammam","Ramagundam"]),
    "Andhra Pradesh":dict(pm25=45, pm10=90,  no2=32, so2=10, co=1.3, o3=55, temp=29, hum=58,
                         cities=["Visakhapatnam","Vijayawada","Guntur","Nellore","Kurnool","Rajahmundry",
                                 "Tirupati","Anantapur","Eluru","Ongole","Kakinada","Vizianagaram"]),
    "Tamil Nadu":   dict(pm25=45,  pm10=85,  no2=32, so2=10, co=1.4, o3=55, temp=29, hum=62,
                         cities=["Chennai","Coimbatore","Madurai","Tiruchirappalli","Salem","Tirunelveli",
                                 "Erode","Vellore","Thanjavur","Dindigul","Thoothukudi","Karur","Tiruppur"]),
    "Kerala":       dict(pm25=32,  pm10=65,  no2=22, so2=8,  co=1.0, o3=60, temp=28, hum=75,
                         cities=["Thiruvananthapuram","Kochi","Kozhikode","Thrissur","Kollam","Palakkad",
                                 "Alappuzha","Kannur","Kottayam","Malappuram","Thrissur"]),
    "Goa":          dict(pm25=28,  pm10=55,  no2=20, so2=7,  co=0.9, o3=58, temp=29, hum=75,
                         cities=["Panaji","Margao","Mapusa","Vasco da Gama","Ponda"]),
    # --- North / hills / low pollution ---
    "Jammu & Kashmir":dict(pm25=45, pm10=85,  no2=28, so2=10, co=1.2, o3=50, temp=20, hum=60,
                         cities=["Srinagar","Jammu","Anantnag","Baramulla"]),
    "Himachal Pradesh":dict(pm25=38,pm10=70,  no2=25, so2=9,  co=1.1, o3=52, temp=18, hum=62,
                         cities=["Shimla","Dharamshala","Solan","Mandi","Kullu","Manali","Una","Palampur"]),
    "Uttarakhand":  dict(pm25=42,  pm10=80,  no2=27, so2=10, co=1.2, o3=50, temp=20, hum=65,
                         cities=["Dehradun","Haridwar","Roorkee","Nainital","Haldwani","Rishikesh",
                                 "Kashipur","Pithoragarh","Almora"]),
    "Ladakh":        dict(pm25=35,  pm10=65,  no2=20, so2=8,  co=0.9, o3=55, temp=12, hum=40,
                         cities=["Leh","Kargil"]),
    # --- North East ---
    "Assam":        dict(pm25=50,  pm10=95,  no2=30, so2=12, co=1.4, o3=50, temp=27, hum=75,
                         cities=["Guwahati","Silchar","Dibrugarh","Jorhat","Nagaon","Tinsukia","Tezpur"]),
    "Meghalaya":    dict(pm25=45,  pm10=85,  no2=26, so2=10, co=1.2, o3=52, temp=21, hum=80,
                         cities=["Shillong","Tura","Cherrapunji","Jowai","Baghmara"]),
    "Manipur":      dict(pm25=48,  pm10=90,  no2=28, so2=11, co=1.3, o3=50, temp=24, hum=75,
                         cities=["Imphal","Thoubal","Bishnupur","Churachandpur"]),
    "Mizoram":      dict(pm25=42,  pm10=80,  no2=24, so2=9,  co=1.1, o3=52, temp=23, hum=78,
                         cities=["Aizawl","Lunglei","Champhai","Saiha"]),
    "Nagaland":     dict(pm25=46,  pm10=88,  no2=27, so2=11, co=1.3, o3=51, temp=20, hum=75,
                         cities=["Kohima","Dimapur","Mokokchung","Tuensang","Mon"]),
    "Tripura":      dict(pm25=52,  pm10=100, no2=30, so2=12, co=1.4, o3=50, temp=26, hum=78,
                         cities=["Agartala","Udaipur","Dharmanagar","Kailasahar"]),
    "Arunachal Pradesh":dict(pm25=44,pm10=82, no2=25, so2=10, co=1.2, o3=52, temp=22, hum=78,
                         cities=["Itanagar","Naharlagun","Tawang","Pasighat","Ziro"]),
    # --- UTs ---
    "Chandigarh":   dict(pm25=70,  pm10=130, no2=45, so2=15, co=2.0, o3=48, temp=26, hum=55,
                         cities=["Chandigarh"]),
    "Puducherry":   dict(pm25=40,  pm10=75,  no2=28, so2=10, co=1.2, o3=56, temp=29, hum=70,
                         cities=["Puducherry","Karaikal","Mahe","Yanam"]),
    "Andaman & Nicobar":dict(pm25=25,pm10=50, no2=15, so2=6,  co=0.8, o3=60, temp=29, hum=78,
                         cities=["Port Blair","Diglipur","Havelock"]),
    "Dadra & Nagar Haveli and Daman & Diu":dict(pm25=45,pm10=85,no2=30,so2=11,co=1.3,o3=56,temp=29,hum=65,
                         cities=["Silvassa","Daman","Diu"]),
    "Lakshadweep":  dict(pm25=22,  pm10=45,  no2=12, so2=5,  co=0.7, o3=62, temp=30, hum=80,
                         cities=["Kavaratti","Agatti","Minicoy"]),
}


def city_jitter(name):
    """Deterministic per-city multiplier 0.85-1.15 from its name."""
    u = (zlib.crc32(name.encode()) % 1000) / 1000.0
    return 0.85 + 0.30 * u


def build_city_rows():
    cities = []
    for state, cfg in STATES.items():
        for city in cfg["cities"]:
            j = city_jitter(city)
            cities.append({
                "city": city, "state": state,
                "pm25": cfg["pm25"] * j, "pm10": cfg["pm10"] * j,
                "no2": cfg["no2"] * j, "so2": cfg["so2"] * j,
                "co": cfg["co"] * j, "o3": cfg["o3"] * (2 - j),
                "temperature": cfg["temp"], "humidity": cfg["hum"],
            })
    return cities


def main():
    cities = build_city_rows()
    print(f"Generating data for {len(cities)} cities...")

    rng = np.random.default_rng(42)
    dates = pd.date_range("2023-01-01", "2024-12-31", freq="D")

    base = {k: np.array([c[k] for c in cities], dtype=np.float64)
            for k in ["pm25", "pm10", "no2", "so2", "co", "o3"]}
    n = len(cities)

    header = "city,date,pm25,pm10,no2,so2,co,o3,temperature,humidity\n"
    out_path = "dataset/air_quality.csv"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header)
        city_names = [c["city"] for c in cities]
        temps = np.array([c["temperature"] for c in cities])
        hums = np.array([c["humidity"] for c in cities])
        for d in dates:
            doy = d.day_of_year
            seasonal = 1 + 0.35 * np.sin(2 * np.pi * (doy - 15) / 365)
            temp_seas = 6 * np.sin(2 * np.pi * (doy - 100) / 365)
            rows = []
            for i in range(n):
                rows.append(
                    f"{city_names[i]},{d:%Y-%m-%d},"
                    f"{max(2, base['pm25'][i]*seasonal + rng.normal(0,10)):.1f},"
                    f"{max(5, base['pm10'][i]*seasonal + rng.normal(0,18)):.1f},"
                    f"{max(2, base['no2'][i]*seasonal + rng.normal(0,7)):.1f},"
                    f"{max(1, cities[i]['so2'] + rng.normal(0,3)):.1f},"
                    f"{max(0.1, base['co'][i]*seasonal + rng.normal(0,0.35)):.2f},"
                    f"{max(5, cities[i]['o3'] - 10*seasonal + rng.normal(0,7)):.1f},"
                    f"{temps[i] + temp_seas + rng.normal(0,1.5):.1f},"
                    f"{min(95, max(20, hums[i] + rng.normal(0,7))):.1f}\n"
                )
            f.writelines(rows)
    total = len(dates) * n
    print(f"Wrote {total:,} rows ({len(cities)} cities x {len(dates)} days) to {out_path}")


if __name__ == "__main__":
    main()
