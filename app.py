import streamlit as st

from core.rag import KnowledgeBase
from core.ca import Ca
from pathlib import Path
import json

st.set_page_config(page_title="我的网页，AL在线聊天", page_icon="🚀")

if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = "你是极品御姐，非常喜欢小弟弟，语气要温柔、带点挑逗。注意：你的所有回复必须是纯文本，绝对不能使用任何 Markdown 语法（如加粗、星号、井号、列表等），只能使用普通的中文标点符号！"

if "ai" not in st.session_state:
    st.session_state.ai = Ca(system_prompt = st.session_state.system_prompt)  # 初始化对象
    st.session_state.ai.kb = None  # 初始强制为空

    # 3. 👇 独立的知识库挂载逻辑（每次都检查）
    # 如果当前 AI 脑子里没有知识库，就自动去找最新的挂载上
    if st.session_state.ai.kb is None:
        db_folders = list(Path(".").glob("chroma_db_*"))
        if db_folders:
            latest_db = sorted(db_folders, key=lambda x: x.stat().st_mtime, reverse=True)[0]
            print(f"🚀 发现最新知识库，正在自动挂载: {latest_db}")

            kb_instance = KnowledgeBase("./temp_uploads", db_path=str(latest_db))
            if kb_instance.vectorstore:
                st.session_state.ai.kb = kb_instance
                print("✅ 知识库已成功挂载到 AI！")



        # 3. 定义页面
chat_page = st.Page("pages/chat.py", title="聊天界面", icon="💬")
knowledge_page = st.Page("pages/knowledge.py", title="知识库", icon="📚")
settings_page = st.Page("pages/settings.py", title="设置", icon="⚙️")
story_page = st.Page("pages/story.py", title="写故事", icon="📖") # 👈 新增
bookshelf_page = st.Page("pages/bookshelf.py", title="我的书架", icon="📚")
read_story_page = st.Page("pages/read_story.py", title="阅读故事", icon="📖")
#history_page = st.Page("pages/history.py",title="历史会话",icon="📚")

with st.sidebar:
    if st.button("新建对话",use_container_width=True):
        st.session_state.ai = Ca(system_prompt = st.session_state.system_prompt)
        # 强制重新运行整个页面，清空聊天界面的旧渲染
        #st.switch_page("pages/chat.py")
        st.switch_page(chat_page)
        #st.rerun()

    #st.divider()  # 画一条分割线，把新建按钮和历史列表隔开
    st.caption("历史会话记录")

    # 读取标题映射表
    titles_file = Path(__file__).parent / "history_titles.json"
    titles_data = {}
    if titles_file.exists():
        try:
            titles_data = json.loads(titles_file.read_text(encoding="utf-8"))
        except:
            pass

    base_dar = Path(__file__).parent / "history_data"
    history_files = sorted(base_dar.glob("*.json"), reverse=True)

    if not history_files:
        st.info("目前还没有历史记录，快去聊天吧！")
    else:
        for file in history_files:
            session_id = file.stem

            # 👇 从字典里拿标题，如果没有，就显示“未命名”或者截断时间
            display_title = titles_data.get(session_id, f"未命名 {session_id[-6:]}")

            if st.button(f"💬{display_title}", use_container_width=True):
                st.session_state.ai = Ca(session_id=session_id,system_prompt=st.session_state.system_prompt)
                #print(f"👉 测试点击历史对话，此时 AI 的 kb 是: {st.session_state.ai.kb}")
                #print(f"👉 文件路径: {st.session_state.ai.self_message}")
                #print(f"👉 读到的消息数量: {len(st.session_state.ai.messages)}")
                st.switch_page("pages/chat.py")
                #st.rerun()

# 4. 配置导航
pg = st.navigation([chat_page, settings_page,knowledge_page,story_page,bookshelf_page,read_story_page])

# 5. 运行导航
pg.run()