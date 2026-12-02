import streamlit as st
import pandas as pd
import json
import re
import mimetypes
from google import genai
from google.genai import types


st.set_page_config(
    page_title="Korean Sentence Analyzer",
    page_icon="🇰🇷",
    layout="wide")

try:
    api_key = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)
except KeyError:
    st.error("⚠️ ไม่พบ GEMINI_API_KEY ในไฟล์ .streamlit/secrets.toml กรุณาตั้งค่าก่อนใช้งาน")
    st.stop()

with st.sidebar:
    st.title("แปลประโยคภาษาเกาหลี")
    st.info("จัดทำโดย กัญญ์ณัฐชา คุ้มโห้")
    st.markdown("---")
    
    speaker_gender = st.radio(
        "เพศของประธาน(สำหรับคำลงท้าย/สรรพนาม):",
        [
            "ผู้หญิง",
            "ผู้ชาย",
            "ไม่ระบุเพศ"
        ]
    )
    
    st.markdown("---")

    translation_style = st.selectbox(
        "ระดับภาษาในการแปล:",
        [
            "อัตโนมัติตามบริบท",
            "ธรรมชาติ / ทั่วไป (เหมาะกับบทสนทนาปัจจุบัน)",
            "สุภาพ / ทางการ (เหมาะกับข่าวหรือบทความ)",
            "กันเอง (ภาษาเพื่อน / ครอบครัว / เพื่อนสนิท)",
            "โบราณ / ซีรีส์ย้อนยุค (เพื่ออรรถรสในการแปล)",
        ]
    )


model_choice = st.radio(
    "เลือกโมเดล Gemini:",
    ["gemini-3.5-flash-lite"]
)


st.title("📝 한국어 번역 แปลภาษาเกาหลี จำแนกไวยากรณ์ และคำศัพท์")
st.markdown("วางบทความ เนื้อเพลง หรือบทสนทนา ระบบจะสรุป **บทแปลรวมทั้งย่อหน้า** ก่อน แล้วค่อย **ตัดแบ่งวิเคราะห์คำศัพท์และไวยากรณ์ทีละประโยค**")
st.caption("⚠️ หมายเหตุ: หากระบบขึ้นข้อความ Error ให้ลองกดปุ่ม start ใหม่อีกครั้ง")

if "uploader_key" not in st.session_state:
    st.session_state["uploader_key"] = 0

tab1, tab2 = st.tabs(["✍️ พิมพ์ / วางข้อความภาษาเกาหลี", "📁 อัปโหลดไฟล์ "])

request_contents = None

with tab1:
    korean_text = st.text_area(
        "วางข้อความภาษาเกาหลีที่ต้องการแปลและวิเคราะห์:",
        height=160,
        placeholder="ตัวอย่างยุคปัจจุบัน: 오늘 날씨가 정말 좋네요. 친구와 같이 한강공원에 가서 치킨을 먹을 거예요.\nตัวอย่างย้อนยุค: 이리 오너라! 네가 어찌하여 이곳에 왔느냐?"
    )
    
    if korean_text.strip():
        request_contents = f"""
        จงแปลภาพรวมของข้อความภาษาเกาหลีทั้งหมดนี้ให้สละสลวยต่อเนื่องกันก่อน 
        จากนั้นค่อยตัดแบ่งออกเป็น 'ทีละประโยค' (Sentence by Sentence) 
        โดยใช้สไตล์การแปล '{translation_style}' และให้ผู้พูดเป็น '{speaker_gender}' (ไม่ต้องใส่คำลงท้ายประโยค และไม่ต้องใส่คำอ่าน)
        พร้อมแปลคำศัพท์เรียงต่อเนื่องตามลำดับในประโยค และอธิบายไวยากรณ์พร้อมแต่งตัวอย่างประโยคเพิ่มเติม:
        
        ข้อความ:
        {korean_text}
        """

with tab2:
    st.markdown("อัปโหลดไฟล์ได้ทุกนามสกุล (เช่น `.csv`, `.txt`, `.pdf`, รูปภาพ `.jpg/.png`, ไฟล์เสียง ฯลฯ)")
    uploaded_file = st.file_uploader("เลือกไฟล์ที่ต้องการวิเคราะห์", key=f"uploader_{st.session_state['uploader_key']}")
    
    if uploaded_file is not None and not korean_text.strip():
        file_name = uploaded_file.name.lower()
        
        if file_name.endswith(".csv"):
            input_df = pd.read_csv(uploaded_file)
            st.write("ตัวอย่างข้อมูลในไฟล์ CSV:")
            st.dataframe(input_df.head(), use_container_width=True)
            
            target_col = st.selectbox("เลือกคอลัมน์ที่มีข้อความภาษาเกาหลี:", input_df.columns)
            sentences_list = input_df[target_col].dropna().head(30).tolist()
            request_contents = f"""
            จงแปลภาพรวมของรายการประโยคต่อไปนี้ให้ต่อเนื่องกันก่อน จากนั้นค่อยวิเคราะห์ที """