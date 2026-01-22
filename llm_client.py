import requests
import os

class LLMClient:
    def __init__(self):
        # 为了方便助教/老师复现该代码，因此API_KEY明文存储
        # 该API_KEY已设置限额，足够测试效果使用了
        self.api_key = os.getenv("LLM_API_KEY", "sk-20S1e2b20bChnNPt4c444260C55c4b4b815842F651Fa2f5c") 
        self.base_url = os.getenv("LLM_BASE_URL", "https://kfcv50.link/v1") 
        self.model = os.getenv("LLM_MODEL", "gemini-3-flash-preview")
        self.history = [] # 存储对话历史
        
    def generate_response(self, user_question, context_data=None):
        """
        :param user_question: 用户的问题
        :param context_data: 知识库查询到的原始数据或描述 (可选)
        :return: LLM生成的回答
        """
        
        system_prompt = (
            "你是一个经验丰富、语气温柔的年轻医生。你的任务是根据提供的[已知知识库数据]来回答[用户问题]。"
            "如果知识库数据为空，请忽略该字段，并直接根据你的医学常识回答用户，同时提示用户去医院就诊。"
            "如果知识库数据包含多个方面，请综合整理，条理清晰地回答。"
            "回答要充满关怀，避免生硬的列表罗列。"
            "回答要简短"
        )
        
        # 构建当前轮的用户 Prompt
        if context_data:
            user_msg_content = f"""
用户问题：{user_question}

已知知识库数据：
{context_data}

请做出专业的解答：
"""
        else:
             user_msg_content = f"用户问题：{user_question}\n（暂无知识库匹配数据，请根据常识回答）"

        # 构建完整的 messages 列表（包含历史）
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.history)
        messages.append({"role": "user", "content": user_msg_content})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": 0.7
        }
        
        try:
            # 尝试调用 API
            if self.api_key == "sk-your-api-key-here":
                print("【提示】未配置 LLM API Key，请在 llm_client.py 中配置。")
                return None

            response = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                answer_content = result['choices'][0]['message']['content']
                
                # 更新历史记录
                self.history.append({"role": "user", "content": user_question}) # 存历史时只存问题，不存那么长的 Prompt
                self.history.append({"role": "assistant", "content": answer_content})
                
                # 限制历史长度，例如保存最近 20 轮
                if len(self.history) > 20:
                    self.history = self.history[-20:]
                    
                return answer_content
            else:
                print(f"LLM API 调用失败: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"LLM 接口请求异常: {e}")
            return None