import requests

url = "https://www.nifs.go.kr/risa/getTodayList.risa"
data = {'page_no': 62, 'book_sta_cde': ''}

response = requests.post(url, data=data)

print("Status Code:", response.status_code)
print("\n응답 내용 (처음 2000자):")
print(response.text[:2000])

with open('api_response.html', 'w', encoding='utf-8') as f:
    f.write(response.text)
print("\n전체 응답이 api_response.html 파일에 저장되었습니다.")