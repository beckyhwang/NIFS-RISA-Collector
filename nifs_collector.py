import requests
import pandas as pd
from datetime import datetime
import time
import schedule
import re
from pathlib import Path

class NIFSDataCollector:
    def __init__(self, csv_path, data_folder):
        """NIFS RISA 데이터 수집기 초기화"""
        self.csv_path = csv_path
        self.data_folder = Path(data_folder)
        self.current_folder = self.data_folder / "current"
        self.history_folder = self.data_folder / "history"
        
        self.current_folder.mkdir(parents=True, exist_ok=True)
        self.history_folder.mkdir(parents=True, exist_ok=True)
        
        self.stations = pd.read_csv(csv_path, encoding='utf-8-sig')
        self.base_url = "https://www.nifs.go.kr/risa/getTodayList.risa"
        
        print(f"✅ 초기화 완료: {len(self.stations)}개 관측소")
        
    def get_all_station_data(self):
        """전체 관측소 데이터를 한번에 가져옵니다"""
        try:
            data = {'page_no': 1, 'book_sta_cde': ''}
            response = requests.post(self.base_url, data=data, timeout=15)
            
            if response.status_code == 200:
                return self.parse_html(response.text)
            return None
        except Exception as e:
            print(f"❌ API 오류: {str(e)}")
            return None
    
    def parse_html(self, html):
        """HTML에서 관측소 데이터를 추출합니다"""
        data_list = []
        
        # <tr> 태그 단위로 파싱
        rows = re.findall(r'<tr>.*?</tr>', html, re.DOTALL)
        
        for row in rows:
            # 관측소명 추출
            name_match = re.search(r'즐겨찾기.*?</span>&nbsp;([^<]+)</td>', row)
            
            if name_match:
                station_name = name_match.group(1).strip()
                
                # 수온 추출
                temp_match = re.search(r'([\d.]+)\s*℃', row)
                
                if temp_match:
                    temperature = float(temp_match.group(1))
                    data_list.append({
                        'station_name': station_name,
                        'temperature': temperature
                    })
                elif '점검 중' in row or '점검중' in row:
                    data_list.append({
                        'station_name': station_name,
                        'temperature': None
                    })
        
        return data_list
    
    def collect_all_data(self):
        """모든 관측소의 데이터를 수집합니다"""
        print(f"\n{'='*60}")
        print(f"🔄 데이터 수집 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        # API에서 전체 데이터 가져오기
        print("📡 API 호출 중...")
        api_data = self.get_all_station_data()
        
        if not api_data:
            print("❌ API에서 데이터를 가져올 수 없습니다.")
            return
        
        print(f"✅ API에서 {len(api_data)}개 관측소 데이터 수신")
        
        # API 데이터를 딕셔너리로 변환
        api_dict = {item['station_name']: item['temperature'] for item in api_data}
        
        collected_data = []
        
        for idx, row in self.stations.iterrows():
            station_name = row['관측소명'].strip()
            
            # API 데이터에서 수온 찾기
            temperature = api_dict.get(station_name)
            
            if temperature is not None:
                collected_data.append({
                    '수집시간': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    '관측소명': station_name,
                    '위도': row['위도'],
                    '경도': row['경도'],
                    '수온': temperature,
                    '담당기관': row['담당기관'],
                    '상태': '정상'
                })
                print(f"✅ {station_name}: {temperature}℃")
            else:
                collected_data.append({
                    '수집시간': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    '관측소명': station_name,
                    '위도': row['위도'],
                    '경도': row['경도'],
                    '수온': None,
                    '담당기관': row['담당기관'],
                    '상태': '점검중'
                })
                print(f"⚠️ {station_name}: 점검중")
        
        if collected_data:
            self.save_data(collected_data)
        
        print(f"{'='*60}")
        print(f"✅ 완료: {len(collected_data)}개 관측소")
        print(f"{'='*60}\n")
    
    def save_data(self, data_list):
        """수집된 데이터를 저장합니다"""
        df_new = pd.DataFrame(data_list)
        current_file = self.current_folder / "current_data.xlsx"
        
        if current_file.exists():
            df_old = pd.read_excel(current_file)
            self.add_to_history(df_old)
        
        df_new.to_excel(current_file, index=False, engine='openpyxl')
        print(f"💾 현재 데이터 저장: {current_file}")
    
    def add_to_history(self, df_old):
        """이전 데이터를 히스토리에 추가합니다"""
        year_month = datetime.now().strftime('%Y%m')
        history_file = self.history_folder / f"history_{year_month}.xlsx"
        
        if history_file.exists():
            df_history = pd.read_excel(history_file)
            df_combined = pd.concat([df_history, df_old], ignore_index=True)
        else:
            df_combined = df_old
        
        df_combined.to_excel(history_file, index=False, engine='openpyxl')
        print(f"📚 히스토리 저장: {history_file}")
    
    def run_scheduled(self, interval_minutes=60):
        """스케줄에 따라 주기적으로 데이터를 수집합니다"""
        print(f"\n🤖 자동 수집 시작 (주기: {interval_minutes}분)")
        print(f"📍 Ctrl+C로 종료\n")
        
        self.collect_all_data()
        schedule.every(interval_minutes).minutes.do(self.collect_all_data)
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n⏹️ 종료")

if __name__ == "__main__":
    CSV_PATH = r"C:\Users\lg\OneDrive\Desktop\NIFS_RISA\통영 인근 관측소 정리.csv"
    DATA_FOLDER = r"C:\Users\lg\OneDrive\Desktop\NIFS_RISA\data"
    INTERVAL_MINUTES = 60
    
    collector = NIFSDataCollector(CSV_PATH, DATA_FOLDER)
    collector.run_scheduled(interval_minutes=INTERVAL_MINUTES)