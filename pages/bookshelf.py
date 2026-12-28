import streamlit as st
from core.story_manager import StoryManager


st.title("📚 我的故事书架")
manager = StoryManager()
stories = manager.get_all_stories()  #调用函数，获取书籍信息

if not stories:
    st.info("书架空空如也，快去写一个故事吧！")
else:
    for story in stories:
        with st.container():
            col1,col2,col3 = st.columns([4,1,1])
            with col1:
                st.subheader(f"《{story['title']}》")
                word_count = sum(len(c.get("content","")) for c in story.get("chapters",[]))
                st.caption(f"创作时间：{story["created_at"]} | 字数约：{word_count}")

            with col2:
                # 点击按钮，把 story_id 存起来，跳转到阅读页
                if st.button("阅读",key=f"read_{story["story_id"]}",use_container_width= True):
                    st.session_state.current_story_id = story["story_id"]
                    st.switch_page("pages/read_story.py")

            with col3:
                with st.popover("删除"):
                    st.write("你确定删除这个故事吗")
                    if st.button("确定删除",key = f"confirm_del_{story["story_id"]}",type = "primary"):
                        ok = manager.delete_story(story["story_id"])
                        if ok:
                        # 如果删的正好是当前阅读的故事，清掉状态
                            if st.session_state.get("current_story_id") == story["story_id"]:
                                st.session_state.pop("current_story_id",None)
                            st.success("已删除")
                            st.rerun()
                        else:
                            st.error("删除失败，故事不存在")
