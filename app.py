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
tab1, tab2 = st.tabs(["✍️ พิมพ์ / วางข้อความภาษาเกาหลี", "📁 อัปโหลดไฟล์ "
])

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
    
    if uploaded_file is not None:
        file_name = uploaded_file.name.lower()
        
        if file_name.endswith(".csv"):
            input_df = pd.read_csv(uploaded_file)
            st.write("ตัวอย่างข้อมูลในไฟล์ CSV:")
            st.dataframe(input_df.head(), use_container_width=True)
            
            target_col = st.selectbox("เลือกคอลัมน์ที่มีข้อความภาษาเกาหลี:", input_df.columns)
            sentences_list = input_df[target_col].dropna().head(30).tolist()
            request_contents = f"""
            จงแปลภาพรวมของรายการประโยคต่อไปนี้ให้ต่อเนื่องกันก่อน จากนั้นค่อยวิเคราะห์ทีละประโยค
            (สไตล์การแปล: {translation_style}, เพศของผู้พูด: {speaker_gender}, ไม่ต้องใส่คำลงท้ายประโยค และไม่ต้องใส่คำอ่าน):
            {sentences_list}
            """
        else:
            st.info(f"📎 แนบไฟล์สำเร็จ: **{uploaded_file.name}** ({uploaded_file.size / 1024:.1f} KB)")
            file_bytes = uploaded_file.getvalue()
            
            mime_type = uploaded_file.type
            if not mime_type:
                guessed_type, _ = mimetypes.guess_type(uploaded_file.name)
                mime_type = guessed_type if guessed_type else "text/plain"
            
            if mime_type.startswith("image/"):
                st.image(file_bytes, caption="ภาพที่อัปโหลด", width=350)
                
            prompt_for_file = f"""
            จงอ่านและดึงข้อความภาษาเกาหลีทั้งหมดที่ปรากฏในไฟล์แนบนี้ 
            แล้วแปลภาพรวมทั้งหมดให้สละสลวยต่อเนื่องกันก่อน 
            จากนั้นค่อยตัดแบ่งออกเป็น 'ทีละประโยค' (Sentence by Sentence) 
            โดยใช้สไตล์การแปล '{translation_style}' และให้ผู้พูดเป็น '{speaker_gender}' (ไม่ต้องใส่คำลงท้ายประโยค และไม่ต้องใส่คำอ่าน)
            พร้อมแปลคำศัพท์เรียงต่อเนื่องตามลำดับในประโยค และอธิบายไวยากรณ์พร้อมแต่งตัวอย่างประโยคเพิ่มเติม
            """
            
            request_contents = [
                types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                prompt_for_file
            ]


if st.button("🚀start🚀", type="primary", use_container_width=True):
    if not request_contents:
       has_other_lang = re.search(r'[^\uAC00-\uD7A3\u1100-\u11FF\u3130-\u318F\uA960-\uA97F\uD7B0-\uD7FF0-9\s\W_]', korean_text) if korean_text.strip() else False
    has_korean = re.search(r'[\uAC00-\uD7A3\u1100-\u11FF\u3130-\u318F]', korean_text) if korean_text.strip() else False

    if not request_contents:
        st.warning("⚠️ กรุณาวางข้อความภาษาเกาหลี หรืออัปโหลดไฟล์ก่อนกดปุ่ม")
    elif korean_text.strip() and (has_other_lang or not has_korean):
        st.warning("⚠️ กรุณาใส่ข้อมูลเป็นภาษาเกาหลี")
    else:
        with st.spinner("🤖 Gemini กำลังเรียบเรียง และวิเคราะห์ทีละประโยค..\n.잠시만 기다려 주세요 ( ･ิ ͜ʖ ･ิ)"):
            try:
                ... 
   
   
                system_instruction = f"""
                คุณคือครูสอนภาษาเกาหลีผู้เชี่ยวชาญสำหรับคนไทย
                หน้าที่ของคุณคือรับข้อความหรือไฟล์ที่มีภาษาเกาหลี แล้วทำการแปลภาพรวมทั้งบทความให้ต่อเนื่องสละสลวยก่อน จากนั้นจึงแบ่งออกเป็น 'ทีละประโยค' ตามลำดับ
                
                กฎการแปลและการวิเคราะห์:
                1. **ไม่ต้องใส่คำอ่าน (Romanization/คำอ่านไทย) ในทุกส่วน**
                2. **ไม่ต้องใส่คำลงท้ายประโยคทุกชนิด** (ไม่ต้องใช้ ครับ, ค่ะ, นะคะ, นะครับ, จ้ะ, ขอรับ, เจ้าค่ะ ท้ายประโยค ให้จบประโยคด้วยคำกริยา คำนาม หรือคำคุณศัพท์ห้วนๆ)
                3. เพศของผู้พูดคือ: "{speaker_gender}" (ให้เลือกใช้สรรพนามแทนตัวผู้พูดให้ตรงเพศ เช่น ผู้ชายใช้ "ผม" ผู้หญิงใช้ "ฉัน")
                4. สไตล์การแปลที่เลือกคือ: "{translation_style}"
                5. **กรณีภาษาโบราณ / ซีรีส์ย้อนยุค (ซากึก):** หากข้อความต้นฉบับมีรูปประโยคหรือไวยากรณ์โบราณ (เช่น -느냐, -소, -오, -하오, -거라, -너라, -사옵니다, -지 말입니다 หรือคำศัพท์โบราณอย่าง 그대, 자네, 이놈, 어찌하여) หรือผู้ใช้เลือกสไตล์โบราณ ให้แปลโดยใช้สรรพนามแบบไทยโบราณ ได้แก่:
                   - แทนตัวผู้พูดว่า "ข้า" (หรือ "กระหม่อม/หม่อมฉัน" หากเป็นราชสำนัก)
                   - แทนคู่สนทนาว่า "เอ็ง" หรือ "เจ้า" (หากพูดกับผู้ที่ต่ำกว่าหรือเสมอกัน) หรือ "ท่าน" (หากยกย่อง)
                   - จบประโยคแบบโบราณโดยไม่มีคำลงท้าย (เช่น "...มาทำไมรึ", "...จงไปซะ")
                6. **รูปแบบการแสดงคำศัพท์ (`vocabulary`):** 
                   - ให้ดึงเฉพาะคำศัพท์หลัก (คำนาม, คำกริยา, คำคุณศัพท์, คำวิเศษณ์ ฯลฯ) เรียงตามลำดับที่ปรากฏในประโยค 
                   - **ตัดคำชี้ (Particles) ออกทั้งหมด** (เช่น 은/는, 이/가, 을/를, 에, 에서, 도, 만, 로/으로, 와/과 ฯลฯ ไม่ต้องนำมาแสดงในรายการคำศัพท์)
                   - แสดงในรูปแบบ `คำศัพท์ = ความหมาย` และ **ขึ้นบรรทัดใหม่ด้วย `  \n` ในแต่ละคำ** (เช่น "저 = ฉัน  \n아침 = ตอนเช้า  \n일찍 = แต่เช้า / เร็ว  \n일어납니다 = ตื่น")
                   - **ห้ามแยกประกอบคำทักทาย คำเชื่อม และสำนวน:** หากพบคำทักทายสำเร็จรูป (เช่น 안녕하세요, 감사합니다, 죄송합니다), คำเชื่อมประโยค (เช่น 그리고, 그런데, 하지만, 그래서, 그다음에) หรือสำนวน/วลีตายตัว ให้ยกมาแปลทั้งคำเต็มๆ เลย ห้ามแยกเป็นรากศัพท์หรือแยกย่อยส่วนประกอบเด็ดขาด
                7. **รูปแบบการอธิบายไวยากรณ์ (`grammar`):** 
                   7. **รูปแบบการอธิบายไวยากรณ์ (`grammar`):** 
                   - อธิบายไวยากรณ์และตัวชี้ที่พบในประโยคอย่างละเอียดที่สุดเหมือนตำราไวยากรณ์สำหรับผู้เริ่มต้น
                   - **สำหรับไวยากรณ์ทั่วไป (เช่น การผันกริยา/คุณศัพท์/คำเชื่อม/ลงท้ายประโยค):** ต้องระบุให้ครบทั้ง 3 ส่วนนี้เสมอ:
                     1) **ประเภทของคำที่ใช้ร่วม:** ระบุชัดเจนว่าใช้ต่อท้ายคำประเภทใด (เช่น คำกริยา, คำคุณศัพท์, คำนาม หรือใช้ได้ทั้งกริยาและคุณศัพท์)
                     2) **เงื่อนไขและการผันรูป:** อธิบายละเอียดว่าใช้รูปไหนเมื่อไหร่ (เช่น เช็กตัวสะกด: ใช้ -ㅂ니다 (พีอึบ) ต่อท้ายรากศัพท์ที่ไม่มีตัวสะกด เช่น 가다 → 갑니다 และใช้ -습니다 ต่อท้ายรากศัพท์ที่มีตัวสะกด เช่น 먹다 → 먹습니다 รวมถึงกฎการตัดตัวสะกด ㄹ ออกก่อนเติม ㅂ니다 เช่น 살다 → 삽니다)
                     3) **ความหมายและระดับภาษา:** ระบุความหมายและระดับความสุภาพ (เช่น ระดับสุภาพทางการ, สุภาพทั่วไป, กันเอง)
                   - **สำหรับตัวชี้ (Particles) เช่น 은/는, 이/가, 을/를, 에, 에서, 도, 만, 로/으로, 와/과, 에게/한테 ฯลฯ:** ต้องระบุให้ครบทั้ง 3 ส่วนนี้เสมอ:
                     1) **ประเภทของตัวชี้และหน้าที่:** (เช่น ตัวชี้หัวเรื่อง, ตัวชี้ประธาน, ตัวชี้กรรม, ตัวชี้สถานที่/ทิศทาง) และใช้ต่อท้ายคำประเภทใด (เช่น ใช้ต่อท้ายคำนามหรือสรรพนามเท่านั้น)
                     2) **เงื่อนไขการเลือกใช้:** อธิบายชัดเจนว่าตัวไหนใช้กับคำนามที่มีตัวสะกด และตัวไหนใช้กับคำนามที่ไม่มีตัวสะกด (เช่น ใช้ 은 กับคำนามที่มีตัวสะกด และใช้ 는 กับคำนามที่ไม่มีตัวสะกด)
                     3) **ข้อควรระวังหรือความแตกต่างเพิ่มเติม** (ถ้ามี)
                   - **ตัวอย่างประโยคเพิ่มเติม:** ต้องแต่งตัวอย่างประโยคภาษาเกาหลีใหม่พร้อมคำแปลภาษาไทย (ไม่มีคำลงท้าย) อย่างน้อย 2 ตัวอย่างต่อไวยากรณ์แต่ละตัว (ให้มีทั้งตัวอย่างแบบมีตัวสะกดและไม่มีตัวสะกด)
                   - **บังคับขึ้นบรรทัดใหม่ด้วย `\\n` ทุกครั้งก่อนขึ้นคำว่า "ตัวอย่าง:" และทุกครั้งที่ขึ้นไวยากรณ์ตัวใหม่** (เช่น "• ไวยากรณ์ -ㅂ니다 / -습니다 : ไวยากรณ์ลงท้ายประโยคบอกเล่าแบบสุภาพทางการ (High Polite Level) ใช้ต่อท้ายรากคำกริยาและคำคุณศัพท์ โดยมีเงื่อนไขคือ ใช้ -ㅂ니다 (พยัญชนะ ㅂ) ต่อท้ายรากศัพท์ที่ไม่มีตัวสะกด (เช่น 가다 → 갑니다), ใช้ -습니다 ต่อท้ายรากศัพท์ที่มีตัวสะกด (เช่น 먹다 → 먹습니다) และหากรากศัพท์ลงท้ายด้วยตัวสะกด ㄹ ให้ตัด ㄹ ออกก่อนแล้วเติม -ㅂ니다 (เช่น 살다 → 삽니다)\\nตัวอย่าง: 저는 학교에 갑니다 = ฉันไปโรงเรียน\\nตัวอย่าง: 저는 책을 읽습니다 = ฉันอ่านหนังสือ\\n• ตัวชี้ 은/는 : ...")
                {{
                    "full_translation": "คำแปลภาษาไทยแบบรวมทั้งบทความ/ย่อหน้า ที่ร้อยเรียงให้อ่านเข้าใจภาพรวมอย่างต่อเนื่องและสละสลวย (ไม่มีคำลงท้าย)",
                    "sentences": [
                        {{
                            "sentence_no": "ลำดับที่ของประโยค (เช่น ประโยคที่ 1)",
                            "korean_sentence": "ประโยคภาษาเกาหลีต้นฉบับ",
                            "thai_translation": "คำแปลภาษาไทยของประโยคนี้ (ไม่มีคำลงท้าย)",
                            "vocabulary": "คำศัพท์เรียงต่อเนื่องตามลำดับในประโยค เช่น คำที่1 (ความหมาย) → คำที่2 (ความหมาย) → คำที่3 (ความหมาย)",
                            "grammar": "อธิบายไวยากรณ์ที่พบ + ตัวอย่างประโยคเพิ่มเติมพร้อมคำแปล (ขึ้นบรรทัดใหม่ด้วย \\n ในแต่ละจุด)"
                        }}
                    ]
                }}
                """
                
                response = client.models.generate_content(
                    model=model_choice,
                    contents=request_contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        temperature=0.25,
                    ),
                )
                
                result_data = json.loads(response.text, strict=False)
                full_trans = result_data.get("full_translation", "")
                result_df = pd.DataFrame(result_data.get("sentences", []))
                
                st.session_state["full_translation"] = full_trans
                st.session_state["sentence_df"] = result_df
                st.session_state["full_translation"] = full_trans
                st.session_state["sentence_df"] = result_df
                
                # ถ้ามีการอัปโหลดไฟล์ไว้ ให้บวก key เพิ่มเพื่อลบไฟล์เก่าออกอัตโนมัติทันทีที่แปลเสร็จ
                if uploaded_file is not None:
                    st.session_state["uploader_key"] += 1
                    st.rerun()
                
                st.success(f"✅ แปลและวิเคราะห์เสร็จสิ้นทั้งหมด {len(result_df)} ประโยค!")
                
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาดในการประมวลผลไฟล์หรือเชื่อมต่อ API: {e}")


if "sentence_df" in st.session_state:
    st.markdown("---")
    df_display = st.session_state["sentence_df"]
    
  
    if len(df_display) > 1:
        full_text = st.session_state.get("full_translation", "").strip()
        if not full_text and "thai_translation" in df_display.columns:
            full_text = " ".join(df_display["thai_translation"].dropna().astype(str).tolist())
        
        st.subheader("📜 번역 คำแปล ")
        st.info(full_text)
        st.markdown("---")
        st.subheader("🔍 คำแปลประโยค")
    else:
        st.subheader("🔍 ผลการแปลและวิเคราะห์ประโยค")
    
    view_tab1, view_tab2 = st.tabs(["ภาพรวม", "📊 สรุปตาราง"])
    
    with view_tab1:
        for index, row in df_display.iterrows():
            with st.container(border=True):
                st.markdown(f"#### 🔹 {row.get('sentence_no', '')} : {row.get('korean_sentence', '')}")
                st.success(f"**🇹🇭 คำแปล:** {row.get('thai_translation', '')}")
                
                st.markdown("**📚 คำศัพท์เรียงตามประโยค (Word-by-Word):**")
               
                vocab_text = str(row.get('vocabulary', '-')).replace('\n', '  \n')
                st.info(vocab_text)
                st.markdown("**🧩 ไวยากรณ์ที่พบ & ตัวอย่างประโยคเพิ่มเติม (Grammar & Examples):**")
                grammar_text = str(row.get('grammar', '-')).replace('\n', '  \n')
                st.warning(grammar_text)

    with view_tab2:
        st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "sentence_no": "ลำดับ",
                "korean_sentence": "ประโยคภาษาเกาหลี",
                "thai_translation": "คำแปลภาษาไทย",
                "vocabulary": "คำศัพท์เรียงตามประโยค",
                "grammar": "ไวยากรณ์ & ตัวอย่างเพิ่มเติม",
            }
        )
        
        csv_data = df_display.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 ดาวน์โหลดบทแปลและคำศัพท์เป็นไฟล์ CSV",
            data=csv_data,
            file_name="korean_sentence_breakdown.csv",
            mime="text/csv",
            use_container_width=True
        )