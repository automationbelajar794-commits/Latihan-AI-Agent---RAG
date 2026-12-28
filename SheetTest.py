import gspread

gc = gspread.service_account(filename="kunci.json")
sheet = gc.open("Toko Skincare").sheet1

data = sheet.get_all_records()
print(data)