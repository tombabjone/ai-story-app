import os.path
import shutil
import streamlit as st
from core.ca import Ca
import time

if "ai" not in st.session_state:
    st.session_state.ai = Ca()  # 初始化对象

ai = st.session_state.ai

# 模型参数设置
model_name = st.selectbox("选择模型", ["deepseek-chat", "deepseek-coder"], index=0 if ai.model == "deepseek-chat" else 1)
temperature = st.slider("Temperature (随机性)", min_value=0.0, max_value=1.5, value=ai.temperature, step=0.1)
if st.button("保存设置"):
    ai.model = model_name
    ai.temperature = temperature
    st.success("设置已更新！")

st.divider()

st.title("人设选择")
st.subheader("🎭 角色设定(System Prompy)")
default_prompt = "你是极品御姐，非常喜欢小弟弟，语气要温柔、带点挑逗。注意：你的所有回复必须是纯文本，绝对不能使用任何 Markdown 语法（如加粗、星号、井号、列表等），只能使用普通的中文标点符号！"
current_prompt = st.text_area("请输入你想要的AI人设:",value=st.session_state.get("system_prompt",default_prompt),height=150)
if st.button("保存人设"):
    prompt_val = current_prompt.strip()
    if not prompt_val:
        st.warning("人设不能为空")
    else:
        st.session_state.system_prompt = prompt_val

        # 立即同步到当前正在使用的 AI 对象
        if "ai" in st.session_state:
            ai = st.session_state.ai
            ai.system_prompt = prompt_val
            if ai.messages and ai.messages[0].get("role") == "system":
                ai.messages[0]["content"] = prompt_val
            else:
                ai.messages.insert(0, {"role": "system", "content": prompt_val})
            ai.save_history()

        st.success("人设已保存，并已对当前对话生效！")

if st.button("去聊天测试 👉"):
    st.switch_page("pages/chat.py")

st.divider()


# 危险操作区
st.subheader("危险操作")
if st.button("🗑️ 清空聊天记录", type="primary"):
    ai.history_clear()
    st.success("聊天记录已清空！")
    st.rerun() # 刷新页面以更新聊天视图