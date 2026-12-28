# core/rag.py (伪代码思路)
from langchain_community.document_loaders import TextLoader,PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
import streamlit as st
from pathlib import Path


@st.cache_resource
def  load_vectorstore(dir_path,dp_path="./chroma_db"):

    # 3. 准备一个免费的本地翻译官（把文字变成机器能看懂的向量）
    # 第一次运行会下载模型，稍安勿躁
    embeddings = HuggingFaceEmbeddings(model_name="shibing624/text2vec-base-chinese")

    # 1. 遍历文件夹下所有文件
    all_docs = []

    if os.path.exists(dp_path) and os.listdir(dp_path):
        # 【极速模式】如果文件夹存在且有文件，直接连接，不重新计算！
        print(f"发现本地向量库，直接加载...{dp_path},直接加载...")
        return Chroma(
            persist_directory = dp_path,
            embedding_function=embeddings,
            collection_metadata = {"hnsw:space":"cosine"}
        )

    if not os.path.exists(dir_path):
        return None

    for filename in os.listdir(dir_path):
        filepath = os.path.join(dir_path, filename)
        if filepath.endswith(".txt"):
            lodar = TextLoader(filepath, encoding="utf-8")
            all_docs.extend(lodar.load())
        elif filepath.endswith(".pdf"):
            lodar = PyPDFLoader(filepath)
            all_docs.extend(lodar.load())

    # 如果读完了发现一个文件都没有，返回 None
    if not all_docs:
        print("警告：目录为空，没有找到任何文本。")
        return None

    # 2. 把长文章切成小段（每段500字），方便搜索
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = text_splitter.split_documents(all_docs)

    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=dp_path,
        #Chroma 默认使用的是 L2 距离（欧式距离）  把向量库的算法改成文本检索最常用的余弦相似度（Cosine Similarity）
        collection_metadata={"hnsw:space": "cosine"}
    )
    return vectorstore

class KnowledgeBase:
    def __init__(self, dir_path,db_path="./chroma_db"):
       self.vectorstore = load_vectorstore(dir_path,db_path)

    def search(self, query):

        # 👈 修复：先判断 vectorstore 是否为空，防止程序崩溃
        if not self.vectorstore:
            return ""

        # 根据用户的问题，找出最相关的 1 个段落
        results = self.vectorstore.similarity_search_with_score(query, k=1)

        if results:
            doc,score = results[0]
            print(f"🔍 [知识库检索] 用户问题: {query} | 匹配度分数: {results[0][1]}")
            if score < 0.7:
                return doc.page_content  # 返回那一段文字
        return ""

def get_latest_knowledge_base():
    """自动寻找最新的知识库并返回 KnowledgeBase 实例"""
    try:
        # 1. 找当前目录下所有以 chroma_db_ 开头的文件夹
        db_folders = list(Path(".").glob("chroma_db_*"))
        if db_folders:
            # 2. 按修改时间排序，拿到最新的那一个
            latest_db = sorted(db_folders, key=lambda x: x.stat().st_mtime, reverse=True)[0]
            print(f"🚀 [Ca初始化] 发现最新知识库: {latest_db}，正在挂载...")

            # 3. 实例化 KnowledgeBase 并传进去
            kb = KnowledgeBase("./temp_uploads", db_path=str(latest_db))

            # 4. 验证是否挂载成功
            if kb.vectorstore:
                return kb
    except Exception as e:
        print(f"❌ [Ca初始化] 知识库加载异常: {e}")
    return None