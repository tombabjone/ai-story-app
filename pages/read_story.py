import streamlit as st
from core.story_manager import StoryManager
from core.story_generator import StoryGenerator

st.title("📖 阅读故事")

if "current_story_id" not in st.session_state:
    st.warning("请先回到书架选择一本书。")
    st.stop()

manager = StoryManager()
story = manager.get_story(st.session_state.current_story_id)

if not story:
    st.error("找不到这个故事，可能已被删除。")
    st.stop()

clean_title = str(story.get("title", "未命名")).strip("[]'\"")
st.header(f"《{clean_title}》")
st.caption(f"创作时间：{story.get('created_at', '')}")

chapters = story.get("chapters", [])

# 初始设定折叠展示，并作为续写上下文
character_context = ""
if chapters and chapters[0].get("role") == "user":
    character_context = chapters[0].get("content", "")
    with st.expander("📋 初始设定（主题 / 角色卡 / 开局场景 / 大纲）", expanded=False):
        st.text(character_context)

st.divider()

# 渲染已有故事正文
existing_text = ""
assistant_count = 0

for idx, chapter in enumerate(chapters):
    role = chapter.get("role")
    content = chapter.get("content", "")

    if role == "assistant":
        assistant_count += 1
        if assistant_count > 1:
            st.divider()
        st.write(content)
        existing_text += content + "\n\n"
    elif role == "user" and idx > 0:
        with st.expander(f"✍️ 续写指令 #{assistant_count}", expanded=False):
            st.caption(content)

# 续写区域
st.divider()
st.subheader("✍️ 续写故事")

with st.form("continue_form", clear_on_submit=True):
    instruction = st.text_area(
        "输入接下来的剧情走向",
        height=120,
        placeholder="输入你想让 AI 接着写的情节……"
    )
    continue_btn = st.form_submit_button("🚀 续写下一段", type="primary")

if continue_btn:
    if not instruction.strip():
        st.warning("请先输入接下来的剧情要求！")
    else:
        generator = StoryGenerator()
        story_placeholder = st.empty()
        new_text = ""

        with st.spinner("正在续写，请稍候……"):
            for chunk in generator.continue_story(
                existing_text=existing_text,
                user_instruction=instruction.strip(),
                characters=character_context,
                length="500字"
            ):
                new_text += chunk
                story_placeholder.markdown(new_text + "▌")
            story_placeholder.markdown(new_text)

        manager.append_chapter(
            story_id=story["story_id"],
            user_prompt=instruction.strip(),
            ai_content=new_text
        )
        st.toast("✅ 新章节已保存！")
        st.rerun()