import streamlit as st
from pathlib import Path
import time
from core.rag import load_vectorstore


st.subheader("📂 上传知识库文档")
# accept_multiple_files=True 允许上传多个文件，type 限制格式
uploaded_files = st.file_uploader("请上传PDF或者TXT文件",type = ["pdf","txt"],accept_multiple_files=True)

if uploaded_files:
    # 1. 建一个临时文件夹存放用户上传的文件
    temp_dir = Path("./temp_uploads")
    temp_dir.mkdir(exist_ok=True)

    for file in uploaded_files:
        file_path = temp_dir / file.name

        #吧文件写入本地
        with open(file_path,"wb")as f:
            f.write(file.getbuffer())

    st.success(f"成功接受{len(uploaded_files)}个文件")

    if st.button("开始构建/更新知识库"):
        with st.spinner("正在解析文件并生成向量，请稍候..."):

            # 1. 生成一个全新的、唯一的文件夹路径（例如 chroma_db_1712345678）
            new_db_path = f"./chroma_db_{int(time.time())}"

            # 2. 调用 load_vectorstore，注意！把新路径传给它！
            # 你需要确保 core/rag.py 的 load_vectorstore 能接收第二个参数 db_path
            new_kw = load_vectorstore("./temp_uploads", new_db_path)

            # 2. 重新加载（这里需要调用你改好的 rag.py）
            # 注意：因为用了 @st.cache_resource，为了强制刷新，可能需要清理缓存
            # st.cache_resource.clear()

            # 1. 清空旧的向量库（物理删除文件夹）
            # if os.path.exists("./chroma_db"):
            #    shutil.rmtree("./chroma_db")

            # new_kw = load_vectorstore("./temp_uploads")

            if new_kw is None:
                st.error("没有找到任何有效文档，请先上传文件！")
            else:
                st.session_state.ai.kb = new_kw
                st.success(f"知识库更新完毕！最新版本存于 {new_db_path}")
                st.info("请点击左侧【新建对话】开始测试。")
