import streamlit as st
import pandas as pd
import requests
import io
import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

# ================= 1. 严格配置区 =================
API_URL = "http://hysj.haiyagroup.cn:3460/api/table-data"
FIXED_STORE_NAME = "儒意化妆品旗舰店"
GROUP_NAME = "B8"

# ================= 2. 核心功能区 =================

def create_success_image(date_str, count):
    """生成成功回执图"""
    img = Image.new('RGB', (600, 480), color=(34, 139, 34)) # 森林绿
    d = ImageDraw.Draw(img)
    
    font = None
    if os.path.exists("simhei.ttf"):
        font = ImageFont.truetype("simhei.ttf", 32)
    else:
        font = ImageFont.load_default()

    now_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "✅ 儒意数据上传成功",
        "--------------------------",
        f"业务日期: {date_str}",
        f"上传店铺: {FIXED_STORE_NAME}",
        f"群名编号: {GROUP_NAME}",
        f"成功条数: {count} 条",
        f"时间: {now_time}",
        "--------------------------",
        "（请截图保存发群里确认）"
    ]
    y = 50
    for line in lines:
        d.text((60, y), line, fill=(255, 255, 255), font=font)
        y += 48
    return img

# ================= 3. 界面展示区 =================

st.set_page_config(page_title="儒意数据上传助手", layout="wide")

st.title("🛡️ 儒意文字提取上传工具")
st.markdown(f"**固定配置确认：** 店铺=`{FIXED_STORE_NAME}` | 群名=`{GROUP_NAME}`")

# 第一步：日期选择
st.subheader("1. 选择业务日期")
selected_date = st.date_input("这批数据是哪一天的？", datetime.now())
date_str = selected_date.strftime("%Y-%m-%d")

# 第二步：文字粘贴
st.subheader("2. 粘贴原始数据")
raw_text = st.text_area(
    "把带 + 和 / 的长串文字贴在这里", 
    height=250, 
    placeholder="3188560083517872495+tb416603826+146.85+..."
)

if raw_text:
    # --- 核心解析逻辑 ---
    # 按 / 分割行，按 + 分割列
    raw_rows = [r.strip() for r in raw_text.split('/') if r.strip()]
    parsed_data = []
    
    for r in raw_rows:
        cols = r.split('+')
        if len(cols) >= 2:
            parsed_data.append({
                "种草日期": date_str,      # 必填*
                "店铺": FIXED_STORE_NAME,  # 必填*
                "产品链接ID": "",
                "产品链接品名": "",
                "订单号": cols[0].strip(),  # 必填*
                "旺旺号": cols[1].strip(),  # 必填*
                "备注": GROUP_NAME          # 必填* (对应群名编号)
            })

    if parsed_data:
        st.subheader("3. 提取结果核对")
        df = pd.DataFrame(parsed_data)
        st.write(f"📈 系统已自动识别到 **{len(df)}** 行数据。")
        
        # 显示表格供最后确认
        edited_df = st.data_editor(df, use_container_width=True, num_rows="dynamic")
        
        st.divider()
        
        # 最后的提交开关
        confirm = st.checkbox("我已确认数据准确无误")
        
        if st.button("🚀 确 认 提 交", disabled=not confirm, type="primary"):
            with st.spinner("正在提交至官方系统..."):
                # 构造最终发给服务器的 JSON
                payload = {"data": edited_df.to_dict(orient="records")}
                try:
                    response = requests.post(API_URL, json=payload, timeout=30)
                    if response.status_code == 200:
                        st.success("🎉 数据已成功上传！")
                        st.balloons()
                        
                        # 生成图片回执
                        img = create_success_image(date_str, len(edited_df))
                        st.image(img, caption="截图发送至工作群")
                        
                        # 提供下载按钮
                        buf = io.BytesIO()
                        img.save(buf, format="PNG")
                        st.download_button("💾 保存回执图片", buf.getvalue(), f"上传回执_{date_str}.png", "image/png")
                    else:
                        st.error(f"❌ 提交失败，官方服务器返回错误代码：{response.status_code}")
                except Exception as e:
                    st.error(f"❌ 网络异常：{e}")
    else:
        st.warning("未能识别到有效格式，请检查粘贴的内容中是否包含 + 和 /")