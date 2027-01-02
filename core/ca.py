import os
from http.client import responses

from openai import OpenAI
from pathlib import Path
from dotenv import load_dotenv
import json
import time
from core.rag import KnowledgeBase,get_latest_knowledge_base
from core.llm_client import get_llm_client

class  Ca:
    def __init__(self,model="deepseek-chat",temperature=0.7,session_id = None,system_prompt = None):

        self.model= model
        self.temperature = temperature
        self.system_prompt = system_prompt or "你是一个有用的 AI 助手。"

        # 2. 获取大模型客户端（由 llm_client.py 负责）
        self.client = get_llm_client()

        # 3. 挂载知识库（由 rag.py 负责）
        self.kb = get_latest_knowledge_base()

        # 4. 加载工具配置
        self_path = Path(__file__).resolve().parent.parent.parent/"1_APLdiaoyon"
        self.Self_tools = self_path /"tools.json"
        self.tools,self.a_tools_name = self.load_tools()

        # 5. 管理历史记录文件
        self.history_dir = Path(__file__).parent.parent
        self.hd = self.history_dir / "history_data"
        self.hd.mkdir(exist_ok=True)# exist_ok=True 表示如果文件夹已存在就不报错

        if session_id:
            self.session_id = str(session_id)
        else:
            self.session_id = time.strftime("%Y%m%d_%H%M%S")

        self.self_message = self.hd / f"{self.session_id}.json"

        # 6. 加载历史消息
        self.messages = self.load_messages()

    def load_tools(self):
        """加载本地 tools.json 配置"""
        if not self.Self_tools.exists():
            print("[警告] 未找到 tools.json 文件，AI 将无法使用工具。")
            return [],[]
        try:
            JL = json.loads(self.Self_tools.read_text(encoding="utf-8"))
            a_tools_name = []
            for ages_tool in JL:
                a_tools_name.append(ages_tool["function"]["name"])
            return JL,a_tools_name
        except Exception as e:
            print(f"[警告] 解析 tools.json 失败: {e}")
            return [],[]

    def load_messages(self):
        """读取或初始化历史消息列表"""
        df_message = [
            {"role": "system",
             "content":self.system_prompt
             },
        ]
        if self.self_message.exists() and self.self_message.stat().st_size > 0 :
            try:
                msgs = json.loads(self.self_message.read_text(encoding="utf-8"))
                if msgs and msgs[0].get("role") == "system":
                    msgs[0]["content"] = self.system_prompt
                else:
                    msgs.insert(0, {"role": "system", "content": self.system_prompt})
                return msgs
            except Exception as e:
                print(f"[警告] 读取历史消息失败: {e}")
        else:
            return df_message

    def save_history(self):
        """保存消息到本地文件"""
        self.self_message.write_text(
            json.dumps(self.messages,ensure_ascii=False,indent=2)
            ,encoding="utf-8"
        )

    def _execute_tool(self, tool_call, progress_callback):
        """执行单个工具调用（从主逻辑中抽离出来的小工具）"""
        fun_name = tool_call.function.name
        call_id = tool_call.id
        try:
            args = json.loads(tool_call.function.arguments or "{}")
        except json.JSONDecodeError:
            args = {}

        if progress_callback:
            progress_callback(event="start", call_id=call_id, tool_name=fun_name, args=args)

        event = "error"
        result = "拒绝调用：未授权的工具"

        if fun_name in self.a_tools_name:
            func = getattr(self, fun_name, None)
            if func:
                try:
                    result = str(func(**args))
                    event = "complete"
                except Exception as e:
                    result = f"工具执行出错: {str(e)}"

        if progress_callback:
            progress_callback(event=event, call_id=call_id, tool_name=fun_name, args=args, result=result)

        return {"role": "tool", "tool_call_id": call_id, "content": result}




    def get_weather(self, city):
        return f"{city}今天天气晴朗，25度。"

    def calculate_add(self,a,b):
        return a+b


    def chat(self,user_input,progress_callback=None):
        """主聊天逻辑"""
        reply = ""

        # 1. 不管有没有知识库，永远只把用户的“原话”存进历史记录，保证 UI 清爽
        self.messages.append({"role": "user", "content": user_input})

        # 2. 为了发给大模型，我们需要复制一份即将发送的列表
        api_messages = self.messages.copy()

        # 3. 查字典，如果有资料，我们只修改 api_messages 里的内容，不动 self.messages
        if self.kb:
            context = self.kb.search(user_input)
            if context:
                # 👇 高情商版 Prompt
                augmented_input = f"""【参考资料】
                {context}

                【规则】
                {self.system_prompt}。
                【最重要的一条】：如果用户没有明确问及【参考资料】里的相关内容，请**绝对不要主动提及、引用或暗示**参考资料里的任何信息。把它当做不存在，正常跟用户闲聊即可。
                1. 请先判断：【参考资料】里的内容，和用户的问题是否真正相关？
                2. 如果【参考资料】里写的是公司规定、老板名字，而用户问的是“天气”或者“算数”，说明资料无关。请**完全无视参考资料**，直接调用你手里的工具（tools）去查询天气或计算！
                3. 如果资料和问题相关（比如问老板、问报销），再用你的语气把资料里的答案转述给他。
                4. 如果资料里没有相关信息，且你也没有工具可用，请用设定人设的的语气来说不知道。
                5. 回复中避免使用 Markdown。

                用户问：{user_input}"""

                api_messages[-1] = {"role": "user", "content": augmented_input}

        # 4. 开始调用 API（注意：这里必须用 api_messages，不能用 self.messages）
        while True:
            response_1 = self.client.chat.completions.create(
                model=self.model,
                messages=api_messages,  # 👈 改这里
                tools=self.tools,
                temperature=self.temperature,
            )
            msg = response_1.choices[0].message

            if not msg.tool_calls:
                break

            # 工具调用时，两边都要存一份
            self.messages.append(msg.model_dump())
            api_messages.append(msg.model_dump())

            for tool_call in msg.tool_calls:
                tool_msg = self._execute_tool(tool_call, progress_callback)
                self.messages.append(tool_msg)
                api_messages.append(tool_msg)

        # 5. 流式输出（同样使用 api_messages）
        stream_response = self.client.chat.completions.create(
            model=self.model,
            messages=api_messages,  # 👈 改这里
            stream=True,
            temperature=self.temperature,
        )
        for chunk in stream_response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                reply += content
                yield content

        # 6. 最后，把 AI 的回答存进原历史里
        self.messages.append({"role": "assistant", "content": reply})
        self.save_history()



    def history_clear(self):
        self.messages = self.messages[:1]
        self.save_history()
        print("清楚成功")


    def generate_title(self):
        """调用大模型，根据前几句对话总结一个标题"""
        if len(self.messages) < 3:
            return "新对话"

        # 提取文本作为总结素材
        text_to_summarize = "\n".join([f"{m["role"]}: {m["content"]}" for m in self.messages[1:3]])
        prompt = f"""请根据以下对话内容，生成一个10个字以内的简短标题。
        要求：
        1. 直接输出标题，不要任何标点符号、不要引号、不要“标题：”等废话。
        2. 高度概括用户的核心意图。
        对话内容：
        {text_to_summarize}"""
        try:
            response = self.client.chat.completions.create(
                model = self.model,
                messages=[{"role":"user","content":prompt}],
                max_tokens =20,
                temperature=0.3
            )
            title = response.choices[0].message.content.strip()
            # 清理可能出现的标点
            title = title.replace("。", "").replace("！", "").replace("？", "").replace("：", "").replace("“", "").replace(
                "”", "")
            return title[:10]  # 保险起见，截断超过10个字的内容
        except Exception as e:
            print(f"生成标题失败: {e}")
            return "未命名对话"
