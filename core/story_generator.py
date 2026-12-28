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

    def continue_story(self, existing_text, user_instruction, characters="", length="500字"):
        """根据已有正文 + 用户新的剧情要求，流式续写下一段"""
        prompt = f"""你是一位才华横溢的小说家。请紧接着下面的已有故事继续往下写：
        【初始设定/角色卡】
        {characters if characters else "保持前文已有的人物设定和文风"}
        
        【已有正文】
        {existing_text}
        
        【用户的最新剧情要求】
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
