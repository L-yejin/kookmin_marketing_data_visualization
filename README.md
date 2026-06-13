# 핀테크 대시보드

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://kookmin-marketing-data-visualization.streamlit.app)

🔗 **라이브 데모: https://kookmin-marketing-data-visualization.streamlit.app**

2025년 핀테크 광고 데이터(109,500건)를 분석한 마케팅 의사결정용 Streamlit 대시보드입니다.
"측정 → 진단 → 결정" 프레임으로 구성했으며, 데이터에서 도출한 **핵심 인사이트 10선**(중요도 순)을 담았습니다.

> 본 데이터는 공개 가능한 **가상(예시) 데이터**입니다.

## 탭 구성
1. 💡 **인사이트 10선** — 중요도 순 핵심 결론 + 쉬운 설명·액션
2. 📊 **종합 성과** — KPI·전월대비(MoM)·효율 사분면·최적 조합
3. 📉 **퍼널 분석** — 클릭 이후 단계별 전환·최대 이탈·단계별 CPA
4. 🎯 **세그먼트 효율** — 채널·타겟·소재·목표·캠페인 랭킹·히트맵
5. 📅 **시즌 & 리텐션** — CPM 경쟁 분석·MoM·코호트 리텐션
6. 🧮 **예산 시뮬레이터** — 포화(체감수익) 반영 비선형 + 최적 배분 탐색

## 로컬 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```
브라우저에서 http://localhost:8501 로 접속됩니다.

## Streamlit Cloud 공개 URL 배포
이 저장소가 GitHub에 올라가 있으면:

1. https://share.streamlit.io 접속 → GitHub 로그인
2. **Create app → Deploy a public app from GitHub**
3. 아래와 같이 입력
   - **Repository:** `L-yejin/kookmin_marketing_data_visualization`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. **Deploy** 클릭 → 몇 분 후 `https://<앱이름>.streamlit.app` 공개 URL 발급

> 데이터(`data/fintech.csv.gz`, 약 3MB)가 저장소에 포함되어 별도 업로드 없이 바로 동작합니다.

## 데이터
원본 `핀테크_테이터분석.xlsx`(Sheet1, 17개 컬럼)을 압축 CSV(`data/fintech.csv.gz`)로 변환해 포함.
컬럼: date, channel, campaign_id, campaign_objective, ad_group, creative_format,
광고노출·광고클릭·광고비·앱설치·앱실행·회원가입·계좌개설·첫거래·반복사용·자동이체설정·추천완료
