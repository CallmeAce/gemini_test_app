import streamlit as st
import google.generativeai as genai
import pandas as pd
import os
import io

# ==========================================
# 1. 配置区域 (请在此处修改你的信息)
# ==========================================
#API_KEY = "AIzaSyAQMnvUPC5XRQhNiOBkQqWXi_jZ7gzyFNw"  # 填入你的 Key
#PROXY_PORT = "7078"            # 填入你的代理端口 (例如 7890)

# 配置代理 (Web应用也需要翻墙)
# os.environ["HTTP_PROXY"] = f"http://127.0.0.1:{PROXY_PORT}"
# os.environ["HTTPS_PROXY"] = f"http://127.0.0.1:{PROXY_PORT}"


# 获取 API Key (优先从 Streamlit 云端配置获取，如果没有，则尝试从代码里硬编码获取)
# 这里的 "GEMINI_KEY" 是我们稍后要在云端设置的变量名
api_key = st.secrets.get("GEMINI_KEY") 


# 配置 Gemini
genai.configure(api_key=api_key)
model = genai.GenerativeModel('gemini-3-flash-preview')

# ==========================================
# 2. 核心处理函数 (已升级：关闭安全拦截)
# ==========================================
def analyze_data(file_bytes, mime_type):
    """
    接收文件字节流，发送给 Gemini，返回 DataFrame
    """
    # 构造 Prompt
    prompt = """
    你是一个金融数据助理。请处理这份文档，提取表格数据。
    字段要求：[日期, 摘要, 支出, 收入, 余额]。
    
    1. 直接返回标准 JSON 列表。
    2. 不要 Markdown 格式。
    3. 金额转为纯数字（无逗号）。
    4. 日期统一格式为 YYYY-MM-DD。
    """
    
    # 构造发送给 Gemini 的数据包
    file_data = {
        "mime_type": mime_type,
        "data": file_bytes
    }
    
    # 【关键修改】配置安全设置，全部设为“不拦截”
    safety_settings = [
        {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
        {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
        {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
        {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
    ]
    
    # 发送请求 (带上 safety_settings)
    response = model.generate_content(
        [prompt, file_data],
        safety_settings=safety_settings
    )
    
    # 【新增】防报错检查：先看看 AI 有没有吐出东西
    # 如果被拦截，response.text 会报错，所以我们要先检查 parts
    if not response.parts:
        # 如果内容为空，打印出反馈原因（方便调试）
        error_msg = f"AI 拒绝回答。停止原因: {response.candidates[0].finish_reason}\n反馈详情: {response.prompt_feedback}"
        raise Exception(error_msg)

    return response.text

# ==========================================
# 3. Streamlit 界面代码
# ==========================================
st.set_page_config(page_title="金融流水清洗助手", page_icon="💸")
with st.sidebar:
    st.header("🛡️ 安全声明")
    st.markdown("""
    * **隐私优先**：您的文件仅用于AI临时读取，**不会被保存**到任何服务器。
    * **建议**：上传前请自行对姓名/卡号等敏感信息打码。
    * **关于作者**：一名正在探索AI的数据分析师。
    """)
    st.markdown("---")
    st.markdown("遇到问题？[联系我](红薯 ID:969041660)")
st.title("💸 金融文档智能清洗助手")
st.markdown("### 上传乱糟糟的 PDF/图片，一键转 Excel")
st.image("示例.png", caption="效果演示：左边是图片，右边是AI清洗后的表格", use_column_width=True)


# 文件上传组件
uploaded_file = st.file_uploader("请拖入文件...", type=["pdf", "png", "jpg", "jpeg"])

if uploaded_file is not None:
    # 显示文件基本信息
    st.info(f"文件名: {uploaded_file.name} | 类型: {uploaded_file.type}")
    
    # 如果是图片，直接显示预览
    if uploaded_file.type.startswith('image'):
        st.image(uploaded_file, caption='文件预览', use_column_width=True)
    
    # 清洗按钮
    if st.button("开始AI清洗 🚀", type="primary"):
        with st.spinner('正在连接大脑进行分析...'):
            try:
                # 1. 获取文件字节流 (Streamlit 特有写法)
                file_bytes = uploaded_file.getvalue()
                
                # 2. 调用 AI
                json_result = analyze_data(file_bytes, uploaded_file.type)
                
                # 3. 清洗 JSON 字符串
                clean_json = json_result.replace("```json", "").replace("```", "").strip()
                
                # 4. 转 DataFrame
                df = pd.read_json(clean_json)
                
                # 5. 展示成功信息
                st.success("清洗完成！")
                
                # 6. 数据预览
                st.dataframe(df)
                
                # 7. 下载按钮 (将 DF 转为 Excel 字节流)
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, index=False)
                excel_data = output.getvalue()
                
                st.download_button(
                    label="📥 下载 Excel 表格",
                    data=excel_data,
                    file_name="{}.xlsx".format(uploaded_file.name),
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
                
            except Exception as e:
                st.error(f"发生错误: {e}")

                st.warning("如果报错 'Connection', 请检查代码顶部的 PROXY_PORT 是否正确。")

