import streamlit as st
import google.generativeai as genai
import json
import csv
import io

# 設定 API Key
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-2.5-flash")

st.title("📦 訂單解析工具")
st.write("支援中文、英文、任何格式的訂單訊息")

# 料號對應表設定
st.sidebar.header("⚙️ 料號對應表")
st.sidebar.write("告訴 AI 你的料號，格式：品名=料號，一行一個")
item_master_text = st.sidebar.text_area(
    "料號設定",
    value="鋁合金車架=AF-2024\n煞車拉桿=BL-500\n變速器=DR-X1\n鏈條油=OIL-50\n螺絲包=SCR-001",
    height=200
)

# 主畫面
st.header("📝 貼上訂單內容")
order_text = st.text_area("把訂單文字貼在這裡（LINE、Email、傳真都可以）", height=200)

if st.button("🔍 開始解析", type="primary"):
    if not order_text:
        st.warning("請先貼上訂單內容！")
    else:
        with st.spinner("AI 解析中..."):
            prompt = f"""
你是一個訂單解析助手。請從以下訊息中提取訂單資訊。

【料號對應表】
{item_master_text}

【訂單訊息】
{order_text}

請輸出純 JSON 格式，不要有其他文字，格式如下：
{{
  "items": [
    {{"item_code": "料號", "item_name": "品名", "qty": 數量}}
  ],
  "priority": "normal 或 urgent",
  "delivery_date": "交期或空字串",
  "notes": "備註或空字串"
}}
"""
            response = model.generate_content(prompt)
            raw = response.text.strip().replace("```json", "").replace("```", "")
            
            try:
                result = json.loads(raw)
                
                st.success("✅ 解析完成！請確認以下內容：")
                
                # 顯示解析結果
                st.subheader("📋 解析結果")
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**優先度：** {'🔴 急件' if result.get('priority') == 'urgent' else '🟢 一般'}")
                with col2:
                    st.write(f"**交期：** {result.get('delivery_date') or '未指定'}")
                
                if result.get('notes'):
                    st.write(f"**備註：** {result.get('notes')}")
                
                st.subheader("🛒 品項明細")
                st.table(result["items"])
                
                # 匯出 CSV
                output = io.StringIO()
                writer = csv.DictWriter(output, fieldnames=["item_code", "item_name", "qty"])
                writer.writeheader()
                writer.writerows(result["items"])
                
                st.download_button(
                    label="⬇️ 下載 CSV",
                    data=output.getvalue(),
                    file_name="order.csv",
                    mime="text/csv"
                )
                
            except Exception as e:
                st.error(f"解析失敗，請重試。錯誤：{e}")
                st.code(raw)