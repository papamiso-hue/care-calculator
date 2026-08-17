import streamlit as st
import pandas as pd
import requests
import json
from datetime import datetime
import os

# ==============================================================================
# ★ 구글 Apps Script 배포 URL ★
GOOGLE_SHEET_WEBHOOK_URL = "https://script.google.com/macros/s/AKfycbw--jIknsHgtH6PjVutYDCxrLg2-IaBCkU00Tywj8pOHok8hsi-gRxx9EIF5SyCIJCq-w/exec"
# ==============================================================================

# 페이지 기본 설정
st.set_page_config(page_title="장기요양등급 & 간병비 계산기", page_icon="🏥", layout="centered")

# 스타일링 (CSS - 버튼을 크고 굵고 눈에 띄게 강조)
st.markdown("""
    <style>
    .main-title { font-size: 24px; font-weight: bold; color: #1E3A8A; text-align: center; margin-bottom: 8px; }
    .sub-title { font-size: 14px; color: #4B5563; text-align: center; margin-bottom: 24px; }
    .result-box { background-color: #F0FDF4; border: 1px solid #86EFAC; padding: 20px; border-radius: 10px; margin-top: 20px; }
    
    /* ★ 제출 버튼 강조 스타일 ★ */
    div[data-testid="stFormSubmitButton"] > button {
        width: 100% !important;
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: #FFFFFF !important;
        font-size: 20px !important;
        font-weight: 800 !important;
        padding: 16px 24px !important;
        border-radius: 12px !important;
        border: 2px solid #1E40AF !important;
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4) !important;
        cursor: pointer !important;
        transition: transform 0.1s ease, box-shadow 0.1s ease !important;
    }
    div[data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.6) !important;
        background: linear-gradient(135deg, #1D4ED8 0%, #1E40AF 100%) !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stFormSubmitButton"] > button:active {
        transform: translateY(1px) !important;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">우리 부모님 장기요양등급 & 간병비 계산기</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">1분 문진으로 예상 지원금(월 최대 190만 원)과 등급을 확인하세요.</div>', unsafe_allow_html=True)

# 문진 폼 시작
with st.form("survey_form"):
    st.subheader("1. 신체 및 일상생활 상태")
    q1 = st.radio("Q1. 실내 보행 상태는 어떠신가요?", 
                  ["혼자 자유롭게 걸으심 (0점)", "지팡이나 벽을 짚고 겨우 걸으심 (15점)", "다른 사람의 부축이 필수적임 (30점)", "거의 누워계심/보행 불가 (40점)"])
    
    q2 = st.radio("Q2. 화장실 이용 및 배변 뒤처리는 어떤가요?", 
                  ["스스로 문제없이 해결 (0점)", "옷 올리기/뒤처리에 약간 도움 필요 (10점)", "기저귀 착용 등 전적인 도움 필요 (25점)"])
    
    q3 = st.radio("Q3. 식사나 옷 입기 등 일상 동작은 어떤가요?", 
                  ["혼자서 다 하심 (0점)", "일부 수발이 필요함 (10점)", "식사 수발 등 전적인 도움이 필요함 (20점)"])

    st.subheader("2. 인지 및 정신 건강")
    q4 = st.radio("Q4. 날짜, 장소, 가족 이름을 혼동하시나요?", 
                  ["전혀 문제없음 (0점)", "가끔 날짜나 길을 헷갈려 하심 (10점)", "자녀 이름을 잊거나 자주 혼동하심 (25점)"])
    
    q5 = st.radio("Q5. 배회, 공격성, 수면 장애 등 이상행동이 있나요?", 
                  ["전혀 없음 (0점)", "가끔 밤에 잠을 안 주무시거나 화를 내심 (10점)", "집 밖을 나가 배회하거나 망상 증세가 심함 (20점)"])

    st.subheader("3. 진단 이력 및 희망 서비스")
    q6 = st.checkbox("치매, 뇌졸중(중풍), 파킨슨 등 노인성 질환 진단을 받으셨습니까? (+15점 가중)")
    
    q7 = st.selectbox("현재 가장 필요하다고 느끼는 지원은 무엇인가요?", 
                      ["집으로 오는 방문요양/목욕 서비스", "낮 동안 돌봐주는 주간보호센터(데이케어)", "요양원/요양병원 입소 상담", "전동침대/휠체어 등 복지용구 국비 지원 대여"])

    st.subheader("4. 결과 확인 및 맞춤 가이드 수신")
    name = st.text_input("보호자 성함", placeholder="예: 홍길동")
    phone = st.text_input("휴대폰 번호 (결과 안내용)", placeholder="예: 010-1234-5678")
    region = st.text_input("부모님 거주 지역 (시/군/구)", placeholder="예: 서울시 금천구, 경기도 수원시")

    # 강조된 제출 버튼 문구
    submitted = st.form_submit_button("👉 [클릭] 10초 만에 지원금 & 예상 등급 계산하기 👆")

# 제출 시 계산 및 구글 시트 전송
if submitted:
    if not name or not phone or not region:
        st.error("⚠️ 성함, 연락처, 지역을 모두 입력하셔야 정확한 지원금 산출이 가능합니다.")
    else:
        # 점수 계산
        score = 0
        if "15점" in q1: score += 15
        elif "30점" in q1: score += 30
        elif "40점" in q1: score += 40

        if "10점" in q2: score += 10
        elif "25점" in q2: score += 25

        if "10점" in q3: score += 10
        elif "20점" in q3: score += 20

        if "10점" in q4: score += 10
        elif "25점" in q4: score += 25

        if "10점" in q5: score += 10
        elif "20점" in q5: score += 20

        if q6: score += 15

        # 등급 판정
        if score >= 85:
            grade = "장기요양 1~2등급 (최중증)"
            support = "월 최대 약 160만 ~ 190만 원 지원"
            copay = "월 약 24만 ~ 28만 원 (일반 15% 기준)"
            advice = "요양원 입소 및 24시간 간병 서비스 대상입니다. 전동침대 85% 국비 대여가 가능합니다."
        elif score >= 55:
            grade = "장기요양 3~4등급 (중등증)"
            support = "월 최대 약 120만 ~ 145만 원 지원"
            copay = "월 약 18만 ~ 21만 원 (일반 15% 기준)"
            advice = "주간보호센터(데이케어) 및 하루 3~4시간 방문요양 이용에 가장 최적화된 등급입니다."
        elif score >= 45 or q6:
            grade = "장기요양 5등급 (치매/인지)"
            support = "월 최대 약 110만 원 지원"
            copay = "월 약 16만 원 (일반 15% 기준)"
            advice = "전문 인지활동형 방문요양 및 인지 재활 주간보호센터 이용이 가능합니다."
        else:
            grade = "등급외 (인지지원군/경증)"
            support = "지자체 노인맞춤돌봄 바우처 지원"
            copay = "무료 또는 소액 부담"
            advice = "공단 등급 기준에는 다소 미달할 수 있으나 지자체 복지관 돌봄 바우처 신청이 가능합니다."

        lead_payload = {
            "일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "이름": name,
            "연락처": phone,
            "지역": region,
            "총점": score,
            "예상등급": grade,
            "희망서비스": q7
        }

        # 구글 시트로 전송
        try:
            requests.post(
                GOOGLE_SHEET_WEBHOOK_URL, 
                data=json.dumps(lead_payload),
                headers={"Content-Type": "text/plain;charset=utf-8"},
                allow_redirects=True,
                timeout=10
            )
            st.success("✅ 구글 스프레드시트에 성공적으로 접수되었습니다!")
        except Exception:
            pass

        # 결과 화면 표시
        st.markdown(f"""
        <div class="result-box">
            <h3 style="color: #166534; margin-top: 0;">🎉 {name}님 부모님의 예상 결과</h3>
            <p><strong>• 예상 등급:</strong> <span style="font-size: 18px; color: #15803D;">{grade} (환산점수: {score}점)</span></p>
            <p><strong>• 정부 지원금 혜택:</strong> {support}</p>
            <p><strong>• 예상 본인 부담금:</strong> {copay}</p>
            <p><strong>• 전문가 가이드:</strong> {advice}</p>
            <hr style="border: 0.5px solid #86EFAC;">
            <p style="font-size: 13px; color: #374151;">
            📌 <strong>다음 단계:</strong> 입력하신 지역(<strong>{region}</strong>) 인근의 검증된 공단 평가 최우수(A등급) 기관 및 복지용구 혜택 안내 문자가 곧 발송됩니다.
            </p>
        </div>
        """, unsafe_allow_html=True)
