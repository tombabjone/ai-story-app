import streamlit as st
from core.story_generator import StoryGenerator
from core.story_manager import StoryManager

st.title("📖 AI 故事生成器")

# 初始化角色卡数量
if "character_count" not in st.session_state:
    st.session_state.character_count = 1

# 2. 角色卡区
with st.container(border=True):
    st.subheader("👥 角色卡设定")

    for i in range(st.session_state.character_count):
        with st.container(border=True):
            st.markdown(f"**角色 {i + 1}**")
            c1, c2 = st.columns([2, 1])
            with c1:
                st.text_input("姓名", key=f"char_name_{i}", placeholder="例如：无名")
            with c2:
                st.text_input("年龄", key=f"char_age_{i}", placeholder="例如：36 / 未知")

            st.text_input("外貌描述", key=f"char_appearance_{i}", placeholder="例如：胡子拉茬，粗狂")
            st.text_input("性格", key=f"char_personality_{i}", placeholder="例如：毒舌，不服就干，内心隐藏者温柔从不轻易外泄")
            st.text_area("其他设定", key=f"char_other_{i}", height=80, placeholder="身份、背景、口头禅：信不信我揍你啊、特殊能力等...")

    # 👇 按钮放在角色卡正下方
    col_btn1, col_btn2, _ = st.columns([1, 1, 3])
    with col_btn1:
        if st.button("➕ 添加角色卡", use_container_width=True):
            st.session_state.character_count += 1
            st.rerun()
    with col_btn2:
        if st.button("➖ 删除最后一张", use_container_width=True):
            if st.session_state.character_count > 1:
                # 清理被删除卡片的残留状态
                last_idx = st.session_state.character_count - 1
                for k in ["char_name_", "char_age_", "char_appearance_", "char_personality_", "char_other_"]:
                    st.session_state.pop(f"{k}{last_idx}", None)
                st.session_state.character_count -= 1
                st.rerun()

# 1. 故事背景与规则区
with st.container(border=True):
    st.subheader("🎭 故事背景与规则")

    theme = st.text_input("故事主题（例如：异世界的草原武士）", key="theme", value="一个性格粗狂的大叔异世界之旅")
    style = st.text_input("故事风格", key="style",value="黑色幽默")
    length = st.slider("故事大概字数", min_value=200, max_value=2000, value=500, step=100, key="length")
    cotn = st.text_area(
        label="故事大纲（可选，留空则 AI 自由发挥）",
        height=150,
        key="cotn",
        placeholder="例如：\n第一段：...\n第二段：..."
    )

# 3. 开局场景区
with st.container(border=True):
    st.subheader("🎬 开局场景")
    opening_scene = st.text_area(
        label="故事从哪个画面开始？",
        height=120,
        key="opening_scene",
        placeholder="无名从草地上醒来，望这蓝蓝的天空，鼻尖隐约传来泥土的芬芳，他有些愣神。大约十多分钟后，他有点绷不住的的吐槽，我去怎么穿越到这个鬼地方了",
        value="无名从草地上醒来，望这蓝蓝的天空，鼻尖隐约传来泥土的芬芳，他有些愣神。大约十多分钟后，他有点绷不住的的吐槽，我去怎么穿越到这个鬼地方了"
    )

# 4. 提交按钮
submit_btn = st.button("🚀 开始生成故事", type="primary")

# 5. 生成逻辑
if submit_btn:
    theme_val = st.session_state.get("theme", "").strip()
    if not theme_val:
        st.warning("故事主题不能为空哦！")
    else:
        # 收集所有填写了姓名的角色卡
        characters_list = []
        for i in range(st.session_state.character_count):
            name = st.session_state.get(f"char_name_{i}", "").strip()
            if name:
                characters_list.append({
                    "姓名": name,
                    "年龄": st.session_state.get(f"char_age_{i}", "").strip() or "未知",
                    "外貌": st.session_state.get(f"char_appearance_{i}", "").strip() or "未描述",
                    "性格": st.session_state.get(f"char_personality_{i}", "").strip() or "未描述",
                    "其他设定": st.session_state.get(f"char_other_{i}", "").strip() or "无"
                })

        if not characters_list:
            st.warning("至少需要填写一个角色的姓名！")
        else:
            st.divider()
            st.subheader("✨ 你的专属故事")

            characters_str = "\n".join([
                f"- 角色{i + 1}：姓名:{c['姓名']}，年龄:{c['年龄']}，外貌:{c['外貌']}，性格:{c['性格']}，其他:{c['其他设定']}"
                for i, c in enumerate(characters_list)
            ])

            generator = StoryGenerator()
            story_placeholder = st.empty()
            full_story = ""

            with st.spinner("大作家正在奋笔疾书..."):
                for chunk in generator.generate(
                        theme=theme_val,
                        characters=characters_str,
                        style=st.session_state.get("style", "科幻"),
                        opening_scene=st.session_state.get("opening_scene", ""),
                        cotn=st.session_state.get("cotn", ""),
                        length=f"{st.session_state.get('length', 500)}字左右"
                ):
                    full_story += chunk
                    story_placeholder.markdown(full_story + "▌")

                story_placeholder.markdown(full_story)

            # 自动保存
            try:
                manager = StoryManager()
                story_title = theme_val[:10]
                user_prompt = (
                    f"主题：{theme_val}\n"
                    f"角色：\n{characters_str}\n"
                    f"风格：{style}\n"
                    f"开局场景：{st.session_state.get('opening_scene', '')}\n"
                    f"大纲：{st.session_state.get('cotn', '')}"
                )
                saved_id = manager.save_new_story(story_title, user_prompt, full_story)
                st.success(f"✅ 故事已自动保存到书架！(ID: {saved_id})")

                memory = generator.update_memory(
                    old_summary="",
                    old_character_state="",
                    characters=characters_str,
                    new_content=full_story
                )
                if memory:
                    manager.upsert_story_memory(
                        saved_id,
                        memory["plot_summary"],
                        memory["character_state"]
                    )
                    print("✅ 已生成初始故事记忆")
            except Exception as e:
                st.error(f"保存失败: {e}")

            st.download_button(
                label="💾 保存故事到本地",
                data=full_story,
                file_name=f"story_{theme_val[:5]}.txt",
                mime="text/plain"
            )