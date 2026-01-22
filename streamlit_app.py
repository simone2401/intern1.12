import streamlit as st
from pyvis.network import Network
import streamlit.components.v1 as components
from chatbot_graph import ChatBotGraph

# 设置页面布局为宽屏模式
st.set_page_config(layout="wide", page_title="基于知识图谱的智能医疗诊断问答系统")

# 初始化 ChatBotGraph
# 使用 @st.cache_resource 避免每次重载页面都重新加载模型和字典
@st.cache_resource
def get_chatbot():
    return ChatBotGraph()

handler = get_chatbot()

st.title("基于知识图谱与大模型的垂直领域医生助手")

# 使用 session_state 存储对话历史
if "messages" not in st.session_state:
    st.session_state.messages = []

# 分两列：左侧对话，右侧图谱
col1, col2 = st.columns([1, 1])

with col1:
    st.header("对话窗口")
    # 显示历史消息
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 输入框
    prompt = st.chat_input("请输入您的问题（例如：感冒吃什么？糖尿病的并发症？）")

# 处理用户输入
if prompt:
    # 1. 更新左侧对话界面
    with col1:
        # 显示用户输入
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # 获取回答
        with st.spinner("思考中..."):
            answer = handler.chat_main(prompt)
        
        # 显示系统回答
        with st.chat_message("assistant"):
            st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})

    # 2. 更新右侧图谱可视化
    with col2:
        st.header("知识图谱可视化")
        
        # 提取实体用于绘图
        # 利用 handler 中的 classifier 获取涉及的实体
        res_classify = handler.classifier.classify(prompt)
        
        if res_classify and 'args' in res_classify:
            entities = res_classify['args'] # dict: {entity_name: [categories]}
            
            # 收集所有涉及的实体名
            target_names = list(entities.keys())
            
            if target_names:
                # 构建 Pyvis 网络
                net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="black", notebook=False)
                
                # 对每个实体查询其邻居节点
                # 限制节点数量防止卡顿
                found_nodes = False
                
                for target_name in target_names:
                    # Cypher 查询: 查找该节点直接相连的节点
                    cypher_query = f"""
                    MATCH (n)-[r]-(m)
                    WHERE n.name = '{target_name}'
                    RETURN n, r, m LIMIT 30
                    """
                    
                    data = handler.searcher.g.run(cypher_query).data()
                    
                    if data:
                        found_nodes = True
                        # 添加中心节点 (查询的实体)
                        # 为了区分，给中心节点特殊颜色
                        net.add_node(target_name, label=target_name, title=target_name, color="#ff4b4b", size=25)
                        
                        for row in data:
                            # 获取另一端节点 m
                            node_m = row['m']
                            rel = row['r']
                            
                            # 获取节点名称 (假设都有 name 属性，根据 build_medicalgraph.py 应该都有)
                            m_name = node_m.get('name', 'Unknown')
                            
                            # 获取关系类型或名称
                            rel_type = type(rel).__name__ 
                            
                            # 定义关系及其对应的样式配置（颜色和边长）
                            # 边长(distance)可以控制不同类型的节点分布在不同半径的圆环上
                            relation_config = {
                                'has_symptom':    {'label': '症状',     'color': '#ff9999', 'distance': 100}, # 浅红 (最近)
                                'acompany_with':  {'label': '并发症',   'color': '#99ccff', 'distance': 160}, # 浅蓝
                                'recommand_drug': {'label': '推荐药物', 'color': '#99ff99', 'distance': 220}, # 浅绿
                                'common_drug':    {'label': '常用药物', 'color': '#99ff99', 'distance': 220},
                                'commond_drug':   {'label': '常用药物', 'color': '#99ff99', 'distance': 220},
                                'drugs_of':       {'label': '药物',     'color': '#99ff99', 'distance': 220},
                                'need_check':     {'label': '所需检查', 'color': '#ffff99', 'distance': 280}, # 浅黄
                                'do_eat':         {'label': '宜吃',     'color': '#ffcc99', 'distance': 340}, # 浅橙
                                'recommand_eat':  {'label': '推荐食谱', 'color': '#ffcc99', 'distance': 340},
                                'no_eat':         {'label': '忌吃',     'color': '#aaaaaa', 'distance': 400}, # 灰色 (最远)
                                'belongs_to':     {'label': '属于科室', 'color': '#ccccff', 'distance': 130}, # 淡紫
                                'disease_site':   {'label': '发病部位', 'color': '#66cccc', 'distance': 190}  # 青色
                            }
                            
                            # 获取配置，如果没有则使用默认
                            config = relation_config.get(rel_type, {'label': rel_type, 'color': '#97c2fc', 'distance': 200})
                            
                            rel_label = config['label']
                            node_color = config['color']
                            edge_len = config['distance']
                            
                            # 添加节点 m
                            # 使用预设的颜色
                            net.add_node(m_name, label=m_name, title=m_name, color=node_color, size=15)
                            
                            # 添加边
                            # 设置 length 属性来控制物理距离
                            net.add_edge(target_name, m_name, title=rel_label, label=rel_label, length=edge_len)

                if found_nodes:
                    # 保存并显示
                    net.repulsion(node_distance=100, spring_length=200)
                    path = "graph.html"
                    net.save_graph(path)
                    
                    # 读取 HTML 文件并作为组件显示
                    with open(path, 'r', encoding='utf-8') as f:
                        source_code = f.read()
                    components.html(source_code, height=620)
                    
                else:
                    st.info(f"未在图谱中找到实体 '{target_names}' 的关联信息。")
            else:
               st.info("未识别到医疗实体，无法展示图谱。") 
        else:
            st.info("请输入包含医疗实体的问题以查看图谱（如：糖尿病、感冒）。")

elif len(st.session_state.messages) > 0:
    # 页面刷新但通过 input 触发时，如果在 col2 没东西会显得空，
    # 可以在这里尝试重新渲染上一轮的图谱，或者简单的留白。
    # 为简单起见，这里留白或显示提示。
    with col2:
        st.header("知识图谱可视化")
        st.write("等待输入...")
