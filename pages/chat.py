import json
import streamlit as st
from pathlib import Path


def mack_tool_progress_callback():
    """每个 tool_call 用一个 st.status 包裹，展开显示参数/结果，结束自动折叠。"""
    status_map = {}
    def callback(event,call_id,tool_name,args, result=None):
        if event == "start":
            box = st.status(f"🔧 正在调用工具：{tool_name}", expanded=True)
            box.markdown(
                f"**参数**\n```json\n{json.dumps(args, ensure_ascii=False, indent=2)}\n```"
            )
            status_map[call_id] = box

        elif event == "complete":
            box = status_map.pop(call_id,None)
            if box is not None:
                box.markdown(f"**返回结果**\n```\n{result}\n```")
                box.update(
                    label=f"✅ 工具完成：{tool_name}",
                    state="complete",
                    expanded=False,  # 完成后自动折叠
                )
        elif event == "error":
            box = status_map.pop(call_id, None)
            if box is not None:
                box.markdown(f"**错误信息**\n```\n{result}\n```")
                box.update(
                    label=f"❌ 工具失败：{tool_name}",
                    state="error",
                    expanded=False,
                )

    return callback


st.title("AI应用开发")

# 页面最下方的输入框
prompt = st.chat_input("请输入你想说的话streamlit...")

if "ai" not in st.session_state:
    #st.session_state.ai = Ca()  # 初始化对象
    st.error("请先设置页面初始话AI")
    st.stop()


ai = st.session_state.ai
# 3. 每次运行，把历史消息重新画到屏幕上
for msg in ai.messages:
    # 跳过工具消息和系统提示词的显示（因为网页上不需要给用户看这些）
    if msg["role"] in ["user", "assistant"] and msg.get("content") and not msg.get("tool_calls"):
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

if prompt:

    titles_file = Path(__file__).parent.parent / "history_titles.json"
    titles_data = {}
    if titles_file.exists():
        try:
            titles_data = json.loads(titles_file.read_text(encoding="utf-8"))
        except:
            pass

    # 只要当前会话还没生成过标题，且已经产生了 AI 回复，就触发
    if ai.session_id not in titles_data and len(ai.messages) > 1:
        with st.spinner("正在为您生成对话标题..."):
            new_title = ai.generate_title()

            titles_data[ai.session_id] = new_title
            titles_file.write_text(json.dumps(titles_data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"✅ 已生成新标题: {new_title}")



    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        cb = mack_tool_progress_callback()
        full_response = ""
        message_placeholder = None  # 先不创建占位符

        # 开始接收生成器
        for chunk in ai.chat(prompt, progress_callback=cb):
            if message_placeholder is None:
                # 当接收到第一个文本块时，说明前面的工具调用（如果有）已经结束
                # 此时再创建占位符，它就会乖乖地出现在状态框的下面啦！
                message_placeholder = st.empty()

            full_response += chunk
            message_placeholder.markdown(full_response + "▌")

        if message_placeholder is not None:
            # 结束后去掉光标
            message_placeholder.markdown(full_response)
