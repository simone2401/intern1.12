from question_classifier import *
from question_parser import *
from answer_search import *

'''问答类'''
class ChatBotGraph:
    def __init__(self):
        self.classifier = QuestionClassifier()
        self.parser = QuestionPaser()
        self.searcher = AnswerSearcher()

    def chat_main(self, sent):
        answer = '您好，我是医药智能助理。'
        res_classify = self.classifier.classify(sent)
        if not res_classify:
            # 即使分类失败（如通用闲聊），也尝试去 answer_search 调用 LLM
            res_sql = []
        else:
            res_sql = self.parser.parser_main(res_classify)
            
        final_answers = self.searcher.search_main(res_sql, sent)
        if not final_answers:
            return answer
        else:
            return '\n'.join(final_answers)

if __name__ == '__main__':
    handler = ChatBotGraph()
    while 1:
        question = input('用户:')
        answer = handler.chat_main(question)
        print('系统:', answer)

