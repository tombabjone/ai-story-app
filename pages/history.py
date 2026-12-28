import streamlit as st
from pathlib import Path
from core.ca import Ca

st.title("历史记录")

base_dar = Path(__file__).parent.parent/"history_data"

history_files = sorted(base_dar.glob("*.json"),reverse=True)

if not history_files:
    st.info("目前还没有历史记录，快去聊天吧！")

else:
    for file in history_files:
        session_id = file.stem

        if st.button(f"会话{session_id}",use_container_width=True):
            st.session_state.ai = Ca(session_id=session_id)

            # 提示一下，并强制刷新
            st.success(f"已成功切换至会话: {session_id}")
            st.info("👈 请点击左侧的「聊天界面」继续对话")
