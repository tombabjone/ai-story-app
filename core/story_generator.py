import json

from core.llm_client import get_llm_client


class StoryGenerator:
    def __init__(self,model = "deepseek-chat",temperature=0.5):
        self.client = get_llm_client()
        self.model = model
        # 写故事需要一点想象力，温度可以稍微调高一点（0.7 - 1.0）
        self.temperature = temperature

    def generate(self, theme, characters, style, opening_scene="", cotn = "",length="500字"):
        """接收设定，返回流式生成的故事内容"""

        # 👇 增加一个判断：如果用户填了大纲，就按大纲写；没填就自由发挥
        outline_instruction = f"【故事大纲】：{cotn}\n请严格按照此大纲展开故事情节。" if cotn else "请自由发挥，设计一个出人意料的情节。"

        scene_instruction = (
            f"【开局场景】：{opening_scene}\n故事必须从这个场景开始写起。"
            if opening_scene else ""
        )
        # 1. 构建超级 Prompt
        prompt = f"""你是一位才华横溢的小说家。请根据以下要求，创作一个短篇故事：
                【故事主题】：{theme}
                【角色设定】：{characters}
                【故事风格】：{style}
                【篇幅要求】：大约 {length}
                {scene_instruction}
                {outline_instruction}

                要求：
                1：开机先描写环境，人物外貌等。
                2. 如果角色有“口头禅”，不要重复多次，每段出现次数最多不过2次。
                3. 塑造鲜活人物：用适当的外貌，表情，动作描写加以点缀。
                4. 对话要符合粗犷大叔/各角色身份，但要有变化、有情绪起伏。
                5. 情节紧凑、有冲突和推进，画面感强。
                6. 只输出故事正文，不要解释、不要废话、不要 Markdown 加粗。
                """
        # 2. 调用大模型（使用流式输出，让文字像打字机一样出来）
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            stream=True
        )

        # 3. 吐出文字
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    def continue_story(
            self,
            recent_text,
            user_instruction,
            characters="",
            plot_summary="",
            character_state="",
            length="500字"
    ):
        """根据已有正文 + 用户新的剧情要求，流式续写下一段"""
        prompt = f"""你是一位才华横溢的小说家。请紧接着已有故事继续写。
        【初始设定/角色卡】
        {characters if characters else "保持前文设定"}
        
        【长期记忆：故事摘要】
        {plot_summary if plot_summary else "暂无"}
        
        【长期记忆：人物状态】
        {character_state if character_state else "暂无"}
        
        【最近正文（用于衔接语气和情节）】
        {recent_text}
        
        【用户最新剧情要求】
        {user_instruction}
    
        写作要求：
        1. 必须紧接【已有正文】的结尾继续写，严禁重复、总结或改写前文已经出现过的内容。
        2. 严格按【用户的最新剧情要求】推进情节，同时保持人物性格、称呼和文风前后一致。
        3. 角色口头禅最多偶尔出现一次，不要反复刷屏；多用动作、神态、心理和对话细节塑造鲜活人物。
        4. 直接输出新增的故事正文，不要“好的，为您续写……”之类的废话，不要使用 Markdown 加粗。
        5. 新增篇幅大约 {length}。
        """
        # 2. 调用大模型（使用流式输出，让文字像打字机一样出来）
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            stream=True
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    def update_memory(self,old_summary,old_character_state,characters,new_content):
        """根据旧记忆 + 最新一段正文，增量生成新的摘要和人物状态。返回 dict: {"plot_summary": "...", "character_state": "..."}"""
        prompt = f"""你是一位严谨的小说编辑。请根据已有记忆和最新正文，更新故事记忆。
        【角色卡/初始设定】
        {characters if characters else "保持前文设定"}
        
        【旧故事摘要】
        {old_summary if old_summary else "暂无"}
        
        【旧人物状态】
        {old_character_state if old_character_state else "暂无"}
        
        【最新故事正文】
        {new_content}
        
        要求：
        1. 合并旧记忆与最新正文，不要丢失重要伏笔、人物关系、地点、目标变化。
        2. 不要编造正文中未发生的事件。
        3. 只输出一个 JSON，不要 Markdown 代码块，不要多余解释。
        格式：
        {{
          "plot_summary": "200字以内的前情摘要",
          "character_state": "结构化描述当前人物位置、状态、关系、未回收伏笔"
        }}
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=600
            )
            text = response.choices[0].message.content.strip()
            # 容错：有时模型会包 ```json
            if text.startswith("```"):
                text = text.strip("`")
                if text.startswith("json"):
                    text = text[4:].strip()
            data = json.loads(text)
            return{
                "plot_summary": str(data.get("plot_summary", "")).strip(),
                "character_state": str(data.get("character_state", "")).strip()
            }
        except Exception as e:
            print(f"[警告] 更新故事记忆失败: {e}")
            return None


